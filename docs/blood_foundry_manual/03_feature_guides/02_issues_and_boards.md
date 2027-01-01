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

## The Board and the Other Pages of Foundry

The **Issues** tab of a repository has four pages: **Issues**, **Board**, **Milestones**, and **Labels**. On the board every issue is a card with its number, title, assignees, milestone, due day, and colored labels; a card in progress says so. Drag a card to another column, or move it with `Option + Arrow`. The column of a card does not change whether the issue is open.

<!-- mdbooklet:image width="100%" align="center" caption="Kanban board of a repository in Hero Navigator (hnav), with assignees and colored labels on the cards" -->
![Kanban board in the Foundry app](../img/04_board.png)

**New issue** is at the top of every page of a repository, and in the search (`Cmd+K`). A link in an issue or a comment, such as `[notes](docs/notes.md)`, is told from the top of the repository and opens that file or folder.

### Pages and Keyboard Shortcuts

<!-- mdbooklet:avoid-break-start -->

| Page | Capabilities |
|---|---|
| **Repositories** | Search, sort, create, import, register, and delete repositories. |
| **Code** | Browse any branch, tag, or commit; syntax-highlighted viewer; Markdown renderer; edit, rename, copy, upload (several files at once), and download. |
| **Issues & Board** | Filter by status, label, milestone, priority, or kind; drag cards between Kanban columns. |
| **Commits** | By day; line-by-line changes of one commit; the files as they were then. |
| **Branches and tags** | Create and delete branches and tags; see what a merge would do, choose what happens with a file changed on both sides, and merge. |
| **Sync, Access, Trash & Settings** | Sync with other Heroes, say who may read or change, restore or empty deleted files, description, commit signing, and export. |

<!-- mdbooklet:avoid-break-end -->

| Shortcut (macOS / Linux) | Action |
|---|---|
| `Cmd+K` / `Ctrl+K` | Search pages, repositories, and the files of the open repository |
| `Cmd+S` / `Ctrl+S` | Save the file that is open in the editor, as a commit |
| `Cmd+Enter` / `Ctrl+Enter` | Save the issue, or add the comment, that is being written |
| `Cmd+R` / `Ctrl+R` | Read the page again from the server |
| `Cmd+[` and `Cmd+]` | Back and forward through the pages that were open |

### What Is Asked Before Something Is Lost

Foundry asks before you leave a page with unsaved text, save a file empty, write over a file that someone else changed meanwhile, or delete a repository (its name must be typed).

<!-- mdbooklet:page-break -->
