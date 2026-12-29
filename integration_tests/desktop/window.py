#!/usr/bin/env python3
"""The window, used as a person does, on the foundry that runs here. `window.py [PROGRAM] [GROUP]`

What the window says is done is looked up in the foundry itself. All it makes is called `test_desktop...` and is gone at the end.
The groups run at the same time, each in a window and a repository of its own.
"""
import os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(ROOT), "blood_lib", "testing")]
import foundry as f
from blood_ui import Ui, pixels

PROGRAM = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else f"{ROOT}/target/foundry_app"
GROUP = sys.argv[2] if len(sys.argv) > 2 else ""
R = f"test_desktop_{GROUP}"
COPY = f"{R}_copy"
WINDOW = f"test_foundry_{GROUP}"
OUT = f"{ROOT}/target/{R}"
ROLES = ("button", "checkbox", "switch", "tab", "option", "menu item", "text field", "text area", "row", "list item")


class Window:
    def __init__(self, ui): self.ui = ui

    def all(self, find=""):
        """(id, role, label, the line) of everything that has this in it."""
        out = []
        for line in self.ui("ui_elements", find=find).split("\n"):
            m = re.match(r'(\w+)  (.+?) "(.*?)"', line)
            if m: out.append((m[1], m[2], m[3], line))
        return out

    def one(self, label, role=""):
        """The control of this name; the words in it have the same one. The last one is that on top."""
        found = [x for x in self.all(label) if x[2] == label and (x[1].startswith(role) if role else True)]
        for r in ROLES:
            of = [x for x in found if x[1].startswith(r)]
            if of: return of[-1]
        assert found, f"there is no `{label}`: {[x[2] for x in self.all() if x[2]]}"
        return found[-1]

    def reach(self, label, role=""):
        for _ in range(12):
            x = self.one(label, role)
            if "out_of_view" not in x[3]: return x[0]
            self.ui("ui_scroll", x=640, y=500, dy=300)
        raise AssertionError(f"`{label}` stays out of view")

    def click(self, *labels):
        for x in labels: self.ui("ui_click", on=self.reach(x))

    def write(self, label, text, clear=False):
        self.ui("ui_click", on=self.reach(label, "text"))
        if clear: self.ui("ui_key", keys=["ctrl+a", "Backspace"])
        if text: self.ui("ui_type", text=text)

    def has(self, text): self.ui("ui_wait", find=text, seconds=5)
    def gone(self, text): self.ui("ui_wait", find=text, gone=True, seconds=8)
    def key(self, *keys): self.ui("ui_key", keys=list(keys))
    def tab(self, name): self.ui("ui_click", on=next(x[0] for x in self.all(name) if x[1].startswith("button") and re.fullmatch(name + r"( ?\d+)?", x[2]) and ",64 " in x[3]))

    def choose(self, label, option):
        """In a list: it opens, and one of it is picked."""
        self.click(label)
        found = [x[0] for x in self.all(option) if x[1] == "list item" and f'= "{option}"' in x[3]]
        assert found, f"`{option}` is not in the list {label}: {self.all(option)}"
        self.ui("ui_click", on=found[0])

    def home(self): self.ui("ui_click", on=next(x[0] for x in self.all("Foundry") if ",17 " in x[3]))
    def repo(self): self.ui("ui_click", on=[x for x in self.all(R) if x[1].startswith("button") and ",17 " in x[3]][0][0])


def is_so(what, seconds=5):
    """The window answers at once, but nothing is lost by a look or two more."""
    end = time.time() + seconds
    while True:
        try:
            r = what()
            if r or time.time() > end: assert r, what; return r
        except f.Fault:
            if time.time() > end: raise
        time.sleep(0.05)


def create(w):
    w.click("New repository")
    w.write("my_project", R)
    w.write("In one sentence", "Made by a test")
    w.click("Create repository")
    w.has("Made by a test")
    assert f.text(R, "README.md") == f"# {R}\n\nMade by a test\n"
    w.home()
    w.write("Find a repository…", "nothing is called this")
    w.has("Nothing is called that")
    w.write("Find a repository…", R, clear=True)
    w.click(R)
    w.has("README.md")
    # A second one of the same name is refused, and the form stays.
    w.home(); w.click("New repository"); w.write("my_project", R); w.click("Create repository")
    w.has("That did not work")
    w.click("Cancel"); w.click(R)


def write_files(w):
    w.choose("Add file", "New file")
    w.write("Name your file…", "src/main.py")
    w.write("Text of the file", "def main():"); w.key("Enter", "Tab"); w.ui("ui_type", text="print('hé')"); w.key("Enter", "Backspace", "Backspace", "Backspace", "Backspace")
    w.ui("ui_click", on=w.one("Create src/main.py", "text")[0]); w.ui("ui_type", text="Add the program")
    w.click("Commit changes")
    w.has("main.py is created")
    assert f.text(R, "src/main.py") == "def main():\n    print('hé')\n"
    assert f.ask("repo_list_commits", repo_name=R, branch="trunk", limit=1)[0]["message"] == "Add the program"
    # Edit: a line keeps its place, Undo takes it back, and the caret goes with the arrows.
    w.click("Edit this file")
    w.ui("ui_click", on=w.one("Text of the file")[0]); w.key("ctrl+a", "Right"); w.key("Up", "End", "Enter")
    w.ui("ui_type", text="return 1")
    w.key("ctrl+s")
    w.has("main.py is saved")
    assert f.text(R, "src/main.py") == "def main():\n    print('hé')\n    return 1\n", f.text(R, "src/main.py")


def guard_files(w):
    """No work is lost: not that of somebody else, and not one's own."""
    w.click("src", "main.py")
    # Somebody else was first: nothing is written over unless one says so.
    w.click("Edit this file")
    f.commit(R, "from elsewhere", **{"src/main.py": "theirs\n"})
    w.write("Text of the file", "mine\n", clear=True)
    w.click("Commit changes")
    w.has("Somebody else changed this file")
    assert f.text(R, "src/main.py") == "theirs\n"
    w.click("Take their version")
    w.gone("Somebody else")
    w.write("Text of the file", "mine\n", clear=True)
    f.commit(R, "from elsewhere again", **{"src/main.py": "theirs again\n"})
    w.click("Commit changes", "Write mine over it")
    w.has("main.py is saved")
    assert f.text(R, "src/main.py") == "mine\n"
    # What is written and not kept asks first.
    w.click("Edit this file"); w.write("Text of the file", "lost", clear=True)
    w.tab("Commits"); w.has("There is unsaved work")
    w.click("Cancel"); w.has("Throw away your changes?"); w.click("Discard changes")
    w.gone("Throw away")
    # An empty file is asked for twice.
    w.click("Edit this file"); w.write("Text of the file", "", clear=True); w.click("Commit changes"); w.has("Save an empty file?")
    assert f.text(R, "src/main.py") == "mine\n"
    w.click("Save it empty"); w.has("This file is empty.")
    assert f.text(R, "src/main.py") == ""
    # A new file never takes the place of one that is there.
    w.repo(); w.choose("Add file", "New file"); w.write("Name your file…", "README.md"); w.write("Text of the file", "no"); w.click("Commit changes")
    w.has("README.md already exists.")
    w.click("Cancel", "Discard changes")
    assert "Made by a test" in f.text(R, "README.md")


def mine(): return [x for x in f.files(R) if not x.startswith(".")]


def move_files(w):
    w.repo()
    w.click("Actions for README.md", "Duplicate")
    w.click([x for x in w.all("Duplicate") if x[1].startswith("button")][-1][2])
    w.has("Copied to README-copy.md")
    w.click("Actions for README-copy.md", "Rename or move")
    w.write("Path", "docs/second.md", clear=True); w.key("Enter")
    w.has("Moved to docs/second.md")
    assert mine() == ["README.md", "docs/second.md", "src/main.py"], mine()
    # Onto one that is there: refused, in the dialog.
    w.click("Actions for README.md", "Rename or move"); w.write("Path", "docs/second.md", clear=True); w.click("Rename")
    w.has("already exists"); w.click("Cancel")


def trash_files(w):
    f.commit(R, "A second one", **{"docs/second.md": "two\n"}); w.click("Read again")
    w.click("docs", "second.md", "More actions", "Move to trash"); w.click("Move to trash")
    w.has("second.md is in the trash")
    assert "docs/second.md" not in f.files(R)
    w.tab("Trash"); w.has("docs/second.md"); w.click("Restore"); w.has("docs/second.md is back")
    assert "docs/second.md" in f.files(R)
    w.repo(); w.click("Actions for docs", "Move to trash"); w.click("Move to trash"); w.has("docs is in the trash")
    w.tab("Trash"); w.click("Empty trash"); w.has("Empty the trash?"); w.click("Empty trash"); w.has("The trash is empty")
    assert f.ask("repo_trash_list", {"repo_name": R})["count"] == 0


def carry_files(w):
    """In from this disk, and out again: byte for byte."""
    data = bytes(range(256)) * 40
    with open(f"{OUT}/blob.bin", "wb") as x: x.write(data)
    w.repo(); w.choose("Add file", "New folder"); w.write("docs", "assets"); w.click("Create folder")
    w.has("There are no files in this folder.")
    w.choose("Add file", "Upload files"); w.write("Paths, one on each line", f"{OUT}/not_there"); w.click("Upload"); w.has("cannot be read.")
    w.write("Paths, one on each line", f"{OUT}/blob.bin", clear=True); w.click("Upload"); w.has("1 file is uploaded")
    w.click("blob.bin"); w.has("This is not text")
    w.click("Download"); w.has("Downloaded")
    # `blob.bin` was there already, so this one has another name.
    with open(f"{OUT}/blob (1).bin", "rb") as x: assert x.read() == data


def seed_program(w):
    """What the group of the files makes by hand, for those that only need it to be there."""
    f.commit(R, "Add the program", **{"src/main.py": "def main():\n    pass\n"})
    w.repo(); w.click("Read again"); w.has("src")


def branch_and_merge(w):
    w.tab("Branches"); w.click("New branch"); w.write("my_change", "side"); w.click("Create branch"); w.has("Branch side is created")
    f.commit(R, "Work at the side", branch="side", **{"side.txt": "one\n", "README.md": "from the side\n"})
    w.tab("Merge"); w.has("These branches can be merged"); w.has("Work at the side"); w.has("side.txt")
    # Now both have changed the same line.
    f.commit(R, "Work on trunk", **{"README.md": "from trunk\n"})
    w.click("Read again"); w.has("These branches have conflicts"); w.has("Changed in both")
    before = f.ask("repo_get_branch", repo_name=R, name="trunk")["tip"]
    w.ui("ui_click", on=w.reach("Merge side into trunk", "button"))
    assert f.ask("repo_get_branch", repo_name=R, name="trunk")["tip"] == before, "a conflict was merged"
    w.choose("Stop at a conflict", "Take the other version"); w.has("Takes the other version")
    w.ui("ui_click", on=w.reach("Merge side into trunk", "button")); w.has("side is merged into trunk")
    assert f.text(R, "README.md") == "from the side\n" and f.text(R, "side.txt") == "one\n"
    # The other branch is another set of files.
    w.repo(); w.has("side.txt"); w.choose("trunk", "side"); w.has("side.txt"); w.has("Work at the side")
    w.tab("Branches"); w.click("Delete branch side"); w.has("Delete branch side?"); w.click("Delete branch"); w.gone("Delete branch side")
    assert "side" not in f.ask("repo_list_branches", {"repo_name": R})


def history(w):
    w.tab("Commits"); w.write("Find in these commits", "add the program"); w.gone("Work on trunk"); w.click("Add the program")
    w.has("1 file changed"); w.has("src/main.py"); w.has("Added")
    w.click("Tag"); w.write("v1.0.0", "v0.1"); w.click("Create tag"); w.has("Tag v0.1 is created")
    assert f.ask("repo_get_tag", repo_name=R, name="v0.1")["commit"] == next(c["hash"] for c in f.ask("repo_list_commits", repo_name=R, branch="trunk", limit=100) if c["message"] == "Add the program")
    w.click("Browse files"); w.has("as they were at"); w.click("src", "main.py"); w.has("2 lines")
    assert not [x for x in w.all("Edit this file")], "an old file can be edited"
    w.click("Back"); w.has("as they were at"); w.click("Forward"); w.has("2 lines")
    w.tab("Branches"); w.click("Delete tag v0.1", "Delete tag"); w.has("There are no tags")
    assert f.ask("repo_list_tags", {"repo_name": R}) == []


def issues(w):
    w.tab("Issues"); w.has("There are no issues yet")
    w.click("Labels", "New label"); w.write("bug", "broken"); w.write("d73a4a", "red", clear=True); w.click("Save label"); w.has("six signs")
    w.write("d73a4a", "d73a4a", clear=True); w.click("Save label"); w.has("broken")
    w.click("Issues") if False else w.tab("Issues")
    w.click("Milestones", "New milestone"); w.write("First release", "One"); w.write("2027-01-31", "2027-03-01"); w.click("Save milestone"); w.has("Due Mar 1, 2027")
    w.tab("Issues"); w.click("New issue"); w.write("Title", "It stops"); w.write("Add a description", "**Always**, at `start`")
    w.write("Names, with commas", "Ann Lee, Bo"); w.click("broken"); w.choose("No milestone", "One"); w.choose("No priority", "Major"); w.write("2027-01-31", "soon")
    w.click("Create issue"); w.has("Write the day as"); w.write("2027-01-31", "2027-02-01", clear=True); w.click("Create issue"); w.has("It stops  #1")
    p = next(x["id"] for x in f.ask("project_list") if x["foundry"] == R)
    one = lambda: f.ask("issue_list", project=p)[0]
    x = one()
    assert (x["title"], x["labels"], x["assignees"], x["priority"]) == ("It stops", ["broken"], ["Ann Lee", "Bo"], "major"), x
    assert x["milestone_sid"] == f.ask("milestone_list", project=p)[0]["sid"] and x["due_date"], x
    w.write("Leave a comment", "I see it too"); w.click("Comment"); w.has("1 comment")
    w.write("Leave a comment", "Fixed"); w.click("Close with comment"); w.has("Closed"); w.has("2 comments")
    assert one()["status"] == "closed" and [c["body"] for c in f.ask("comment_list", project=p, sid=x["sid"])] == ["I see it too", "Fixed"]
    w.click("Reopen issue"); w.click("Start work"); w.has("In progress"); assert one()["status"] == "in_progress", one()
    w.click("Edit"); w.write("Title", "It stops at the start", clear=True); w.click("Save"); w.has("It stops at the start  #1")
    w.click("broken"); is_so(lambda: one()["labels"] == []); w.click("broken"); is_so(lambda: one()["labels"] == ["broken"])
    f.ask("issue_create", project=p, title="Another", body="")
    w.tab("Issues"); w.has("2 Open"); w.write("Search the issues", "at the start"); w.gone("Another"); w.has("1 Open")
    w.write("Search the issues", "", clear=True); w.has("Another"); w.choose("All labels", "broken"); w.gone("Another"); w.choose("broken", "All labels"); w.has("Another")
    board(w, p)
    w.tab("Issues"); w.click("Another", "Delete issue"); w.has("Delete this issue?"); w.click("Delete issue"); w.has("1 Open")
    assert len(f.ask("issue_list", project=p)) == 1


def board(w, p):
    w.tab("Board"); w.click("Make a board"); w.has("Backlog")
    at = {}
    for name in ("#2 Another", "Backlog", "Review"):
        m = re.search(r"at (-?\d+),(-?\d+) size (\d+)x(\d+)", w.one(name)[3]); at[name] = [int(n) for n in m.groups()]
    x, y, wide, high = at["#2 Another"]
    w.ui("ui_drag", x=x + wide // 2, y=y + high // 2, to_x=x + wide // 2 + at["Review"][0] - at["Backlog"][0], to_y=y + high // 2 + 20)
    column = lambda: next(i["board_column"] for i in f.ask("issue_list", project=p) if i["title"] == "Another")
    is_so(lambda: column() == "Review")
    # A press that does not move opens it.
    w.click("#2 Another"); w.has("Another  #2")


def settings(w):
    w.tab("Settings"); w.write("In one sentence", "Another description", clear=True); w.click("Save changes"); w.has("Settings saved")
    assert f.ask("repo_get_settings", {"repo_name": R})["description"] == "Another description"
    w.click("Collaborators"); w.click("Everybody can read"); is_so(lambda: f.ask("repo_get_users", {"repo_name": R})["public_read"])
    w.click("Everybody can read"); is_so(lambda: not f.ask("repo_get_users", {"repo_name": R})["public_read"])
    w.click("Signatures"); w.has("Signed commits")
    w.click("Sync"); w.click("Add a peer"); w.write("office", "test_peer"); w.write("64 signs", "x"); w.click("Add peer"); w.has("Add a peer")
    w.click("Cancel")
    # Out as one file, and in again under another name.
    w.click("General", "Export"); w.has("The repository is in one file")
    w.home(); w.choose("New", "Import a file"); w.write("/path/to/project.foundry.zst", f"{OUT}/{R}.foundry.zst"); w.write("Empty: the name in the file", COPY); w.click("Import")
    w.has(f"{COPY} is imported"); assert f.files(COPY) == f.files(R)
    f.drop(COPY)


def around(w):
    """Search, light and dark, a small window, and links in a page."""
    f.commit(R, "A page", **{"README.md": "# Page\n\nSee [the program](src/main.py).\n\n| A | B |\n|---|---|\n| 1 | two |\n\n- [x] done\n"})
    w.home(); w.key("ctrl+k"); w.has("Esc"); w.ui("ui_type", text=R); w.key("Enter"); w.has("Page")
    w.click("the program"); w.has("2 lines")
    w.key("ctrl+k"); w.ui("ui_type", text="readme"); w.key("Enter"); w.has("Page")
    corner = lambda: pixels(w.ui.picture("ui_screenshot", x=0, y=400, width=20, height=20))[2][5][5]
    dark = corner(); w.click("Light theme"); w.has("Dark theme"); light = corner()
    assert sum(dark) < 120 and sum(light) > 700, (dark, light)
    w.click("Dark theme")
    w.ui("ui_resize", width=700, height=600)
    for page in ("Issues", "Merge", "Board", "Commits", "Branches", "Settings", "Code"):
        w.ui("ui_click", on=next(x[0] for x in w.all(page) if x[1].startswith("button") and ",64 " in x[3]))
        side = [x for x in w.all() if (m := re.search(r"at (-?\d+),(-?\d+) size (\d+)x", x[3])) and "out_of_view" not in x[3] and int(m[1]) + int(m[3]) > 702]
        assert not side, (page, side[:3])
    w.ui("ui_resize", width=1320, height=880)


def end(w):
    w.repo(); w.tab("Settings"); w.click("Delete this repository"); w.has(f"Delete {R}?")
    w.click("Delete this repository"); assert R in f.names(), "it went without its name"
    w.write(R, R); w.click("Delete this repository"); w.has(f"{R} is deleted")
    assert R not in f.names()


GROUPS = {
    "writing": [create, write_files],
    "guard": [create, seed_program, guard_files],
    "files": [create, seed_program, move_files, carry_files],
    "trash": [create, seed_program, trash_files],
    "history": [create, seed_program, branch_and_merge, history],
    "issues": [create, issues],
    "rest": [create, seed_program, settings, around, end],
}


def away(ui):
    """A foundry that is not there: the window says so, and does not end."""
    ui("ui_start", window=WINDOW, command=[PROGRAM], env=["FOUNDRY_SERVICE=test_no_foundry", f"FOUNDRY_PREFS={OUT}/theme"])
    try: ui("ui_wait", find="The foundry does not answer", seconds=10); ui("ui_click", on="Try again"); ui("ui_wait", find="The foundry does not answer", seconds=5)
    finally: ui("ui_stop", window=WINDOW)


def group():
    for x in (R, COPY): f.drop(x)
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    with Ui() as ui:
        w = Window(ui)
        try:
            if GROUP == "rest": away(ui)
            ui("ui_start", window=WINDOW, command=[PROGRAM], env=[f"FOUNDRY_PREFS={OUT}/theme", f"FOUNDRY_DOWNLOADS={OUT}"])
            for part in GROUPS[GROUP]:
                t = time.time()
                try: part(w)
                except BaseException:
                    ui("ui_screenshot", save=f"{ROOT}/target/{R}_failed.png")
                    print(f"FAILED in {part.__name__}; the window is in target/{R}_failed.png\n{ui('ui_log')[-800:]}")
                    raise
                print(f"ok: {part.__name__}, {time.time() - t:.1f} s", flush=True)
        finally:
            try: ui("ui_stop", window=WINDOW)
            except Exception: pass
            for x in (R, COPY): f.drop(x)
            shutil.rmtree(OUT, ignore_errors=True)


def main():
    if GROUP: return group()
    runs = {g: subprocess.Popen([sys.executable, __file__, PROGRAM, g], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for g in GROUPS}
    bad = []
    for g, p in runs.items():
        print(f"--- {g}\n{p.communicate()[0].strip()}", flush=True)
        if p.returncode: bad.append(g)
    if bad: raise SystemExit(f"FAILED: {', '.join(bad)}")
    print("ok: the window works on the foundry that runs here")


if __name__ == "__main__": main()
