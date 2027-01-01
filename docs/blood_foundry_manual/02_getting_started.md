# Getting Started

**Start `blood_foundry`, open it in Hero Navigator (`hnav`) or `hfoundry_ui`, create your first repository, and sync it with Git or another Hero in five minutes.**

## Prerequisites and Service Check

Blood Foundry installs two binaries into `~/hero/bin`: `hfoundry` (the server and CLI) and `hfoundry_ui` (the standalone desktop window). Confirm the server is running before opening any UI:

```bash
hfoundry --status          # prints running state (exit 0 when active, 3 when stopped)
hfoundry --health          # checks live readiness on rpc_bin.sock
```

If the service is not yet installed or running, build, install, and start it under `hero_proc` from the repository root:

```bash
make run                   # builds hfoundry + hfoundry_ui, installs to ~/hero/bin, restarts service
hfoundry --logs -n 50      # inspect recent server logs
```

## Three Ways to Work with Foundry

All three talk to the same live `blood_foundry` service over its binary RPC socket (`rpc_bin.sock`).

| Surface | Binary / Entry | Best for |
|---|---|---|
| **Hero Navigator (`hnav`)** | `hnav --app services/blood_foundry/happs2/foundry` (and `happs2/files`) | Everyday browsing of repositories, files, issues, commits, branches, sharing, WebSync, and fleet storage inside the Navigator shell. |
| **Standalone Desktop Window (`hfoundry_ui`)** | `hfoundry_ui [repo]` | GitHub-style native desktop workspace with code editor, conflict resolution, drag-and-drop Kanban board, and keyboard shortcuts (`Cmd+K`, `Cmd+S`). |
| **Command Line & RPC (`hfoundry`)** | `hfoundry blood_foundry <cmd>` or `/local/blood_foundry/api/<domain>/rpc` | Fast shell workflows, scripting, service lifecycle (`--start`, `--stop`, `--status`), and programmatic integration via `hero_router`. |

## Five-Minute Walkthrough

### Step 1: Open Foundry in Hero Navigator

Launch the Foundry app directly in `hnav` (pass `--light` if you prefer light mode):

```bash
hnav --app services/blood_foundry/happs2/foundry --light
```

The left sidebar lists **Repositories**, your individual repositories, and **Admin** pages (**Fleet and storage** and **From another Foundry**). To open the everyday folder view instead, launch the companion **Files** app:

```bash
hnav --app services/blood_foundry/happs2/files --light
```

To open the standalone desktop window directly on one repository, run:

```bash
hfoundry_ui atlas_notes
```

### Step 2: Create a Repository and Browse Files

Click **New repository**, enter a name (letters, digits, `_`, and `-`) and a short description, and select **Create repository**. Foundry initializes the `db.foundry` file with a default `trunk` branch and opens the **Code** tab.

<!-- mdbooklet:image width="100%" align="center" caption="Repository Code view in Hero Navigator (hnav), showing the branch picker, folder hierarchy, upload dropzone, and rendered README.md" -->
![Repository Code view showing folders and rendered README](img/02_files_code.png)

From the **Code** tab you can:

- **Switch branches** using the dropdown next to the repository name.
- **Browse folders and files** with syntax highlighting for source code and automatic Markdown rendering for `README.md`.
- **Upload or drag-and-drop files** directly into the active branch; each upload commits atomically.
- **Find any file** across the entire branch using **Find a file by name…**.

### Step 3: Track Tasks and Bugs in Issues

Open the **Issues** tab inside your repository. Because Foundry stores issue projects directly inside a repository as OSIS records, click **New project** once to initialize a project, then click **New issue** to log tasks, bugs, or feature requests.

<!-- mdbooklet:image width="100%" align="center" caption="Repository Issues tab in Hero Navigator (hnav), showing Open/Closed counts, label/priority/kind filters, and status badges" -->
![Repository Issues tab with filters and priority labels](img/03_issues.png)

Filter issues by status (**Open**, **In progress**, **Closed**), priority (**critical**, **major**, **minor**, **low**), kind (**Bug**, **Feature**, **Task**, **Docs**), or custom labels. Click any issue row to read its description, post comments, or close and reopen it.

### Step 4: Sync with Git, Forge, or Another Hero

Blood Foundry works seamlessly alongside both Git/Forge workflows and peer-to-peer Hero replication:

- **Sync with Forgejo / Git:** Pair a repository using `hero_forge_foundry_syncer`. Commits imported from Git preserve `Forge-Commit`, `Forge-Author`, and `Forge-Date` trailers so the **Commits** view displays original authorship and Forge links.
- **Sync with another Hero:** Open **Sync and sharing** inside the repository (or **Share** in the **Files** app) to stay in step with your other Heroes automatically after every change and every minute.
- **Publish selectively with WebSync:** Enable **Web sync** in the **Sync and sharing** tab to expose chosen branches and PCRE path patterns read-only or read-write to remote Heroes.

<!-- mdbooklet:page-break -->

## Essential CLI Quick Reference

Every everyday repository action is also one command away from your terminal using `hfoundry <service> <command>`:

```bash
hfoundry blood_foundry list                            # list repositories
hfoundry blood_foundry create atlas_notes              # create a new repository
hfoundry blood_foundry put atlas_notes README.md "# Hi" # write and commit a file
hfoundry blood_foundry ls atlas_notes                  # list files on trunk
hfoundry blood_foundry cat atlas_notes README.md       # read a file
hfoundry blood_foundry log atlas_notes trunk           # inspect recent commits
hfoundry blood_foundry branch atlas_notes draft        # create a branch from trunk
hfoundry blood_foundry merge atlas_notes draft         # merge draft into trunk
```

See [CLI and Service Operations](05_cli_and_operations.md) for server flags, JSON-RPC examples, and environment configuration.

<!-- mdbooklet:page-break -->
