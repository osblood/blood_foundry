# Overview

**Blood Foundry (`blood_foundry`) stores an entire versioned repository — files, folders, history, branches, tags, issues, and access rules — inside a single portable SQLite file (`db.foundry`).** It implements the Hero Foundry service contract in Blood, opens the exact same repository files as the Rust `hero_foundry` engine, and exposes every repository as a live workspace, CLI target, RPC API, and WebDAV network drive.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hfoundry` is one of them.

<!-- mdbooklet:image width="100%" align="center" caption="Blood Foundry Repositories overview in Hero Navigator (hnav), showing descriptions, last activity, ownership, access level, and storage usage" -->
![Blood Foundry Repositories overview in Hero Navigator](img/01_repositories.png)

## What Blood Foundry Does

Blood Foundry replaces scattered Git checkouts, issue trackers, and file shares with one unified store that runs locally on your Hero and syncs peer-to-peer with other Heroes.

<!-- mdbooklet:avoid-break-start -->

| Capability | What you get |
|---|---|
| **Single-file repositories** | Every repository lives in one `db.foundry` SQLite database — easy to back up, export, move, and verify. |
| **Files & network drive (VFS)** | Browse, upload, edit, trash, and restore files, or mount any repository in Finder or Explorer through `hero_router` WebDAV. |
| **Branches, tags & merges** | Create branches and tags, inspect line-by-line diffs, preview merges before writing, and reconcile diverging copies automatically. |
| **Built-in issue tracking** | Organize projects, issues, labels, milestones, comments, and drag-and-drop Kanban boards directly inside each repository. |
| **Peer sync & WebSync** | Replicate repositories automatically with your other Heroes, share with collaborators, or publish PCRE-filtered trees over WebSync. |
| **Byte-for-byte Rust compatibility** | Blood Foundry and Rust `hero_foundry` read, write, merge, and export the exact same `db.foundry` format and large-file chunk store. |

<!-- mdbooklet:avoid-break-end -->

## Three Ways to Work with Foundry

Choose the surface that fits your task; all three talk to the same live `blood_foundry` service over its binary RPC socket (`rpc_bin.sock`).

| Surface | Binary / Entry | Best for |
|---|---|---|
| **Hero Navigator (`hnav`)** | `hnav --app services/blood_foundry/happs2/foundry` (and `happs2/files`) | Everyday browsing of repositories, files, issues, commits, branches, sharing, WebSync, and fleet storage inside the Navigator shell. With an editor, three-way merge, a drag-and-drop Kanban board, and keyboard shortcuts (`Cmd+K`, `Cmd+S`). |
| **Standalone Desktop Window (`hfoundry_ui`)** | `hfoundry_ui [repo]` | An older window of its own. Foundry in Hero Navigator does all of it. |
| **Command Line & RPC (`hfoundry`)** | `hfoundry blood_foundry <cmd>` or `/local/blood_foundry/api/<domain>/rpc` | Fast shell workflows, scripting, service lifecycle (`--start`, `--stop`, `--status`), and programmatic integration via `hero_router`. |

## Core Storage Guarantees

Blood Foundry enforces four invariants across every write, merge, and replication round:

- **Immutable content addressing:** Every stored artifact is named by the SHA3-256 hash of its content and never mutated in place.
- **Rebuildable indexes:** Only the `blob` and `delta` tables hold ground truth; every other table is an index that `rebuild` can regenerate cleanly.
- **Atomic transactions:** Every write lands as a complete SQLite transaction or rolls back cleanly — a crash never leaves a half-written commit.
- **Deduplicated large files:** Files larger than 64 KiB are split into `libzstd`-compressed blocks in a shared `dedupestor`, storing each unique chunk once across all repositories on the machine.

## Next Steps

- Follow the [Getting Started](02_getting_started.md) walkthrough to open Foundry, create a repository, and track your first issue in five minutes.
- Explore the detailed [Feature Guides](03_feature_guides/01_files_and_vfs.md) for VFS drives, Kanban boards, branching, and WebSync.
- Review [Architecture and Performance](04_architecture.md) and [CLI and Service Operations](05_cli_and_operations.md) for internals, benchmarks, and server administration.
