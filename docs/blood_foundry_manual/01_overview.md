# Overview

**Blood Foundry keeps a folder with its whole history, its branches and its issues in one file, and brings it from your machine to that of a friend, with no company between you.** You know such a thing as Git with a website around it. The app is called `hfoundry`.

> **Part of Hero OS.** [Hero OS](https://bloodos.twin.tf/hero-os/) is all our apps together: one place to work for people and agents, on a machine that is yours. `hfoundry` is one of them.

## Why we made it

Git was made to work without a centre. Then everybody put their code at one company, with the issues, the reviews and the rights. When that company is down, you have your code, and not the rest.

Foundry goes back to the first idea. Each Hero (a machine of yours, or an account on one) has all of it: code, history, issues, and who may read them. It is for documents and large files too, without an extra server for those. There was such a foundry in Rust, `hero_foundry`. This one is written in Blood, and works with the same files.

## What it does

| Capability | What you get |
|---|---|
| **A repository in one file** | files, history, branches, tags, issues and rights are in one SQLite file, `db.foundry`. Easy to move, to keep a copy of, and to check |
| **Files, also as a drive** | look, upload, change, throw away and bring back. Your router can show a repository as a network drive |
| **Branches and merges** | see what changed, line by line, and see what a merge would do before you do it |
| **Issues and boards** | projects, labels, milestones and comments, inside the repository. They travel with it |
| **The same on other Heroes** | each change goes to your other Heroes and to who works with you |
| **A part for others** | WebSync shows only the folders that you choose |

<!-- mdbooklet:image width="100%" align="center" caption="Blood Foundry Repositories overview in Hero Navigator (hnav), showing descriptions, last activity, ownership, access level, and storage usage" -->
![Blood Foundry Repositories overview in Hero Navigator](img/01_repositories.png)

## How it fits together

<!-- mdbooklet:image width="100%" align="center" caption="One server, one file for each repository, and your router for all that comes from elsewhere" -->
![Who uses Foundry, the server, its files, and the way to another Hero](svg/parts.svg)

1. The windows and the command line talk straight to the server, over its socket. Scripts and agents come through your router, `hrouter`, which speaks JSON with them.
2. The server asks the router who is calling, and looks in the repository whether they may.
3. A change is written whole or not at all. It goes in the file of that repository.
4. A file above 64 KiB is cut into blocks. Those are in one store for all repositories, and each block is there once.
5. To bring a repository to another Hero, the server sends messages through the router. What arrives is checked as a whole before it is taken.

More in [Architecture and Performance](04_architecture.md).

## Two Ways to Work with Foundry

Choose the surface that fits your task; both talk to the same live `blood_foundry` service over its binary RPC socket (`rpc_bin.sock`).

| Surface | Binary / Entry | Best for |
|---|---|---|
| **Hero Navigator (`hnav`)** | `hnav --app services/blood_foundry/happs2/foundry` (and `happs2/files`) | Everyday browsing of repositories, files, issues, commits, branches, sharing, WebSync, and fleet storage inside the Navigator shell. With an editor, three-way merge, a drag-and-drop Kanban board, and keyboard shortcuts (`Cmd+K`, `Cmd+S`). |
| **Command Line & RPC (`hfoundry`)** | `hfoundry blood_foundry <cmd>` or `/local/blood_foundry/api/<domain>/rpc` | Fast shell workflows, scripting, service lifecycle (`--start`, `--stop`, `--status`), and programmatic integration via `hero_router`. |

## What makes it different

- **The issues are in the repository.** Who has the code has the issues and the board too, also without internet.
- **No server in the middle.** Each Hero has the whole repository, and any of them can be off.
- **Two people changed the same?** The copies become one again, and each Hero comes to the same result by itself. What cannot be joined stays beside the file, so nothing is lost.
- **Large files need nothing extra.** Versions that are nearly the same share the blocks that did not change.
- **Blood and Rust open each other's files.** Tests let both write and merge the same repository, and compare.

Git does other things better. It packs a long history of small text files much tighter than we do, and nearly every tool knows it. You can use both: see [Sync with Git](02_getting_started.md#step-4-sync-with-git-forge-or-another-hero).

## How far it is

- **It works:** two real Heroes kept a repository the same through their routers, also a file that both had changed.
- **Mostly faster than the Rust one, not always:** 60 commits took 2.9 seconds and not 6.0, but 400 staged writes 1.7 and not 1.1. Measured on 28 December 2026, mean of two rounds, in a repository of 2,000 files. [All numbers](04_architecture.md#benchmarks-beside-rust-hero_foundry).
- **Not there yet:** the file `.hfignore` does nothing, and a call from another Hero can bring at most about 2 MB. [The list](05_cli_and_operations.md#known-differences-vs-rust-hero_foundry) has the rest.
- **Never tried:** inviting a person to a repository, between two people. And the network drive with real files.

## Where to go

| You want to | Read |
|---|---|
| make a repository, and your first issue | [Getting Started](02_getting_started.md) |
| work with files, or open them as a drive | [Files and network drive](03_feature_guides/01_files_and_vfs.md) |
| keep issues and a board | [Issues and boards](03_feature_guides/02_issues_and_boards.md) |
| make a branch, or merge one | [History, branches and merging](03_feature_guides/03_commits_and_branches.md) |
| share with another Hero or a person | [Sync and sharing](03_feature_guides/04_sync_sharing_and_websync.md) |
| know how it is made, and how fast it is | [Architecture and Performance](04_architecture.md) |
| run it, or use it from the command line | [CLI and Service Operations](05_cli_and_operations.md) |
| look up a method | [Schemas](06_oschemas.md) |
