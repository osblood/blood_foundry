# Architecture and Performance

**Blood Foundry separates pure repository mechanics (`core/`), the binary RPC server (`server/`), and native UIs (`ui/` and `happs2/`), delivering lower resting memory and faster bulk operations than the Rust implementation while staying byte-for-byte compatible on disk.**

## System Map

```mindmap
# Blood Foundry
- Storage Core (core/)
  - Single SQLite File (db.foundry)
  - SHA3-256 Blobs & Deltas
  - Shared Chunk Store (dedupestor)
  - Staging & Three-Way Merge
- RPC Server (hfoundry)
  - Binary Socket (rpc_bin.sock)
  - server & repo Domains
  - issues & websync Domains
  - vfs Network Drive Domain
- User Interfaces
  - Hero Navigator (Foundry & Files)
  - Desktop Window (hfoundry_ui)
  - Terminal CLI (hfoundry)
- Sync & Trust
  - Peer Sync (foundry.sync.*)
  - WebSync (foundry.websync.*)
  - Commit Signing & Access Control
```

## Storage Engine (`core/`)

Every repository is a single SQLite file (`db.foundry`) that both Blood Foundry and Rust `hero_foundry` can open, mutate, verify, export, and merge interchangeably.

| Module in `core/` | Responsibility |
|---|---|
| `repo` | Create, open, close, settings, and user access lists |
| `artifact` | SHA3-256 content addressing, `verify`, signatures, and peer `give`/`take` |
| `commit` | Incremental `change` and full-tree `snapshot` commits |
| `tree` | Commit tree traversal: `list`, folder lookup, `find`, `stat`, and `read` |
| `branch` | Branch and tag creation, deletion, and tip resolution |
| `history` | Commit logs, per-file history, ancestry checks, and common merge base |
| `changes` | File-level and line-level commit diff computation |
| `merge` | Three-way merge and multi-head branch reconciliation |
| `index` | Rebuilds SQLite index tables from ground-truth `blob` and `delta` rows |
| `staging` | Pending writes stored beside `db.foundry` before batch commit |
| `large`, `store`, `claims` | Shared deduplicated block store (`dedupestor`) and reachability-based garbage collection |
| `chunks`, `cipher`, `filecard` | Content-defined chunking, encryption framing, and `.hfblob` block manifests |
| `manifest`, `signature`, `delta`, `pack`, `hash`, `stamp`, `names` | Wire and on-disk serialization formats |
| `schema`, `db` | SQLite table definitions and transactional storage calls |

### Core Storage Guarantees

Four things hold across every write, merge, and replication round:

- **Immutable content addressing:** Every stored artifact is named by the SHA3-256 hash of its content and never mutated in place.
- **Rebuildable indexes:** Only the `blob` and `delta` tables hold ground truth; every other table is an index that `rebuild` can regenerate cleanly.
- **Atomic transactions:** Every write lands as a complete SQLite transaction or rolls back cleanly, so a crash never leaves a half-written commit.
- **Deduplicated large files:** Each unique block is stored once across all repositories on the machine, as described next.

### Large-File Deduplication (`dedupestor`)

Files larger than **64 KiB** are chunked, compressed with `libzstd` (using the exact compression level of Rust `hero_foundry` so identical chunks produce identical hashes across both implementations), and stored once in the machine-wide `dedupestor` directory. Without an attached chunk store, a large file appears safely as a `NAME.hfblob` manifest listing its block hashes. Blocks are freed only after every repository referencing the store is inspected and none holds a claim.

### Embedding the Library in Blood

Blood apps can manipulate `db.foundry` repositories directly without running the server:

```blood
let r = foundry.Repo.create("/data/notes/db.foundry", .None)?
defer foundry.Repo.close(move r)
r.attach(foundry.Store.open("/data/dedupestor")?)?
let one = r.change(foundry.Change {
    author: "ada",
    message: "first",
    put: [foundry.File.text("a.md", "hi")],
})?
let _ = r.create_branch("draft", one, "ada")?
let _ = r.change(foundry.Change {
    branch: "draft",
    author: "ada",
    message: "more",
    put: [foundry.File.text("b.md", "yo")],
})?
let _ = r.merge(foundry.Merge { from: "draft", author: "ada" })?
let data = r.read(r.tip("")?, "b.md")?
```

## Runtime Efficiency

Four server design choices keep latency and memory low under concurrent workloads:

- **Repository shelf cache (`server/shelf.blood`):** Up to 12 recently used repositories stay open in memory and close automatically after 30 seconds of idle time; parsed commit trees are cached because commits are immutable.
- **Single-fsync commits with WAL folding:** Each commit waits for disk once; the write-ahead log folds back into `db.foundry` at 32 MB so hot pages are not rewritten twice per commit.
- **Single-pass chunk packing:** Existing blocks from prior versions or sibling files are verified and reused instead of re-compressed.
- **Proactive memory return:** Unused allocator pages return to the operating system after one second of idle time or every five seconds during sustained activity.

## Benchmarks Beside Rust `hero_foundry`

Measured with `make bench` and `make bench RUST=<hero_foundry>` (Rust commit `a23506b7`, mean of two rounds on 28 December 2026) using four concurrent clients against a 2,000-file repository.

```chart
type  = "bar"
title = "Workload Duration: Blood vs Rust (seconds, lower is faster)"
x     = ["60 commits (4x)", "60 commits (1x)", "400 dir lists", "200 diffs", "8x 4MB writes", "20 commits (10k)"]

[[series]]
name = "Rust hero_foundry"
data = [2.6, 6.0, 1.4, 1.4, 17.3, 6.2]

[[series]]
name = "Blood blood_foundry"
data = [1.7, 2.9, 0.32, 0.41, 9.6, 3.4]
```

```chart
type  = "bar"
title = "Memory Footprint: Blood vs Rust (MB, lower is better)"
x     = ["Startup", "60 commits (4x)", "200 logs", "200 diffs", "8x 4MB writes", "At rest"]

[[series]]
name = "Rust hero_foundry"
data = [22, 69, 263, 265, 352, 124]

[[series]]
name = "Blood blood_foundry"
data = [12, 52, 98, 98, 295, 79]
```

<!-- mdbooklet:avoid-break-start -->

| Workload | Rust mem | Blood mem | Rust CPU | Blood CPU | Rust time | Blood time |
|---|---:|---:|---:|---:|---:|---:|
| Just started | 22 MB | 12 MB | — | — | — | — |
| 60 commits by four clients at once | 69 MB | 52 MB | 1420 ms | 1010 ms | 2.6 s | 1.7 s |
| 60 commits by one client | 70 MB | 63 MB | 3620 ms | 1960 ms | 6.0 s | 2.9 s |
| 400 staged writes | 63 MB | 91 MB | 840 ms | 1335 ms | 1.1 s | 1.7 s |
| 4000 reads of a small file | 64 MB | 92 MB | 705 ms | 1210 ms | 0.50 s | 0.32 s |
| 400 folder listings | 84 MB | 96 MB | 4500 ms | 1235 ms | 1.4 s | 0.32 s |
| 200 queries of last 50 commits | 263 MB | 98 MB | 85 ms | 90 ms | 0.02 s | 0.03 s |
| 200 commit diffs | 265 MB | 98 MB | 4005 ms | 1400 ms | 1.4 s | 0.41 s |
| 8 writes of 4 MB files | 352 MB | 295 MB | 10090 ms | 9170 ms | 17.3 s | 9.6 s |
| 12 small edits in 4 MB files | 208 MB | 293 MB | 2515 ms | 5695 ms | 4.3 s | 3.4 s |
| 100 listings in 10,000-file repo | 165 MB | 163 MB | 1570 ms | 1010 ms | 0.44 s | 0.27 s |
| 20 commits in 10,000-file repo | 190 MB | 200 MB | 4935 ms | 2890 ms | 6.2 s | 3.4 s |
| At rest after full suite | 124 MB | 79 MB | — | — | — | — |

<!-- mdbooklet:avoid-break-end -->

## Quality and Compatibility Verification

Blood Foundry is checked across six automated verification layers:

| Command | Scope |
|---|---|
| `make check lint` | Type-checks all packages, validates `lib/` lock against `blood_lib`, checks generated schemas (`gen-check`), and runs `blood lint`. |
| `make test` | Runs all in-memory unit tests for `core/` and `server/`. |
| `make test-integration` | Boots an isolated `test_blood_foundry` server behind real `hero_router`, runs 8 concurrent writers, access-control checks, and crash-recovery checks. |
| `make test-ui` | Launches `hfoundry_ui` in seven parallel headless windows via `blood-ui-mcp` and verifies files, conflicts, Trash, branches, merges, history, issues, Kanban board, settings, and search against the live server. |
| `make test-compat` | Cross-tests Blood and Rust engines on each other's `db.foundry` files, exports, merges, and SQLite integrity checks. |
| `make test-compat-big` | Extends cross-engine compatibility to a 421 MB file and 2,000 commits. |
