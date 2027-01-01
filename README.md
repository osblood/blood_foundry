# blood_foundry

Hero Foundry in Blood: a repository with its whole history in one SQLite file (`db.foundry`), a
server that has the contract of the Rust one, and a client for it.

```bash
make run                                # build, install and start it, under hero_proc
hfoundry blood_foundry list      # the repositories it serves
hnav --app services/blood_foundry/happs2/foundry    # the window; happs2/files is Files
make                                    # everything else
```

| Folder | What it is |
|---|---|
| `core/` | the library: all that is done to a repository |
| `server/` | `blood_foundry`, the server. `gen/` is made from `services/hero_foundry/oschemas` |
| `client/` | the typed client, and a small command line |
| `server/` | `hfoundry`: the server and the command line (`--server`, `--start`, `--status`, and the commands for people) |
| `services/blood_foundry/happs2/` | the windows, for Blood Navigator: `foundry` (repositories, branches, issues) and `files` (the same files as folders) |
| `ui/` | `hfoundry_ui`: an older window of its own, with BloodHeroUI. It goes: the happ `foundry` does all of it |
| `services/` | the contracts, copied from `hero_foundry` |
| `integration_tests/` | `server`: only Blood. `compatibility`: Blood and Rust on the same files. `ui`: the windows, on the service that runs |
| `lib/` | the shared libraries rpcbin, command_line and zstd. Not in this repo: `make libs` fills it from `blood_lib` beside it, always the newest of the branch |

The server listens on `~/hero/var/sockets/local/blood_foundry/rpc_bin.sock` and keeps its
repositories in `~/hero/var/blood_foundry`. It speaks binary RPC, and hero_router turns
JSON calls into that. What it does not do yet is in
[the manual](docs/blood_foundry_manual/05_cli_and_operations.md).

`blood_foundry --meta` shows what the program says about itself: its schemas are in it, and
hero_router reads them there. After a change in `services/`: `make gen`.

## The library

The file has the format of `hero_foundry`, so the Rust and the Blood library open each other's.

```blood
let r = foundry.Repo.create("/data/notes/db.foundry", .None)?
defer foundry.Repo.close(move r)
let one = r.change(foundry.Change { author: "ada", message: "first", put: [foundry.File.text("a.md", "hi")] })?
let _ = r.create_branch("draft", one, "ada")?
let _ = r.change(foundry.Change { branch: "draft", author: "ada", message: "more", put: [foundry.File.text("b.md", "yo")] })?
let _ = r.merge(foundry.Merge { from: "draft", author: "ada" })?
let data = r.read(r.tip("")?, "b.md")?
```

Files of more than 64 KiB can go in a store that all repositories of a machine share, where each
block of content is there once:

```blood
r.attach(foundry.Store.open("/data/dedupestor")?)?   // from here on, all of the above does it
```

`change`, `snapshot` and `merge` pack such files with libzstd, which is C. So the program itself has
to provide it: `provide { zstd.Zstd, ... }` in `main`, with `allow_ffi: true` on both dependencies.

| File in `core/` | What it holds |
|---|---|
| `repo` | create, open, close, settings, users |
| `artifact` | content by its hash, `verify`, signatures, `give` and `take` for another copy |
| `commit` | `change` (a branch, by what differs) and `snapshot` (all files told) |
| `tree` | files of a commit: list, folder, find, stat, read |
| `branch` | branches and tags |
| `history` | log, log of one file, what comes before what, common base |
| `changes` | what a commit changed, by file and line |
| `merge` | three-way merge |
| `index` | makes the index tables again from the artifacts |
| `staging` | writes that wait beside the repository, to land in one commit |
| `large` | a repository with a store: `attach`, `free_blocks` |
| `store`, `claims` | the store: its blocks, and who needs them |
| `chunks`, `cipher`, `filecard` | the formats of the store: the cuts, a block, the list of a file |
| `manifest`, `signature`, `delta`, `pack`, `hash`, `stamp`, `names` | the formats |
| `schema`, `db` | the tables, and the few calls on SQLite |

## Rules

- An artifact is never changed. Its name is the SHA3-256 of its content.
- Only `blob` and `delta` hold the truth. The other tables are an index that `rebuild` makes again.
- Each call that writes is one transaction: it lands whole, or nothing of it does.
- The newest commit of a branch is its tip; when times are equal, the larger hash.

- A block goes only when every repository of the store was read and none needs it. In doubt it stays.
- Without a store, a large file shows as `NAME.hfblob`, the list of its blocks.

`lib/zstd` holds libzstd's compressor. Blood's own has no levels, and another level gives other bytes,
so other addresses: Rust and Blood would each keep their own copy of everything.

Not in Blood yet: the HTTP addresses `/api/files` and `/api/repos`, `.hfignore`, and stores with their blocks in HeroDB. The list is in
[the manual](docs/blood_foundry_manual/05_cli_and_operations.md).

## Checks

```bash
make check lint test    # needs nothing that runs
make test-integration   # the Blood server and client, with the real hero_router
make test-happs         # the happs Foundry and Files, in a window without a screen, on the service that runs
make test-compat        # Blood and Rust on each other's files; needs hero_foundry beside this repo
make test-compat-big    # the same, and a file of 421 MB and 2000 commits
```

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 Incubaid NV, Belgium. What comes from others is in [NOTICE](NOTICE).
