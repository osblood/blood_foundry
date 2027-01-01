# Files, Staging, and Network Drive (VFS)

**Every Blood Foundry repository behaves both as a versioned code tree and as a live file system that desktop apps can edit safely through staging, trash, and `hero_router` WebDAV.**

## Everyday File Operations

Whether you work in Hero Navigator's **Foundry** app or the **Files** app, file changes go through the same repository engine:

- **Read & render:** Source files display with line numbers and syntax highlighting; Markdown files render as formatted pages with a one-click toggle to view raw source. A link to another file or folder of the repository opens it.
- **Create, edit, duplicate & move:** Rename or move individual files and entire folders without copying underlying blob content.
- **Optimistic conflict protection:** When you edit a file, Foundry checks whether another commit modified the file since you opened it. If it changed, your save is paused and you choose **Take their version** or **Write mine over it**.
- **Safe Trash and Restore:** Moving a file to Trash removes it from the active branch while preserving its original path and metadata under **Trash**. Restore puts the file back (refusing silently to overwrite if a new file already sits at that path), or **Empty trash** clears deleted items.

## Automatic Staging and Batch Commits

Rapid editors and desktop file mounts often save the same document dozens of times per minute. Rather than creating a commit per keystroke, `repo_stage` writes changes immediately to the staging area beside `db.foundry`:

- Staged files appear immediately in file listings and reads.
- After **10 seconds** without another staged write (configurable via `FOUNDRY_STAGE_IDLE_MS`), the server folds all waiting staged changes into a single commit on `trunk`.
- Files larger than **64 KiB** sent via `repo_stage` commit immediately into the shared chunk store; large files written over the VFS network drive are staged and assembled in chunks up to 1 MB so nobody sees a partial upload.
- When the server stops cleanly, all pending staged writes flush to history before exit.

## Mounting a Repository as a Network Drive

Blood Foundry implements the shared 20-method binary `vfs` domain. `hero_router` connects to `blood_foundry` over `vfs` and presents every permitted repository as a standard WebDAV network drive — with zero HTTP or WebDAV code inside `blood_foundry` itself.

An administrator opens a drive URL via `router.drive_open`, exposing repositories under `local/blood_foundry/<repository>/` for macOS Finder, Windows Explorer, or Linux file managers.

<!-- mdbooklet:avoid-break-start -->

| Desktop action on mounted drive | How Blood Foundry handles it |
|---|---|
| **Save a small file** | Staged and persisted to disk before answering; rapid saves fold into one commit. |
| **Save a large file** | Uploaded in chunks (up to 1 MB each); hidden until `upload_commit` completes; chunks stored in `dedupestor`. |
| **Read a byte range** | Reads only the specific compressed blocks covering the requested offset. |
| **Move or copy a file/folder** | Rewires tree entries without reading or re-uploading file bytes. |
| **Delete a file** | Removes it from the live tree while keeping it in commit history (does not move to Trash). |
| **Lock a file** | Recorded in `repo_list_write_locks`; prevents concurrent trunk writes by other callers. |
| **Save over a stale version** | Rejected with a `Changed` error so no concurrent edit is silently overwritten. |

<!-- mdbooklet:avoid-break-end -->

### Access and Path Rules on VFS Drives

- **Permissions follow repository access:** Read-only callers receive a read-only mount automatically; hidden repositories do not appear.
- **Protected metadata:** `.foundry/` configuration files can be read through VFS but cannot be modified or symlinked.
- **Empty folders stay intact:** Removing the last file from a directory leaves a hidden `.gitkeep` marker (omitted from drive listings) so empty folders do not vanish.
- **Upload cleanup:** Incomplete chunked uploads expire automatically one hour after their last chunk or when the server shuts down.
