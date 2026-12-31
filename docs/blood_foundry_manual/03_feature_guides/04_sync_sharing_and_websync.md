# Sync, Sharing, WebSync, and Mirrors

**Blood Foundry keeps repositories synchronized across your own Heroes, shares them with collaborators by person identity, and publishes filtered file trees over WebSync — all over `hero_router` without exposing an HTTP port.**

## Peer-to-Peer Hero Sync

Each Foundry server has a unique cryptographic sync fingerprint and listens on its own `hero_router` message topic (`foundry.sync.<fingerprint>`). When a repository has sync peers (your other Heroes, collaborators, or `.foundry/replication.toml` targets):

- **Automatic triggers:** A sync round starts immediately after a local change and runs periodically every minute.
- **Resilient transport:** Lost, duplicated, or out-of-order messages are detected and repaired automatically.
- **All-or-nothing application:** Incoming artifacts are verified as a whole before being committed; a failed round leaves the local repository untouched.
- **Smart backoff:** Unreachable peers back off cleanly at 1, 5, 15, and 60 minutes, while still receiving an immediate nudge if a new local change lands.

## Person-Based Sharing and Access Control

Access is enforced on every RPC method and VFS call:

- **Admins and owners:** The local Hero and its admins have full access; whoever creates a repository becomes its admin.
- **Repository access file:** Collaborators and read/write permissions live in `.foundry/users.toml` (supporting individual keys, `public_read`, local contact groups `local:GROUP`, and remote circles `HERO:CIRCLE`).
- **Invisible when unauthorized:** Callers without read permission never see a repository in listings and receive `NotFound` if they query it by name.
- **Sharing with a person:** Sharing targets a person rather than a single machine so each of their Heroes can join via `repo_share_join` once invited.
- **Commit signing policy:** Stored node-locally in `db.foundry.policy.json` beside the repository. Under `advisory`, unsigned commits are accepted and counted; under `required`, commits that `hero_router` cannot sign or verify are rejected.

## Selective Publishing with WebSync

WebSync lets another computer or Hero browse, pull, or push a filtered subset of a repository without maintaining a full local `db.foundry` replica. Each Blood Foundry server serves WebSync on its dedicated topic (`foundry.websync.<fingerprint>`).

<!-- mdbooklet:image width="100%" align="center" caption="Web sync configuration dialog in Hero Navigator (hnav), defining public read access, allowed branches, PCRE include patterns, and exclude rules" -->
![Web sync configuration dialog with branch and PCRE path filters](../img/07_sync_websync.png)

Configure WebSync per repository under **Sync and sharing → Web sync**:

| Setting | What it controls |
|---|---|
| **Anyone who knows this Hero may read it** | Enables `public_read` so any reachable Hero can list and pull matching files without explicit key allowlisting. |
| **Heroes that may read / change** | Explicit 64-character Mycelium network keys granted read-only or read-write access. |
| **Branches** | Restricts WebSync to specific branches (e.g. `trunk`); leave empty for the default branch or `*` for all. |
| **Only these files (includes)** | Regular expressions (one per line) selecting which paths are exposed, such as `^docs/` and `^README\.md$`. |
| **Never these files (excludes)** | Patterns that always win over includes, such as `^\.foundry/`. |

Note that Blood Foundry validates WebSync regular expressions on save and rejects lookaround assertions (`(?!…)`, `(?<=…)`) and backreferences (`\1`). Pulls always serve a consistent snapshot from a single commit, and pushes cannot overwrite `.hfblob`, `.incoming`, or Trash metadata.

To fetch files published by a remote Hero into a local folder on your computer, open **From another Foundry** in the sidebar, pick a saved remote or enter its 64-character network key, inspect the offered repositories, and start a background fetch job.

## Fleet, Storage, and Remote Mirrors

Open **Fleet and storage** from the left sidebar to inspect the health and identity of your entire Blood Foundry instance at a glance.

<!-- mdbooklet:image width="100%" align="center" caption="Fleet and storage view in Hero Navigator (hnav), displaying repository counts, disk usage, Foundry version, sync identity, network key, and registered remotes" -->
![Fleet and storage dashboard showing storage stats and sync identity](../img/08_fleet_storage.png)

From this screen administrators can:

- **Monitor capacity:** View total repositories, owned vs. shared counts, storage bytes used, and the on-disk repository directory (`~/hero/var/blood_foundry/repositories`).
- **Share node identity:** Copy the Foundry **Sync identity** fingerprint or **Network key** to configure another Hero.
- **Manage named remotes:** Add, probe (`server_probe_remote`), and remove remote Foundries so team members can pick mirrors by name rather than pasting 64-character keys.
