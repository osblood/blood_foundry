# CLI and Service Operations

**One binary (`hfoundry`) runs the daemon, manages its `hero_proc` lifecycle, exposes embedded service metadata, and provides direct repository commands from the shell.**

## Service Lifecycle Commands

`hfoundry` follows the standard Blood Hero one-binary interface:

| Command | Purpose |
|---|---|
| `hfoundry --server` | Run the server in the foreground on `~/hero/var/sockets/local/blood_foundry/rpc_bin.sock`. |
| `hfoundry --server NAME FOLDER STORE` | Run an isolated instance under a custom socket name, repository folder, and chunk store folder. |
| `hfoundry --start` / `--stop` / `--restart` | Start, stop, or restart the service under `hero_proc` (or `screen` with `--screen`). |
| `hfoundry --status [--json]` | Report whether the daemon is running (exit `0` = running, `3` = stopped). |
| `hfoundry --health [--json]` | Probe live readiness on `rpc_bin.sock`. |
| `hfoundry --logs [-n 200] [-f]` | Show recent service log lines or follow live output. |
| `hfoundry --list [--json]` | List all running instances of `hfoundry`. |
| `hfoundry --version` / `--info` | Print service version, build commit SHA, and Hero metadata. |
| `hfoundry --meta` | Emit embedded schemas (`oschemas`), `happs2`, and service descriptors as JSON. |
| `hfoundry --register` / `--delete` | Register with or remove from `hero_proc` without touching repository data. |
| `hfoundry ids` | Print every binary RPC method ID alongside its full `hero_foundry` method name. |

## Repository CLI Subcommands

Run single-shot commands against any running Foundry service with `hfoundry <service> <command>`:

| Command | Example | Description |
|---|---|---|
| `list` | `hfoundry blood_foundry list` | List accessible repositories and their on-disk paths |
| `create` | `hfoundry blood_foundry create notes` | Create a new repository |
| `delete` | `hfoundry blood_foundry delete notes` | Delete a repository permanently |
| `ls` | `hfoundry blood_foundry ls notes docs` | List files and folders on `trunk` |
| `cat` | `hfoundry blood_foundry cat notes README.md` | Print UTF-8 file content to stdout |
| `put` | `hfoundry blood_foundry put notes a.md "hi"` | Write text to a file and print the new commit hash |
| `rm` | `hfoundry blood_foundry rm notes a.md` | Delete a file and print the new commit hash |
| `log` | `hfoundry blood_foundry log notes trunk` | Show the last 50 commits on a branch |
| `branch` | `hfoundry blood_foundry branch notes draft` | Create a branch from `trunk` |
| `merge` | `hfoundry blood_foundry merge notes draft` | Merge a branch into `trunk` (fails on conflict) |

## Routing, Embedded Metadata, and JSON-RPC

`blood_foundry` speaks binary RPC only on its Unix socket. `hero_router` discovers the embedded `services/blood_foundry/` metadata directly from the running binary via `--meta` and exposes all HTTP, JSON-RPC, MCP, documentation, and WebDAV surfaces automatically under the canonical node-first route:

| Surface | Canonical `hero_router` path |
|---|---|
| **JSON-RPC per domain** | `/local/blood_foundry/api/<domain>/rpc` (`server`, `repo`, `issues`, `vfs`, `websync`) |
| **Interactive API docs** | `/local/blood_foundry/docs` |
| **AI / MCP tools** | `/local/blood_foundry/mcp` |
| **WebDAV network drive** | Opened via `router.drive_open` -> `local/blood_foundry/<repository>/` |

Example JSON-RPC call over the local `hero_router` Unix socket:

```bash
curl --unix-socket ~/hero/var/sockets/local/hero_router/rpc.sock \
  -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"server_list_repositories","params":{}}' \
  http://localhost/local/blood_foundry/api/server/rpc
```

## On-Disk Layout and Configuration

| Path or variable | Default | Role |
|---|---|---|
| `~/hero/var/blood_foundry/repositories/` | `$PATH_VAR/blood_foundry/repositories` | One subdirectory per repository holding `db.foundry` and optional `db.foundry.policy.json` |
| `~/hero/var/blood_foundry/dedupestor/` | `$PATH_VAR/blood_foundry/dedupestor` | Shared content-addressed chunk store for files > 64 KiB |
| `~/hero/var/sockets/local/blood_foundry/rpc_bin.sock` | `$PATH_SOCKETS/local/<name>/rpc_bin.sock` | Binary RPC socket served to `hero_router`, `hnav`, `hfoundry_ui`, and `hfoundry` |
| `PATH_VAR` | `~/hero/var` | Base directory overriding default data location |
| `FOUNDRY_STAGE_IDLE_MS` | `10000` | Idle window (milliseconds) before pending staged writes auto-commit |

### Building and Regenerating Schemas

`server/gen/` is generated from `services/hero_foundry/oschemas` via `oschema gen` and committed in Git; `server/stamp.blood` and the embedded metadata bundle (`server/gen/carried*`) are generated at build time by `make`:

```bash
make gen          # regenerate server/gen/ after editing services/hero_foundry/oschemas/
make gen-check    # fail if server/gen/ is out of date
make install      # build and install hfoundry and hfoundry_ui into ~/hero/bin
make run          # build, install, and restart blood_foundry under hero_proc
```

Always build through `make` rather than invoking `blood build` directly in a fresh checkout so embedded metadata and build commit stamps stay in sync.

## Known Differences vs. Rust `hero_foundry`

All RPC domains and methods of `hero_foundry` are served. Keep the following operational differences in mind:

| Area | Behavior in `blood_foundry` |
|---|---|
| **No direct HTTP endpoints** | Legacy `/api/files` and `/api/repos` HTTP routes are not served; files transfer via `vfs` (WebDAV), `repo_commit_upload`, WebSync, peer sync, or `repo_import`. |
| **Remote RPC payload limit (~2 MB)** | Direct `repo_write_file` calls from another Hero handle files up to ~1.5 MB; use `vfs`, `repo_commit_upload`, WebSync, or `repo_import` for larger files. |
| **Chunk store backend** | Large-file blocks always live on disk in `dedupestor/` (HeroDB block storage is not implemented). |
| **`.hfignore`** | Staged files matching `.hfignore` are currently committed rather than skipped. |
| **WebSync topic & regex engine** | Listens on `foundry.websync.<fingerprint>` (reachable from Rust via `--topic`); rejects PCRE lookaround and backreference patterns. |
| **Sync round buffering** | Incoming sync rounds buffer in memory until verified and committed as one transaction (Rust buffers to a temp file). |
| **Cross-service sharing & groups** | Sharing targets another Hero's `blood_foundry`; group checks (`local:GROUP`, `HERO:CIRCLE`) cache for 60 seconds and deny access when the directory service is unreachable. |
| **`repo_get_health` & OTOML reconcile** | `repo_get_health` reports no queued writes; concurrent `.otoml` edits keep both copies (`NAME.conflict-HASH.EXT`) instead of field-by-field merge. |
