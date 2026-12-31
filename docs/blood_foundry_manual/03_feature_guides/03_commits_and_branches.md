# History, Branches, Tags, and Merging

**Every change in Blood Foundry creates an immutable, content-addressed commit with line-by-line diffs, branch isolation, named tags, and safe dry-run merge previews.**

## Inspecting Commit History and Diffs

Open the **Commits** tab of any repository to walk its history newest-first on any branch. Use the search box to filter commits by message, author, or commit hash, or copy any full commit ID with one click.

<!-- mdbooklet:image width="100%" align="center" caption="Commits view in Hero Navigator (hnav), listing branch history with author attribution, timestamps, search filter, and one-click commit hash copy" -->
![Commits view listing branch history and hashes](../img/05_commits.png)

Selecting a commit opens its full diff view:

- **Unified or Split diff layout** showing added, removed, modified, and renamed files with language-aware formatting.
- **Forge sync provenance:** When a commit was imported from Forgejo via `hero_forge_foundry_syncer`, Foundry detects `Forge-Commit`, `Forge-Author`, and `Forge-Date` trailers and displays the original Forge author and commit ID cleanly alongside the Foundry hash.
- **No-op commit suppression:** Writing identical content produces no empty commit — the server returns `no-changes` instead of cluttering history.

## Branches, Tags, and Three-Way Merging

Use **Branches and tags** to isolate work-in-progress changes, mark releases, and merge branches safely.

<!-- mdbooklet:image width="100%" align="center" caption="Branches and tags view in Hero Navigator (hnav), showing active branches, release tags, and the safe Preview-before-Merge workflow" -->
![Branches, tags, and merge panel in Hero Navigator](../img/06_branches.png)

### Managing Branches and Tags

- **Default branch:** Every new repository starts on `trunk` (configurable in **Settings**). The tip of a branch is always its newest commit; when two commits share an exact timestamp, the lexicographically larger SHA3-256 hash wins deterministically.
- **Creating a branch:** Click **New branch**, pick a source branch, and start committing without disturbing `trunk`.
- **Creating a tag:** Click **New tag** to pin a human-readable milestone (such as `v0.1.0` or `v0.2.0`) to a branch tip or specific commit hash.

### Safe Preview-Before-Merge Workflow

Foundry's three-way merge finds the common ancestor between the source and target branches and compares both sides before writing anything:

1. Select the **From (source)** and **Into (target)** branches.
2. Choose how to handle a file edited on both sides:

| Conflict policy | Behavior when both branches changed the same file |
|---|---|
| **Stop the merge (`fail`)** | Aborts without writing if any conflicting file is found (default). |
| **Keep target (`ours`)** | Keeps the target branch's version for conflicting files. |
| **Take source (`theirs`)** | Takes the incoming source branch's version for conflicting files. |
| **Conflict markers (`markers`)** | Writes standard inline conflict markers into text files so you can resolve them by hand. |

3. Click **Preview** to run a dry-run (`dry_run=true`) listing every added, changed, deleted, and conflicting file without touching the repository.
4. Click **Merge** and confirm to record the merge commit.

### Automatic Divergent-Head Reconciliation

When two synced Heroes commit independently to the same branch while offline, Blood Foundry joins the two heads into a single deterministic merge commit — identical to Rust `hero_foundry`. If the same file diverged incompatibly, neither version is lost: the competing copy is preserved beside the original as `NAME.conflict-HASH.EXT`.
