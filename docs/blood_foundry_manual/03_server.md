# The Server

**`blood_foundry` serves the repositories of a folder, with the methods of the Rust `hero_foundry`, and each of them as a file system for the network drive of hero_router.**

```bash
make run      # build, install, start under hero_proc
make status
make logs
```

`hfoundry --server` runs it here, as `blood_foundry` with its data in `~/hero/var/blood_foundry`. `hfoundry --server NAME ROOT STORE` runs another one by hand: its socket name, the folder of its repositories, and that of its store for large files. A command or option it does not know is an error, and starts nothing. `hfoundry --help` has them all: `--start`, `--stop`, `--status`, `--list`, `--logs` and the others of every Blood service.

## What the program says about itself

The program carries `services/blood_foundry/`: who it is, and the schemas of all methods, in the form of a Rust service. `hfoundry --meta` lists the files. hero_router reads them from the running service, so it can call it after a restart, without this repo. It makes the documentation (`/local/blood_foundry/docs`), the tools for AI (`/local/blood_foundry/mcp`) and its catalog from them.

- The schemas are those of `services/hero_foundry`, by a link. `make gen` packs a copy, under the name of this service.
- The screens (happs) of `hero_foundry` are not in it: they call that service, not this one.
- After a change in `services/`: `make gen`, and commit `server/gen` too. `make gen-check` says when it is old.
- What is packed (`server/gen/carried*`) and the commit (`server/stamp.blood`) are made at each build, and are not in Git. So build with `make`: `blood` alone does not work in a new checkout. `hfoundry --version` shows the commit; it is empty when something was not committed.

## What works

| Part | |
|---|---|
| Repositories | list, create, delete, register one that lies elsewhere, put away, find again, rename to set aside, statistics |
| Files | read, write, delete, move, copy, find, folders, large files, writes that check what was there |
| History | commits, differences, files of an older commit, tags, branches, merge |
| Staging | `repo_stage` answers at once and shows in the files; it is committed after 10 seconds without another |
| Network drive | each repository is a file system, over the shared interface `vfs`: see below |
| Moving | `repo_export` gives a whole repository as one file, `repo_import` makes one of it or adds it to a copy |
| Trash | trash, restore, list, empty |
| Access | users, admins and `public_read`, asked for on each method |
| Other Heroes | who may sync a repository, where it goes, the foundries that are known by name |
| Sync | with foundries on other Heroes, through hero_router: at once after a change, and once a minute |
| Web sync | give and take files of a repository, for a computer without a copy of it: list, browse, pull, push, both ways |
| Sharing | share a repository with a person, let their Heroes join, give edit rights, end it |
| Signing | hero_router signs each commit when the policy of the repository asks for it, and checks signatures |
| Projects | projects, issues, comments, milestones, boards, labels |

## What does not work yet

All methods of hero_foundry answer. One of them has nothing to tell here: `repo_get_health`, because no writes wait in a row.

| Missing | What it means |
|---|---|
| `/api/files`, `/api/repos`, `/api/commit` | programs that use these HTTP addresses of hero_foundry do not work. In place of `/api/commit` there is `repo_commit_upload`: files of any size, uploaded in pieces over `vfs`, in one commit. WebDAV is not on this list: hero_router makes it out of `vfs` |
| Calls over 2 MB from another Hero | a file of up to about 1.5 MB can be written with `repo_write_file`. Larger ones come in over `vfs`, with `repo_commit_upload`, web sync, sync or `repo_import` |
| `.hfignore` | a staged file that it names is committed all the same |
| Blocks of large files in HeroDB | they are always in files |
| A notice to the owner when a Hero joins | the list of the share does show it |
| `resolve_reconcile_copies` of the library | two versions of an `.otoml` record are not merged field by field; both are kept |

**Groups are asked for.** `local:GROUP` is a group of contacts in hero_communicator, `HERO:CIRCLE` a circle in hero_aggregator on that Hero. An answer holds for a minute. A group that cannot be asked about lets nobody in. This was tested with made-up answers only: neither service runs on this Hero.

**A share is with a person, not with a Hero.** Each Hero that hero_router knows as theirs may join, to read. Edit rights are in `.foundry/users.toml`, as for anyone else. To share, `blood_foundry` adds a rule at hero_router for the invited Hero: it may call `repo_share_join` here, and send to the message topic of this foundry alone, `foundry.sync.` and the start of its fingerprint. That rule stays when the share ends, but opens nothing then.

| Not tried yet | Why |
|---|---|
| A real join | hero_router knows no person for either Hero on this machine |
| Edit rights of a share | the same: it is refused |

**Web sync has its own topic**, `foundry.websync.` and the start of the fingerprint, because `foundry.websync` is heard by the `hero_foundry` of the same Hero. The client of Rust reaches it with `hero_foundry websync … --topic NAME`. hero_router must let the other Hero send to that topic, and must let the answers in there, on `navigator.websync.*`. Sharing a repository opens the first of the two.

Other than in Rust, in web sync:

- A push that changes nothing says that nothing was committed.
- A push without a commit is staged on trunk only; on another branch it always makes one.
- `.hfblob`, `.incoming` and the notes of the trash cannot be pushed.
- A pull gives all files as they were at one commit.

**A sync goes through hero_router, as messages.** Each foundry hears only its own topic, `foundry.sync.` and the start of its fingerprint. Messages that are lost, come twice or come in another order are put right. What comes is checked as a whole, and taken whole or not at all. A round that fails changes nothing.

| How it was tested | With what |
|---|---|
| The round itself | Blood and Rust with each other, both ways, in 9 situations: the same results |
| Lost, repeated and mixed messages | two foundries in one program, over a made-up bus |
| Two real Heroes, over hero_router | both ways, 1.4 MB, a file that both changed at once, and one that is not let in |
| Web sync | the client of Rust: over a bus that loses, repeats and mixes messages, cut off and gone on with, and between two real Heroes |

A Hero that does not answer is left alone for 1, 5, 15 and then 60 minutes. A change here is still told to it once in between.

Other than in Rust:

- **Patterns of web sync** cannot look ahead or back (`(?!…)`, `(?<=…)`), nor refer to what matched before (`\1`). Such a pattern is refused when it is set.
- **Sync needs to know the foundry of the other Hero.** Rust can also call one by its router key alone, on a topic that all foundries there hear. Here `peer_fingerprint` is given, or it is among the sync peers.
- **What comes in a round is kept in memory** until it is taken. Rust writes it to a file.

- **A share is for the `blood_foundry` of the other Hero.** A Rust foundry asks `hero_foundry` to let it in, and does not find this one.
- **No notice** is given to the owner when a Hero joins.

- **Files over 64 KiB that `repo_stage` gets** are committed at once. Those of the network drive are staged.

**A staged write does not wait for the disk**, here and in Rust. It is still there after a crash of the program, but the last ones can be lost when the power fails. A commit is on the disk when it is answered.

**A write that changes nothing makes no commit**, here and in Rust: the answer has `no-changes` as its commit.

**Two copies that both went on become one again.** A branch with more than one end is joined in one commit, the same one in Blood and Rust. What cannot be merged stays beside the file, as `NAME.conflict-HASH.EXT`.

**The signing policy stays on this Hero**, in `db.foundry.policy.json` beside the repository. With `advisory` a commit that cannot be signed lands and is counted; with `required` it is refused.

## As a network drive

**A repository is a file system for hero_router, and hero_router shows it as WebDAV.** They speak the domain `vfs`: 20 methods in binary, the same in every service. Its schemas are from `hero_lib_osis`. There is no HTTP and no WebDAV in this program.

```
Finder, Explorer, …  --WebDAV-->  hero_router  --vfs, binary-->  blood_foundry
```

An admin opens the drive with `router.drive_open`; the answer has the address. It shows `local/blood_foundry/<repository>/`.

| What a program does | What happens here |
|---|---|
| Saves a file | it is staged, and on the disk before the answer. Ten saves are one commit |
| Saves a large file | it comes in parts of at most 1 MB. Nobody sees it before it is whole. Its content goes to the store, and its list is staged |
| Reads a part | only the blocks that it lies in are read |
| Moves or copies, also a folder | no content is read or sent |
| Deletes | it is gone from the drive, and stays in the history. It does not go to the trash, as with the WebDAV of hero_foundry |
| Locks a file | `repo_list_write_locks` shows it, and the other methods do not write on trunk there for anyone else |
| Saves on an old version | it is refused, and nothing is written over |

- **Who sees what** is as for the other methods. Who may only read gets a drive that cannot be changed.
- **`.foundry` can be read, not changed**, and links can not be written.
- **A folder stays when its last file goes.** A `.gitkeep` keeps it, which the drive does not show.
- **An upload ends** an hour after the last part, and when this program stops.
- **Not offered:** the features `blocks` and `changes` of the interface. hero_router does not use them yet.

## Called as JSON

The server speaks binary RPC. hero_router turns JSON calls into it, at `/local/blood_foundry/api/<domain>/rpc`, for this Hero:

```bash
curl --unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"server_list_repositories","params":{}}' \
  http://localhost/local/blood_foundry/api/server/rpc
```

From another Hero this was not tried.

## Who may do what

This Hero itself and its admins may do all. Someone else needs to be in `.foundry/users.toml` of the repository. A repository that you may not see does not show in the list, and answers as if it were not there. Who creates one becomes its admin.

## Making it from the oschema

`server/gen/` is made by `oschema gen` from `services/hero_foundry/oschemas`, and never changed by hand. Each domain has a `*_live.blood`: one line for each method, which asks `allow(...)` first and then calls the function that does it.
