#!/usr/bin/env python3
"""Uses the happs Files and Foundry from their source, in a window without a screen, on the real blood_foundry.
What it changes is only in the repositories `test_happs_...` that it makes, and removes.

    happs.py [--pictures FOLDER] [WORD]...     WORD: only the parts with it in their name
"""
import argparse, contextlib, glob, os, sqlite3, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../blood_navigator/examples/test"))
from screen import Ui, ask, happ

HNAV = os.environ.get("HNAV") or os.path.expanduser("~/hero/bin/hnav")
HAPPS = os.path.abspath(f"{HERE}/../../services/blood_foundry/happs2")
REPO = "test_happs_one"
TWO = "test_happs_two"
DOWN = os.path.expanduser("~/Downloads/test_happs_down.toml")


def repo(method, **more): return ask("blood_foundry", "repo", method, {"req": {"repo_name": REPO, **more}})
def write(path, text, branch="trunk"): assert repo("repo_write_file", branch=branch, path=path, content=text, encoding="utf-8"), path
def read(path, branch="trunk"): return (repo("repo_read_file", branch=branch, path=path) or {}).get("content")
def names(directory="", branch="trunk"): return sorted(e["name"] for e in repo("repo_list_files", branch=branch, directory=directory) or [])


def until(what, why, seconds=8):
    end = time.time() + seconds
    while not (x := what()):
        assert time.time() < end, why
        time.sleep(0.1)
    return x


@contextlib.contextmanager
def held():
    """Nobody can write in the repository meanwhile: a save waits."""
    path = [r["path"] for r in ask("blood_foundry", "server", "server_list_repositories") if r["name"] == REPO][0]
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("BEGIN IMMEDIATE")
    try: yield
    finally: db.execute("ROLLBACK"); db.close()


def fill(s, field, text):
    """Puts a text in the place of what a field holds."""
    s.click(field)
    s.ui("ui_key", keys=["ctrl+a"])
    s.ui("ui_type", text=text)


def files_folder(s):
    """A folder goes to the trash with all that is in it, and Undo brings it back."""
    s.click(r'^(\w+)\s+text "papers"', button="right")
    s.click(r'^(\w+)\s+button "Move to Trash')
    until(lambda: "papers" not in names(), "the folder is still there")
    trash = ask("blood_foundry", "repo", "repo_trash_list", {"repo_name": REPO})["items"]
    assert {t["original_path"] for t in trash} == {"papers/a.txt", "papers/deep/b.txt"}, trash
    s.picture("trashed")
    s.click(r'^(\w+)\s+button "Undo"')
    until(lambda: read("papers/a.txt") == "one\n" and read("papers/deep/b.txt") == "two\n", "Undo did not bring it back")


def files_edit(s):
    """A file that someone else changed is not overwritten before one chooses."""
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor')
    s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text="mine = 1")
    write("notes.toml", "theirs = 2\n")
    s.click(r'^(\w+)\s+button "Save"')
    s.wait(r'was changed by someone else')
    assert read("notes.toml") == "theirs = 2\n", "the newer version is gone"
    s.picture("clash")
    # The side bar leaves the file, and the text is kept.
    s.click(r'^(\w+)\s+button "Recent"'); s.wait(r'What you changed in notes.toml is not saved yet')
    s.picture("kept")
    s.click(r'^(\w+)\s+button "Go back to it"'); s.wait(r'mine = 1')
    s.click(r'^(\w+)\s+button "Back to files"')
    s.wait(r'Leave without saving\?')
    s.click(r'^(\w+)\s+button "Cancel"  ')
    s.click(r'^(\w+)\s+button "Write mine over it"')
    until(lambda: read("notes.toml") == "mine = 1", "mine was not written")


def files_new(s):
    """A new text file with a text in it does not go away by Escape, a press beside it or Cancel."""
    s.click(r'^(\w+)\s+button "New"'); s.click(r'^(\w+)\s+button "New text file"')
    s.click(r'^(\w+)\s+text field "notes.txt"'); s.ui("ui_type", text="long")
    s.click(r'^(\w+)\s+text field "" +at \d+,3\d\d'); s.ui("ui_type", text="Long thoughts")
    s.ui("ui_key", keys=["Escape"]); s.wait(r'Leave without making the file\?')
    s.picture("escape")
    s.click(r'^(\w+)\s+button "Cancel" +at \d+,[3-5]\d\d'); s.wait(r'Long thoughts')
    s.ui("ui_click", x=30, y=740); time.sleep(0.5); s.wait(r'Long thoughts')
    s.click(r'^(\w+)\s+button "Cancel"'); s.wait(r'Leave without making the file\?')
    s.click(r'^(\w+)\s+button "Cancel" +at \d+,[3-5]\d\d'); s.gone(r'Leave without making')
    s.click(r'^(\w+)\s+button "Create file"'); until(lambda: read("long.txt") == "Long thoughts", "it is not made")


def files_move(s):
    """To another repository: it is there, and no longer here."""
    s.click(r'^(\w+)\s+text "notes.toml"', button="right"); s.click(r'^(\w+)\s+button "Move')
    s.click(r'^(\w+)\s+button "Up"'); s.click(rf'^(\w+)\s+button "{TWO}" +at [4-7]\d\d'); s.click(r'^(\w+)\s+button "Move here"(?! \[dis)')
    until(lambda: "notes.toml" not in names(), "it is still here")
    assert ask("blood_foundry", "repo", "repo_read_file", {"req": {"repo_name": TWO, "branch": "trunk", "path": "notes.toml"}})["content"] == "a = 1\n"


def files_delete(s):
    """A whole repository goes only after its name is typed."""
    there = lambda: REPO in [r["name"] for r in ask("blood_foundry", "server", "server_list_repositories")]
    s.click(r'^(\w+)\s+text "test_happs_one" +at [3-9]\d\d', button="right"); s.click(r'^(\w+)\s+button "Delete')
    s.wait(r'button "Delete folder" \[disabled\]')
    s.picture("asked")
    s.click(r'^(\w+)\s+text field "test_happs_one"'); s.ui("ui_type", text=REPO)
    s.click(r'^(\w+)\s+button "Delete folder"'); until(lambda: not there(), "it is still there")


def files_empty(s):
    """Empty Trash while searching says how many there are in all."""
    s.click(r'^(\w+)\s+button "Search"'); s.click(r'^(\w+)\s+text field "Search"'); s.ui("ui_type", text="notes"); s.picture("search"); s.gone(r'text "papers')
    s.click(r'^(\w+)\s+button "More'); s.click(r'^(\w+)\s+.*"Empty Trash"')
    s.wait(r'Empty the Trash of 3 items\?'); s.wait(r'also the 2 your search does not show')
    s.picture("asked")
    s.click(r'^(\w+)\s+button "Cancel"')


def files_keep(s):
    """What is typed while a save runs stays; an empty file is asked about; their version can be taken."""
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text="first")
    with held():
        s.click(r'^(\w+)\s+button "Save"'); s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+End"]); s.ui("ui_type", text=" later")
        assert read("notes.toml") == "a = 1\n", "the save did not wait"
    s.wait(r'What you typed since is not saved yet'); s.wait(r'first later')
    write("notes.toml", "theirs = 2\n")
    s.click(r'^(\w+)\s+button "Save"'); s.click(r'^(\w+)\s+button "Take their version"'); s.wait(r'theirs = 2')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a", "Backspace"])
    s.click(r'^(\w+)\s+button "Save"'); s.wait(r'Save notes.toml empty\?')
    assert read("notes.toml") == "theirs = 2\n", "it is empty without a question"
    s.click(r'^(\w+)\s+button "Save it empty"'); until(lambda: read("notes.toml") == "", "it is not empty")


def issues_keep(s):
    """A comment typed on while the one before is kept stays; the newest comments show; the tab counts all projects."""
    ask("blood_foundry", "issues", "project_create", {"req": {"name": REPO, "description": "", "foundry": REPO}})
    sid = issues("issue_create", title="Long talk", body="", labels=[], assignees=[])["sid"]
    for i in range(102): issues("comment_create", issue_sid=sid, body=f"Word {i}.")
    two = ask("blood_foundry", "issues", "project_create", {"req": {"name": "test two", "description": "", "foundry": REPO}})["id"]
    for t in ("a", "b"): ask("blood_foundry", "issues", "issue_create", {"req": {"project": two, "title": t, "body": "", "labels": [], "assignees": []}})
    s.click(r'^(\w+)\s+button "Repositories'); s.click(r'^(\w+)\s+button "test_happs_one"'); s.click(r'^(\w+)\s+button "Issues 3"')
    s.click(r'^(\w+)\s+button "test two"'); s.click(r'^(\w+)\s+.*list item.*"test_happs_one"')
    s.click(r'^(\w+)\s+text "Long talk"')
    s.wait(r'Show the 2 older comments', find="older")
    s.ui("ui_scroll", x=500, y=600, dy=30000)
    s.click(r'^(\w+)\s+.*"Write a comment', find="Write a comment"); s.ui("ui_type", text="Oil helped")
    with held():
        s.ui("ui_key", keys=["ctrl+Enter"]); s.ui("ui_type", text=" a lot")
    until(lambda: issues("comment_list", sid=sid)[-1]["body"] == "Oil helped", "no comment")
    s.wait(r'= " ?a lot"', find="a lot")


def files_download(s):
    """A download has the bytes of the file."""
    for f in glob.glob(DOWN): os.remove(f)
    try:
        s.click(r'^(\w+)\s+button "Download"')
        until(lambda: os.path.exists(DOWN) and open(DOWN).read() == "a = 1\n", "the file did not come whole")
    finally:
        for f in glob.glob(DOWN): os.remove(f)


def code_upload(s):
    """What is there already is replaced only when one says so."""
    path = f"{HERE}/happs.py"
    write("happs.py", "old\n")
    s.click(r'^(\w+)\s+text field "Path of a file"'); s.ui("ui_type", text=path)
    s.click(r'^(\w+)\s+button "Choose files"')
    s.wait(r'Replace happs.py\?')
    assert read("happs.py") == "old\n", "it was replaced without a question"
    s.picture("asked")
    s.click(r'^(\w+)\s+button "Replace it"')
    until(lambda: read("happs.py") == open(path).read(), "it was not replaced")


def code_edit(s):
    """On another branch, with a message: in the history with that message, and not on trunk."""
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text="b = 2")
    s.click(r'^(\w+)\s+text field "What changed'); s.ui("ui_type", text="Give b a value")
    write("notes.toml", "theirs = 2\n", "side")
    s.click(r'^(\w+)\s+button "Save"')
    s.wait(r'was changed by someone else')
    assert read("notes.toml", "side") == "theirs = 2\n", "the newer version is gone"
    s.picture("clash")
    s.click(r'^(\w+)\s+button "Write mine over it"')
    until(lambda: read("notes.toml", "side") == "b = 2", "mine was not written")
    assert read("notes.toml") == "a = 1\n", "trunk changed too"
    assert repo("repo_list_commits", branch="side", limit=1)[0]["message"] == "Give b a value"


def code_new(s):
    """A new file in a new folder, then another name for it, a copy, and the trash."""
    s.click(r'^(\w+)\s+button "New folder"')
    s.click(r'^(\w+)\s+text field "docs"'); s.ui("ui_type", text="docs")
    s.click(r'^(\w+)\s+button "Make it"')
    s.wait(r'This folder is empty')
    s.click(r'^(\w+)\s+button "New file"')
    s.click(r'^(\w+)\s+text field "name.md"'); s.ui("ui_type", text="one.md")
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_type", text="# One")
    s.picture("writing")
    s.click(r'^(\w+)\s+button "Save"')
    until(lambda: read("docs/one.md") == "# One", "the new file is not there")
    for word, field, name in (("Duplicate…", "Duplicate", "docs/two.md"), ("Rename or move…", "Move", "docs/three.md")):
        s.click(r'^(\w+)\s+button "What to do with this file"'); s.click(rf'^(\w+)\s+.*"{word}"')
        fill(s, r'^(\w+)\s+text field "docs/name.md"', name)
        s.click(rf'^(\w+)\s+button "{field}"')
        until(lambda: name.split("/")[1] in names("docs"), f"{name} is not there")
    assert "one.md" not in names("docs"), names("docs")
    s.picture("moved")


def code_then(s):
    """The files of an old commit are those of then, and cannot be changed."""
    s.wait(r'You see the files as they were at')
    s.click(r'^(\w+)\s+text "notes.toml"')
    s.wait(r'a = 1')
    s.gone(r'button "Edit"')
    s.picture("then")
    s.click(r'^(\w+)\s+button "Back to now"')
    s.wait(r'a = 9')


def code_leave(s):
    """Every way out asks when text is not saved: the side bar, a tab, the search, Back."""
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text="mine = 1")
    for way in (r'^(\w+)\s+button "Repositories', r'^(\w+)\s+button "Commits"', r'^(\w+)\s+button "default"', r'^(\w+)\s+button "New repository"'):
        s.click(way); s.wait(r'What you wrote in notes.toml is not saved')
        s.click(r'^(\w+)\s+button "Cancel" +at \d+,[3-6]\d\d'); s.gone(r'What you wrote in notes.toml'); s.wait(r'mine = 1')
    s.click(r'^(\w+)\s+button "Search pages'); s.ui("ui_type", text="fleet"); s.wait(r'"Fleet and storage.*page|option.*Fleet|list item.*Fleet')
    s.picture("search")
    s.ui("ui_key", keys=["Enter"]); s.wait(r'What you wrote in notes.toml is not saved')
    s.picture("asked")
    s.click(r'^(\w+)\s+button "Leave"'); s.wait(r'Foundry on this Hero as a whole')
    assert read("notes.toml") == "a = 1\n"


def code_keep(s):
    """Nothing that is typed gets lost: while a save runs, when it would be empty, and the line ends of Windows stay."""
    write("win.txt", "one\r\ntwo\r\n")
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text="first")
    with held():
        s.ui("ui_key", keys=["ctrl+s"]); s.ui("ui_type", text=" later"); time.sleep(0.3)
        assert read("notes.toml") == "a = 1\n", "the save did not wait"; s.wait(r"Saving")
        s.picture("saving")
    until(lambda: (read("notes.toml") or "").startswith("first"), "not saved")
    assert read("notes.toml") == "first"
    s.wait(r'What you typed since is not saved yet'); s.wait(r'first later')
    s.click(r'^(\w+)\s+button "Save"'); until(lambda: read("notes.toml") == "first later", "the later letters are lost")
    s.click(r'^(\w+)\s+button "Edit"')
    s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+a", "Backspace"])
    s.click(r'^(\w+)\s+button "Save"'); s.wait(r'Save notes.toml empty\?')
    assert read("notes.toml") == "first later", "it is empty without a question"
    s.click(r'^(\w+)\s+button "Save it empty"'); until(lambda: read("notes.toml") == "", "it is not empty")
    s.click(r'^(\w+)\s+button "test_happs_one" +at [5-9]'); s.click(r'^(\w+)\s+text "win.txt"')
    s.click(r'^(\w+)\s+button "Edit"'); s.click(r'^(\w+)\s+.*code editor'); s.ui("ui_key", keys=["ctrl+Home"]); s.ui("ui_type", text="0")
    s.click(r'^(\w+)\s+button "Save"'); until(lambda: read("win.txt") != "one\r\ntwo\r\n", "win.txt is not saved")
    assert read("win.txt") == "0one\r\ntwo\r\n", repr(read("win.txt"))


def code_branch(s):
    """A branch without the open file shows its top, not an error."""
    s.click(r'^(\w+)\s+text "LICENSE"'); s.wait(r'Free for all')
    s.click(r'^(\w+)\s+button "trunk" = "Coll'); s.click(r'^(\w+)\s+.*list item.*"side"')
    s.wait(r'LICENSE is not on this branch'); s.wait(r'text "papers"'); s.gone(r'Could not open this file')


def code_page(s):
    """Another branch keeps the folder, hidden files show when asked, a folder has a time and its path, and a file says its lines."""
    s.wait(r'text "a.txt"')
    s.click(r'^(\w+)\s+button "trunk" = "Coll'); s.click(r'^(\w+)\s+.*list item.*"side"')
    s.wait(r'text "a.txt"'); s.wait(r'button "side" = "Coll')
    s.click(r'^(\w+)\s+text "a.txt"'); s.wait(r'1 line, 4 B')
    s.click(r'^(\w+)\s+button "test_happs_one" +at [5-9]'); s.click(r'^(\w+)\s+button "Show \d+ hidden"'); s.wait(r'text ".foundry"')
    s.click(r'^(\w+)\s+button "What to do with papers"'); s.click(r'^(\w+)\s+.*"Copy path"'); s.wait(r'Copied the path')
    s.picture("hidden")


def issue_leave(s):
    """What is typed in an issue is not lost by a press beside the dialog, Cancel or a tab. A name that is typed counts."""
    s.click(r'^(\w+)\s+button "New issue"')
    s.click(r'^(\w+)\s+text field "A short summary'); s.ui("ui_type", text="Long thoughts")
    s.ui("ui_click", x=30, y=600); time.sleep(0.5); s.wait(r'Long thoughts')
    s.click(r'^(\w+)\s+button "Cancel"'); s.wait(r'Leave without saving\?')
    s.picture("asked")
    s.click(r'^(\w+)\s+button "Cancel" +at \d+,[3-5]\d\d'); s.wait(r'Long thoughts')
    s.click(r'^(\w+)\s+text field "Name or key"'); s.ui("ui_type", text="Ann")
    s.click(r'^(\w+)\s+button "Open the issue"')
    until(lambda: any(p["foundry"] == REPO for p in ask("blood_foundry", "issues", "project_list") or []), "no project was made")
    until(lambda: [(i["title"], i["assignees"]) for i in issues("issue_list") or []] == [("Long thoughts", ["Ann"])], "the name is not kept")
    for n in ("one", "two", "three"): issues("label_set", name=n, color="#0e8a16", description="")
    s.click(r'^(\w+)\s+button "Code"'); s.click(r'^(\w+)\s+button "Issues'); s.click(r'^(\w+)\s+text "Long thoughts"')
    s.ui("ui_resize", width=1240, height=1300); ids = [s.wait(rf'^(\w+)\s+button "{n}"')[1] for n in ("one", "two", "three")]
    for i in ids: s.ui("ui_click", on=i)
    until(lambda: issues("issue_list")[0]["labels"] == ["one", "two", "three"], "a label is lost")
    s.picture("labels")
    s.click(r'^(\w+)\s+.*"Write a comment'); s.ui("ui_type", text="Hm")
    s.click(r'^(\w+)\s+button "Code"'); s.wait(r'Your comment is not added yet')
    s.click(r'^(\w+)\s+button "Leave"'); s.wait(r'text "notes.toml"')


def commits(s):
    """By day, found by id, and the files at one of them."""
    c = repo("repo_list_commits", branch="trunk", limit=2)[1]["hash"]
    s.wait(r'Commits on')
    s.picture("days")
    s.click(r'^(\w+)\s+text field "Find by message'); s.ui("ui_type", text=c[:12])
    s.gone(rf'Files at (?!{c[:10]})')
    s.click(rf'^(\w+)\s+button "Files at {c[:10]}"'); s.wait(r'as they were at the commit')


def new_repository(s):
    """With a README that says what it is for."""
    name = "test_happs_two"
    try:
        s.click(r'^(\w+)\s+text field "my_notes"'); s.ui("ui_type", text=name)
        s.click(r'^(\w+)\s+text field "What this repository is for"'); s.ui("ui_type", text="For a test")
        s.picture("form")
        s.click(r'^(\w+)\s+button "Make the repository"')
        until(lambda: (ask("blood_foundry", "repo", "repo_read_file", {"req": {"repo_name": name, "branch": "trunk", "path": "README.md"}}) or {}).get("content") == "# test_happs_two\n\nFor a test\n", "no README")
        s.wait(r'README.md')
    finally: ask("blood_foundry", "server", "server_delete_repository", {"repo_name": name})


def code_tag(s):
    """A tag in the list of branches opens its files."""
    s.click(r'^(\w+)\s+button "trunk" = "Coll'); s.click(r'^(\w+)\s+.*"Tag old"')
    s.wait(r'as they were at the tag old')
    s.click(r'^(\w+)\s+text "notes.toml"'); s.wait(r'a = 1')


def code_download(s):
    files_download(s)


def issues(method, **more): return ask("blood_foundry", "issues", method, {"req": {"project": f"{REPO}/{REPO}", **more}})


def issues_first(s):
    """The first issue makes the project, with all that is said of it. Then it is changed, and closed with what was typed."""
    s.click(r'^(\w+)\s+button "New issue"')
    s.click(r'^(\w+)\s+text field "A short summary'); s.ui("ui_type", text="The door squeaks")
    s.click(r'^(\w+)\s+button "Not said"'); s.click(r'^(\w+)\s+.*"Major"')
    s.click(r'^(\w+)\s+button "Open the issue"')
    until(lambda: any(p["foundry"] == REPO for p in ask("blood_foundry", "issues", "project_list") or []), "no project was made")
    one = until(lambda: issues("issue_list"), "no issue was made")[0]
    assert (one["title"], one.get("priority"), one.get("issue_type")) == ("The door squeaks", "major", None), one
    issues("label_set", name="house", color="#0e8a16", description="")
    s.click(r'^(\w+)\s+button "Edit"')
    fill(s, r'^(\w+)\s+text field "A short summary', "The door is silent")
    s.click(r'^(\w+)\s+button "Save"')
    until(lambda: issues("issue_list")[0]["title"] == "The door is silent", "the title is not changed")
    s.click(r'^(\w+)\s+button "Not planned"'); s.click(r'^(\w+)\s+.*"Next"')
    until(lambda: issues("issue_list")[0].get("scheduling") == "next", "When is not changed")
    s.click(r'^(\w+)\s+.*"Write a comment'); s.ui("ui_type", text="Oil helped")
    s.picture("open")
    s.click(r'^(\w+)\s+button "Close with comment"')
    until(lambda: issues("issue_list")[0]["status"] == "closed", "it is not closed")
    assert [c["body"] for c in issues("comment_list", sid=one["sid"])] == ["Oil helped"], "the comment is lost"
    s.click(r'^(\w+)\s+button "Delete"')
    s.click(r'^(\w+)\s+button "Delete issue"')
    until(lambda: issues("issue_list") == [], "it is not deleted")


def issues_plan(s):
    """Labels, a milestone and a board are made, and a card is moved."""
    ask("blood_foundry", "issues", "project_create", {"req": {"name": REPO, "description": "", "foundry": REPO}})
    it = issues("issue_create", title="Paint", body="", labels=[], assignees=[])
    issues("issue_create", title="Floor", body="", labels=["house"], assignees=["Ann"], priority="critical", due_date=1800000000)
    issues("issue_create", title="Wall", body="", labels=[], assignees=[], priority="low")
    issues("label_set", name="old", color="d73a4a", description="")
    s.click(r'^(\w+)\s+button "To the issues"'); s.wait(r'"Floor"'); s.click(r'^(\w+)\s+button "Newest first"'); s.click(r'^(\w+)\s+.*list item.*"Most urgent first"')
    time.sleep(0.5); at = lambda t: int(s.wait(rf'text "{t}".*at \d+,(\d+)')[1])
    assert at("Floor") < at("Wall") < at("Paint"), "not the most urgent first"
    s.picture("list")
    s.click(r'^(\w+)\s+\w+ "Labels"')
    s.click(r'^(\w+)\s+button "New label"'); s.click(r'^(\w+)\s+text field "design"'); s.ui("ui_type", text="house")
    s.click(r'^(\w+)\s+button "Save"')
    until(lambda: [x["name"] for x in issues("label_list")] == ["house", "old"], "no label was made")
    s.picture("labels")
    s.click(r'^(\w+)\s+\w+ "Milestones"')
    s.click(r'^(\w+)\s+button "New milestone"'); s.click(r'^(\w+)\s+text field "First version"'); s.ui("ui_type", text="Spring")
    s.click(r'^(\w+)\s+button "Save"')
    mile = until(lambda: issues("milestone_list"), "no milestone was made")[0]
    s.click(r'^(\w+)\s+button "Close"')
    until(lambda: issues("milestone_list")[0]["state"] == "closed", "the milestone is not closed")
    assert issues("milestone_list")[0]["title"] == "Spring"
    issues("issue_update", sid=it["sid"], milestone_sid=mile["sid"])
    s.click(r'^(\w+)\s+\w+ "Labels"'); s.click(r'^(\w+)\s+\w+ "Milestones"')
    s.wait(r'1 open, 0 closed', 35)
    s.picture("milestones")
    s.click(r'^(\w+)\s+button "Delete milestone Spring"'); s.click(r'^(\w+)\s+button "Delete milestone"')
    until(lambda: not issues("milestone_list"), "the milestone is still there")
    assert issues("issue_get", sid=it["sid"])["milestone_sid"] == "", "the issue still names it"
    s.click(r'^(\w+)\s+\w+ "Board"')
    s.click(r'^(\w+)\s+button "Make a board"')
    m = s.wait(r'^\w+\s+button "#1 Paint.*at (\d+),(\d+)')
    x, y = int(m[1]) + 60, int(m[2]) + 40
    s.ui("ui_drag", x=x, y=y, to_x=x + 240, to_y=y + 20)
    # It stands there at once, and the next one does not wait for the answer.
    m = s.wait(r'^\w+\s+button "#\d.*at (\d{3}),(\d+) size 196'); x, y = int(m[1]) + 60, int(m[2]) + 40
    s.ui("ui_drag", x=x, y=y, to_x=x + 480, to_y=y + 20)
    place = lambda: sorted(i["board_column"] for i in issues("issue_list"))
    until(lambda: [c for c in place() if c] == ["In Progress", "Review"], "two quick moves are not both kept")
    time.sleep(1)
    s.picture("board")
    s.click(r'^(\w+)\s+button "#1 Paint')
    s.wait(r'No description provided')


def users(): return ask("blood_foundry", "repo", "repo_get_users", {"repo_name": REPO})


def access(s):
    """Everybody can read; a person is added, gets another right, and is taken off."""
    key = "ab" * 32
    s.click(r'^(\w+)\s+switch "Everybody can read"')
    until(lambda: users().get("public_read"), "it is not public")
    s.click(r'^(\w+)\s+button "Add a person"')
    s.click(r'^(\w+)\s+text field "Key"'); s.ui("ui_type", text=key)
    s.click(r'^(\w+)\s+text field "Name"'); s.ui("ui_type", text="Test person")
    s.click(r'^(\w+)\s+button "Choose files"')
    until(lambda: [(u["pubkey"], u["name"]) for u in users()["writers"]] == [(key, "Test person")], "the person is not on the list")
    assert users().get("public_read"), "the list took the other switch along"
    s.picture("people")
    s.click(r'^(\w+)\s+button "Can change" = "Collapsed"'); s.click(r'^(\w+)\s+.*"Can read"(?! = "Coll)')
    until(lambda: [u["name"] for u in users()["readers"]] == ["Test person"] and not users()["writers"], "the right is not another one")
    s.click(r'^(\w+)\s+button "Take Test person off the list"'); s.click(r'^(\w+)\s+button "Take off"')
    until(lambda: not users()["readers"], "the person is still there")


def settings(s):
    """The rule for signatures, one file, out of the list and back, and the file brought in again."""
    path = [r["path"] for r in ask("blood_foundry", "server", "server_list_repositories") if r["name"] == REPO][0]
    there = lambda: REPO in [r["name"] for r in ask("blood_foundry", "server", "server_list_repositories")]
    file = os.path.expanduser(f"~/Downloads/{REPO}.foundry.zst")
    assert not os.path.exists(file), f"{file} is there already"
    try:
        s.ui("ui_resize", width=1240, height=1500); s.wait(r'"Are not signed"'); time.sleep(0.5)
        s.click(r'^(\w+)\s+button "Are not signed"'); s.click(r'^(\w+)\s+.*"Are signed when it can be done"')
        until(lambda: ask("blood_foundry", "repo", "repo_get_signing_policy", {"repo_name": REPO})["mode"] == "advisory", "the rule is not changed")
        s.picture("signatures")
        s.click(r'^(\w+)\s+button "Export to one file"')
        until(lambda: os.path.exists(file) and os.path.getsize(file) > 0, "no file came")
        s.click(r'^(\w+)\s+button "Take out of the list…"'); s.click(r'^(\w+)\s+button "Take it out"')
        until(lambda: not there(), "it is still in the list")
        s.click(r'^(\w+)\s+button "A repository that exists already"'); s.click(r'^(\w+)\s+.*"Register one on this disk…"')
        s.click(r'^(\w+)\s+text field "/path/to/db.foundry"'); s.ui("ui_type", text=path)
        s.click(r'^(\w+)\s+button "Register"')
        until(there, "it is not in the list again")
        s.gone(r'text field "/path/to/db.foundry"')
        ask("blood_foundry", "server", "server_delete_repository", {"repo_name": REPO})
        s.click(r'^(\w+)\s+button "A repository that exists already"'); s.click(r'^(\w+)\s+.*"Import a file…"')
        s.click(r'^(\w+)\s+text field "Path of a file"'); s.ui("ui_type", text=file)
        s.click(r'^(\w+)\s+button "Choose the file"'); s.wait(r'text "test_happs_one.foundry.zst"')
        s.picture("import")
        s.click(r'^(\w+)\s+button "Import"')
        until(lambda: there() and read("notes.toml") == "a = 1\n", "the file is not imported", 20)
    finally:
        if os.path.exists(file): os.remove(file)


def merges(s):
    """Commits without a change of a file can be merged, the merge commit opens, and then there is nothing to merge. Another choice for conflicts asks again by itself."""
    s.wait(r'text "No file changes', find="No file changes")
    s.click(r'^(\w+)\s+button "Stop the merge"', find="Stop the merge"); s.click(r'^(\w+)\s+.*list item.*"Take the source')
    time.sleep(1); s.wait(r'text "No file changes', find="No file changes"); s.gone(r'Preview first')
    s.click(r'^(\w+)\s+button "Merge"(?! \[dis)', find='Merge'); s.click(r'^(\w+)\s+button "Merge" +at \d+,[3-6]\d\d')
    top = lambda: repo("repo_list_commits", branch="trunk", limit=1)[0]["hash"]
    s.wait(r'Merged into trunk', find="Merged into"); s.picture("merged")
    s.click(rf'^(\w+)\s+.*"Merge commit {top()[:10]}', find="Merge commit"); s.wait(r'button "Tag this commit"')
    s.click(r'^(\w+)\s+button "Branches and tags"')
    s.wait(r'text "Nothing to merge', find="Nothing to merge"); s.wait(r'button "Merge" \[disabled\]', find='Merge')
    s.picture("nothing")
    s.click(r'^(\w+)\s+button "old"', find="old"); s.wait(r'as they were at the tag old')


LINKS = "[the licence](LICENSE) [up](../LICENSE) [deep](deep) [gone](no.md) [part](#part)\n"


def code_links(s):
    """Links of a README, a file, an issue and a comment open what they name. What goes to the Trash is counted at once."""
    s.ui("ui_resize", width=1240, height=1500); time.sleep(0.5)
    s.wait(r'button "the licence"', find="the licence"); s.click(r'^(\w+)\s+button "gone"', find="gone"); s.wait(r'no.md is not in this repository')
    s.click(r'^(\w+)\s+button "part"', find="part"); s.wait(r'cannot be opened here')
    s.click(r'^(\w+)\s+button "the licence"', find="the licence"); s.wait(r'Free for all')
    s.click(r'^(\w+)\s+button "test_happs_one" +at [5-9]'); s.click(r'^(\w+)\s+text "papers"'); s.click(r'^(\w+)\s+text "page.md"')
    s.click(r'^(\w+)\s+button "deep"'); s.wait(r'text "b.txt"')
    ask("blood_foundry", "issues", "project_create", {"req": {"name": REPO, "description": "", "foundry": REPO}})
    sid = issues("issue_create", title="Read it", body="See [the folder](papers/deep).", labels=[], assignees=[])["sid"]
    issues("comment_create", issue_sid=sid, body="And [the licence](LICENSE).")
    s.click(r'^(\w+)\s+button "Issues'); s.click(r'^(\w+)\s+text "Read it"')
    s.click(r'^(\w+)\s+button "the folder"'); s.wait(r'text "b.txt"')
    s.click(r'^(\w+)\s+button "Issues'); s.click(r'^(\w+)\s+text "Read it"')
    s.click(r'^(\w+)\s+button "the licence"', find="the licence"); s.wait(r'Free for all')
    s.click(r'^(\w+)\s+button "What to do with this file"'); s.click(r'^(\w+)\s+.*"Move to Trash"')
    s.click(r'^(\w+)\s+button "Move to Trash" +at \d+,8\d\d'); s.wait(r'button "Trash 1"', 5)


def files_links(s):
    """The same in Files: a file above, a folder, and what is not there."""
    s.click(r'^(\w+)\s+button "gone"'); s.wait(r'papers/no.md is not in this folder')
    s.click(r'^(\w+)\s+button "deep"'); s.wait(r'text "b.txt"')


def files_upload(s):
    """Files that are chosen go into the folder that was open then."""
    s.click(r'^(\w+)\s+button "New"'); s.click(r'^(\w+)\s+button "Upload')
    for name in ("happs.py", "../../Makefile"):
        s.click(r'^(\w+)\s+text field "Path of a file"'); s.ui("ui_key", keys=["ctrl+a"]); s.ui("ui_type", text=f"{HERE}/{name}")
        s.click(r'^(\w+)\s+button "Choose files"')
        if name == "happs.py": s.picture("box")
    until(lambda: {"happs.py", "Makefile"} <= set(names("papers")), "not both came")


def files_hide(s):
    """More hidden names than a window keeps for the next time: it is said."""
    s.wait(r'text "deep"'); s.ui("ui_key", keys=["ctrl+a"]); s.wait(r'51 (items )?(selected|picked)|52')
    s.click(r'^(\w+)\s+button "More actions"'); s.click(r'^(\w+)\s+button "Hide"'); s.wait(r'More is hidden than Files can remember')
    s.picture("said")


def issue_new(s):
    """A new issue from the board and from an open issue. A name that was typed and left is gone, and nothing asks about it."""
    s.ui("ui_resize", width=1240, height=1500); time.sleep(0.5)
    ask("blood_foundry", "issues", "project_create", {"req": {"name": REPO, "description": "", "foundry": REPO}})
    for t, st in (("Paint", "in_progress"), ("Floor", "closed")): issues("issue_update", sid=issues("issue_create", title=t, body="", labels=["house"], assignees=["Ann"])["sid"], status=st)
    issues("label_set", name="house", color="#0e8a16", description="")
    s.click(r'^(\w+)\s+button "To the issues"'); s.click(r'^(\w+)\s+\w+ "Labels"'); s.wait(r'text "house"')
    s.wait(r'text "1" +at 1\d\d\d'); s.picture("labels")
    s.click(r'^(\w+)\s+\w+ "Board"'); s.click(r'^(\w+)\s+button "Make a board"'); s.wait(r'"In progress"|#1 In progress'); s.picture("board")
    s.click(r'^(\w+)\s+button "New issue"')
    s.click(r'^(\w+)\s+text field "Name or key"'); s.ui("ui_type", text="Bob")
    s.click(r'^(\w+)\s+button "Cancel"'); s.click(r'^(\w+)\s+button "Leave it"')
    s.click(r'^(\w+)\s+text "Paint"')
    s.click(r'^(\w+)\s+button "Edit"'); s.wait(r'Change the issue'); s.click(r'^(\w+)\s+button "Cancel"'); s.gone(r'Leave without saving'); s.gone(r'Change the issue')
    # A comment that is not added stays with its issue.
    s.click(r'^(\w+)\s+.*"Write a comment'); s.ui("ui_type", text="Hm")
    s.click(r'^(\w+)\s+button "New issue"'); s.click(r'^(\w+)\s+text field "A short summary'); s.ui("ui_type", text="Door"); s.click(r'^(\w+)\s+button "Open the issue"')
    until(lambda: "Door" in [i["title"] for i in issues("issue_list")], "it is not made"); s.wait(r'text "Paint"'); s.wait(r'= "Hm"')
    fill(s, r'^(\w+)\s+text field "Name or key"', "Cas")
    s.click(r'^(\w+)\s+button "Delete"'); s.click(r'^(\w+)\s+button "Delete issue"'); s.click(r'^(\w+)\s+text "Door"')
    s.click(r'^(\w+)\s+button "All issues"'); s.gone(r'Leave without'); s.wait(r'button "New project"')


def settings_gone(s):
    """A repository that is deleted does not ask about its settings."""
    there = lambda: REPO in [r["name"] for r in ask("blood_foundry", "server", "server_list_repositories")]
    s.ui("ui_resize", width=1240, height=1500); time.sleep(0.5)
    fill(s, r'^(\w+)\s+text field "What this repository is for"', "Mine")
    s.click(r'^(\w+)\s+button "Delete[^"]*…?"', find="Delete"); s.picture("asked")
    s.click(rf'^(\w+)\s+text field "{REPO}"'); s.ui("ui_type", text=REPO); s.click(r'^(\w+)\s+button "Delete repository" +at \d+,8\d\d')
    until(lambda: not there(), "it is still there"); s.gone(r'The settings are not saved'); s.wait(r'button "A repository that exists already"')


def settings_two(s):
    """A change of somebody else stays when another field is saved."""
    fill(s, r'^(\w+)\s+text field "What this repository is for"', "Mine")
    ask("blood_foundry", "repo", "repo_set_settings", {"req": {"repo_name": REPO, "description": "of a test", "default_branch": "side"}})
    s.click(r'^(\w+)\s+button "Save"')
    now = lambda: (lambda r: (r["description"], r["default_branch"]))(ask("blood_foundry", "repo", "repo_get_settings", {"repo_name": REPO}))
    until(lambda: now() == ("Mine", "side"), "the branch of somebody else is gone"); time.sleep(1.5)
    fill(s, r'^(\w+)\s+text field "What this repository is for"', "Mine again")
    ask("blood_foundry", "repo", "repo_set_settings", {"req": {"repo_name": REPO, "description": "Theirs", "default_branch": "side"}})
    s.click(r'^(\w+)\s+button "Save"'); s.wait(r'The description is now “Theirs”'); assert now()[0] == "Theirs"
    s.picture("both")
    s.click(r'^(\w+)\s+button "Save"'); until(lambda: now() == ("Mine again", "side"), "mine is not saved")


def branches(s):
    """The two sides are filled in and compared at once. What a branch has more, all its lines in one page, and a tag at a commit, whose files open."""
    write("more.txt", "more\n", "side"); write("more2.txt", "more\n", "side")
    s.wait(r'commits? of side that trunk has not', find="of side that")
    s.click(r'^(\w+)\s+button "What to do with side"'); s.click(r'^(\w+)\s+.*"Compare with trunk"')
    s.wait(r'3 commits of side that trunk has not', find="commits of side")
    s.picture("ahead")
    s.ui("ui_scroll", x=700, y=500, dy=600)
    s.click(r'^(\w+)\s+button "All changed lines"')
    s.wait(r'more2.txt'); s.wait(r'text "more.txt"')
    s.click(r'^(\w+)\s+button "Fold"'); s.wait(r'Its lines are folded away')
    s.picture("lines")
    s.click(r'^(\w+)\s+button "Tag this commit"'); s.click(r'^(\w+)\s+text field "v1.0"'); s.ui("ui_type", text="first")
    s.click(r'^(\w+)\s+button "Make the tag"')
    until(lambda: ask("blood_foundry", "repo", "repo_list_tags", {"repo_name": REPO}) == ["first"], "no tag was made")
    s.click(r'^(\w+)\s+button "Browse the files"')
    s.wait(r'You see the files as they were at the commit'); s.wait(r'text "more2.txt"')
    s.picture("files")


def sync(s):
    """The page shows, and refuses a key that is none. Nothing is sent: a Foundry that is added is called at once."""
    s.click(r'^(\w+)\s+button "Share by key"'); s.click(r'^(\w+)\s+text field "64 characters"'); s.ui("ui_type", text="abc")
    s.wait(r'This is not a key of 64 characters')
    s.wait(r'button "Share" \[disabled\]')
    s.picture("share")
    s.click(r'^(\w+)\s+button "Cancel"')
    s.click(r'^(\w+)\s+button "Add one for every copy"'); s.wait(r'every copy syncs with it')
    s.picture("target")


def trash(s):
    """All of it comes back at once."""
    for p in ("notes.toml", "papers"): repo("repo_trash_file", branch="trunk", path=p)
    s.click(r'^(\w+)\s+button "Refresh Trash"')
    s.click(r'^(\w+)\s+button "Restore all"'); s.click(r'^(\w+)\s+button "Restore all"  at \d+,[3-6]\d\d')
    until(lambda: read("notes.toml") == "a = 1\n" and read("papers/deep/b.txt") == "two\n", "not all came back")


PARTS = {
    "files_folder": (files_folder, "files", f"main?repo={REPO}"),
    "files_edit": (files_edit, "files", f"main?repo={REPO}&viewing=notes.toml"),
    "files_new": (files_new, "files", f"main?repo={REPO}"),
    "files_move": (files_move, "files", f"main?repo={REPO}"),
    "files_delete": (files_delete, "files", "main"),
    "files_empty": (files_empty, "files", f"main?repo={REPO}&trash=true"),
    "files_keep": (files_keep, "files", f"main?repo={REPO}&viewing=notes.toml"),
    "issues_keep": (issues_keep, "foundry", "main"),
    "files_download": (files_download, "files", f"main?repo={REPO}&viewing=test_happs_down.toml"),
    "code_upload": (code_upload, "foundry", f"repo?repo={REPO}"),
    "code_edit": (code_edit, "foundry", f"repo?repo={REPO}&branch=side&file=notes.toml"),
    "code_new": (code_new, "foundry", f"repo?repo={REPO}"),
    "code_then": (code_then, "foundry", f"repo?repo={REPO}&commit=COMMIT"),
    "code_leave": (code_leave, "foundry", f"repo?repo={REPO}&file=notes.toml"),
    "code_keep": (code_keep, "foundry", f"repo?repo={REPO}&file=notes.toml"),
    "code_branch": (code_branch, "foundry", f"repo?repo={REPO}"),
    "merges": (merges, "foundry", f"branches?repo={REPO}"),
    "settings_two": (settings_two, "foundry", f"settings?repo={REPO}"),
    "code_links": (code_links, "foundry", f"repo?repo={REPO}"),
    "files_links": (files_links, "files", f"main?repo={REPO}&dir=papers&viewing=papers/page.md"),
    "files_upload": (files_upload, "files", f"main?repo={REPO}&dir=papers"),
    "files_hide": (files_hide, "files", f"main?repo={REPO}&dir=papers"),
    "issue_new": (issue_new, "foundry", f"plan?repo={REPO}"),
    "settings_gone": (settings_gone, "foundry", f"settings?repo={REPO}"),
    "code_page": (code_page, "foundry", f"repo?repo={REPO}&dir=papers"),
    "issue_leave": (issue_leave, "foundry", f"issues?repo={REPO}"),
    "commits": (commits, "foundry", f"commits?repo={REPO}"),
    "new_repository": (new_repository, "foundry", "main?creating=true"),
    "code_tag": (code_tag, "foundry", f"repo?repo={REPO}"),
    "code_download": (code_download, "foundry", f"repo?repo={REPO}&file=test_happs_down.toml"),
    "issues_first": (issues_first, "foundry", f"issues?repo={REPO}"),
    "issues_plan": (issues_plan, "foundry", f"plan?repo={REPO}"),
    "access": (access, "foundry", f"access?repo={REPO}"),
    "settings": (settings, "foundry", f"settings?repo={REPO}"),
    "branches": (branches, "foundry", f"branches?repo={REPO}"),
    "sync": (sync, "foundry", f"sync?repo={REPO}"),
    "trash": (trash, "foundry", f"trash?repo={REPO}"),
}


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--pictures", default="")
    a.add_argument("words", nargs="*")
    a = a.parse_args()
    parts = {n: p for n, p in PARTS.items() if not a.words or any(w in n for w in a.words)}
    there = {r["name"] for r in ask("blood_foundry", "server", "server_list_repositories")}
    assert REPO not in there, f"{REPO} is there already: of a run that was stopped. Remove it."
    bad = 0
    with Ui() as ui:
        for name, (use, folder, page) in parts.items():
            assert ask("blood_foundry", "server", "server_create_repository", {"req": {"name": REPO, "description": "of a test"}}), "no repository"
            for path, text in (("notes.toml", "a = 1\n"), ("test_happs_down.toml", "a = 1\n"), ("papers/a.txt", "one\n"), ("papers/deep/b.txt", "two\n")): write(path, text)
            then = repo("repo_list_commits", branch="trunk", limit=1)[0]["hash"]
            repo("repo_create_branch", name="side", from_branch="trunk") if name in ("code_edit", "code_page", "code_branch", "merges", "settings_two", "branches") else None
            if name == "files_move": ask("blood_foundry", "server", "server_create_repository", {"req": {"name": TWO, "description": ""}})
            if name.endswith("_links"):
                for path, text in (("LICENSE", "Free for all\n"), ("README.md", LINKS), ("papers/page.md", LINKS)): write(path, text)
            if name == "files_hide":
                for i in range(50): write(f"papers/{i:02}{'x' * 70}.txt", "")
            if name == "code_branch": write("LICENSE", "Free for all\n")
            if name == "files_empty":
                for path in ("notes.toml", "papers"): repo("repo_trash_file", branch="trunk", path=path)
            if name in ("code_tag", "merges"): repo("repo_create_tag", name="old", at_branch="trunk", at_commit="")
            if name in ("code_then", "code_tag"): write("notes.toml", "a = 9\n")
            try: happ(ui, HNAV, f"{HAPPS}/{folder}", f"test_{name}", page.replace("COMMIT", then), use, a.pictures); print("ok", name, flush=True)
            except Exception as e: bad += 1; print("FAILED", name, str(e)[:6000], flush=True)
            finally:
                ask("blood_foundry", "server", "server_delete_repository", {"repo_name": REPO})
                if name == "files_move": ask("blood_foundry", "server", "server_delete_repository", {"repo_name": TWO})
    sys.exit(bad > 0)


if __name__ == "__main__": main()
