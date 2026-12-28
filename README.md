# blood_foundry

The backend of Hero Foundry in Blood: a repository with its whole history in one SQLite file
(`db.foundry`). It is a library. There is no server, no RPC and no UI here.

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
| `manifest`, `signature`, `delta`, `pack`, `hash`, `stamp`, `names` | the formats |
| `schema`, `db` | the tables, and the few calls on SQLite |

## Rules

- An artifact is never changed. Its name is the SHA3-256 of its content.
- Only `blob` and `delta` hold the truth. The other tables are an index that `rebuild` makes again.
- Each call that writes is one transaction: it lands whole, or nothing of it does.
- The newest commit of a branch is its tip; when times are equal, the larger hash.

## Checks

```
blood test             # all in memory
blood check && blood lint
interop/run.sh         # Blood and Rust on each other's files; needs hero_foundry beside this repo
```

## Contracts

`services/` is a copy of the one in `hero_foundry`: its oschemas and screens. This library does not serve them yet.
The manual is in [docs/blood_foundry_manual](docs/blood_foundry_manual/01_overview.md).
