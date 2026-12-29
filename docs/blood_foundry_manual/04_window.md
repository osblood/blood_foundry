# The Window

**`hfoundry_ui` is a native window on the foundry of this Hero. It looks and works like GitHub, and is made with BloodHeroUI.**

```bash
make install-ui
hfoundry_ui              # all repositories
hfoundry_ui my_project   # one of them

The window only shows and works; it never starts the server. When the foundry does not answer it says so, and `hfoundry blood_foundry --start` starts it.
```

| Page | What you do there |
|---|---|
| Repositories | find, sort, make, import, register, delete |
| Code | walk through folders at any branch, tag or commit; read files in colour and Markdown as a page; write, rename, copy, upload, download |
| Issues | search and filter; labels, milestones, people, priority, a due day; comments; close and reopen |
| Merge | see what a branch brings and what conflicts, choose what to do with that, and merge |
| Board | drag issues between columns |
| Commits, Branches | what changed, line by line; make and delete branches and tags |
| Trash | bring back what was deleted, or empty it |
| Settings | description, who may read and write, signatures, sync peers, export, delete |

| Key | |
|---|---|
| Cmd K | search files, repositories and pages |
| Cmd S | commit what you write |
| Cmd R | read again |
| Cmd [ and Cmd ] | back and forward |

On Linux it is Ctrl.

## Your Work Stays

- When somebody else changed the file that you edit, nothing is written. You choose: take theirs, or write yours over it.
- Leaving a page with unsaved work asks first. So does saving an empty file.
- Deleting a repository asks for its name.

## What It Does Not Do

- Sync with another Hero does not run by itself yet: the server does not have it. The page says so.
- A priority, type, plan or due day can be changed, but not taken away: the service has no call for it.
- While the service works on a call, the window waits for it.

## Settings

| Variable | |
|---|---|
| `FOUNDRY_SERVICE` | another service than `blood_foundry` |
| `FOUNDRY_DOWNLOADS` | where downloads go, else `~/Downloads` |
| `FOUNDRY_PREFS` | the file that keeps light or dark, else `~/hero/var/foundry_app/theme` |
