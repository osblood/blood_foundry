# Issues, Projects, and Kanban Boards

**Blood Foundry keeps projects, issues, comments, labels, milestones, and Kanban boards directly inside each repository as versioned OSIS records — so your issue history travels and syncs with your code.**

## Projects and Issue Workflow

Each repository can host one or more **Projects**. Because every issue mutation is stored inside the repository itself, creating, updating, or commenting on an issue produces a regular auditable history entry and replicates automatically to synced Heroes.

| Element | Purpose |
|---|---|
| **Project** | Container (`<repo>/<slug>`) grouping issues, labels, milestones, and boards inside a repository. |
| **Issue** | Numbered item (`#1`, `#2`, …) with title, Markdown description, status (`open`, `in_progress`, `closed`), priority (`critical`, `major`, `minor`, `low`), kind (`bug`, `feature`, `task`, `docs`, `story`, `epic`, `question`, `requirement`, `changerequest`), assignees, and labels. |
| **Comments** | Threaded discussion attached to an issue; authors and admins can add or delete comments. |
| **Labels & Milestones** | Color-coded tags and release milestones used to filter lists and organize sprints. |
| **Kanban Boards** | Visual column views (**Backlog**, **In Progress**, **Review**, **Done**) backed by live issue state. |

## Working in the Native `hfoundry_ui` Desktop Window

While Hero Navigator's **Foundry** app gives you the full Issues list and comment thread, the standalone **`hfoundry_ui`** desktop window (built with BloodHeroUI) adds a full GitHub-style developer workspace including a drag-and-drop **Kanban Board**, inline code editor, and three-way merge workbench.

<!-- mdbooklet:image width="100%" align="center" caption="Standalone hfoundry_ui desktop window displaying the Atlas Notes Kanban board with color-coded labels and status columns" -->
![Standalone hfoundry_ui desktop window showing Kanban board](../img/04_hfoundry_ui_board.png)

Launch `hfoundry_ui` from any terminal:

```bash
hfoundry_ui                  # opens the all-repositories list
hfoundry_ui atlas_notes      # opens directly into atlas_notes
```

`hfoundry_ui` is a pure client window — it never starts or stops the background server on its own. If the service is offline, it displays a clear status banner so you can start it with `hfoundry --start`.

### Pages and Keyboard Shortcuts in `hfoundry_ui`

<!-- mdbooklet:avoid-break-start -->

| Page | Capabilities |
|---|---|
| **Repositories** | Search, sort, create, import, register, and delete repositories. |
| **Code** | Browse any branch, tag, or commit; syntax-highlighted viewer; Markdown renderer; inline edit, rename, copy, upload, and download. |
| **Issues & Board** | Filter by status, label, milestone, priority, or assignee; drag cards between Kanban columns (or move with `Option + Arrow`). |
| **Merge** | Inspect incoming branch changes, preview conflicts, choose resolution per file, and commit the merge. |
| **Commits & Branches** | Read line-by-line diffs; create and delete branches and tags. |
| **Trash & Settings** | Restore or empty deleted files; manage description, access control, commit signing, sync peers, and export. |

<!-- mdbooklet:avoid-break-end -->

| Shortcut (macOS / Linux) | Action |
|---|---|
| `Cmd+K` / `Ctrl+K` | Open command palette to jump across files, repositories, and pages |
| `Cmd+S` / `Ctrl+S` | Commit the file currently open in the editor |
| `Cmd+R` / `Ctrl+R` | Reload the current view from the server |
| `Cmd+[` and `Cmd+]` | Navigate back and forward through visited views |

### Safety Guards and Window Settings

`hfoundry_ui` protects against accidental data loss by asking for confirmation before navigating away with unsaved edits, saving an empty file, overwriting a file changed concurrently by someone else, or deleting a repository (which requires typing the repository name).

| Environment variable | Default | Purpose |
|---|---|---|
| `FOUNDRY_SERVICE` | `blood_foundry` | Connect the window to a differently named Foundry service instance. |
| `FOUNDRY_DOWNLOADS` | `~/Downloads` | Destination folder when downloading files from a repository. |
| `FOUNDRY_PREFS` | `~/hero/var/foundry_app/theme` | File storing the persisted `light` or `dark` theme preference. |

<!-- mdbooklet:page-break -->
