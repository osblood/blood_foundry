# The Server

**`blood_foundry` serves the repositories of a folder, with the methods of the Rust `hero_foundry`. 89 of the 121 methods work. The others answer that they are not written yet.**

```bash
make run      # build, install, start under hero_proc
make status
make logs
```

`blood_foundry NAME ROOT STORE` runs one by hand: its socket name, the folder of its repositories, and that of its store for large files. Without these it is `blood_foundry` with its data in `~/hero/var/blood_foundry`.

## What works

| Part | |
|---|---|
| Repositories | list, create, delete, register one that lies elsewhere, put away, find again, rename to set aside, statistics |
| Files | read, write, delete, move, copy, find, folders, large files, writes that check what was there |
| History | commits, differences, files of an older commit, tags, branches, merge |
| Staging | `repo_stage` answers at once and shows in the files; it is committed after 10 seconds without another |
| Trash | trash, restore, list, empty |
| Access | users, admins and `public_read`, asked for on each method |
| Signing | hero_router signs each commit when the policy of the repository asks for it, and checks signatures |
| Projects | projects, issues, comments, milestones, boards, labels |

## What does not work yet

| Part | Methods |
|---|---|
| Sync with another Hero, sharing, remotes | 21 |
| Web sync | 9 |
| Export and import | 2 |

Also other than in Rust:

- **Groups.** `write_groups` and `admin_groups` are kept in the file and give no right. Rust asks other services who is in a group.
- **Staged files over 64 KiB** are committed at once.

**A staged write does not wait for the disk**, here and in Rust. It is still there after a crash of the program, but the last ones can be lost when the power fails. A commit is on the disk when it is answered.

**A write that changes nothing makes no commit**, here and in Rust: the answer has `no-changes` as its commit.

**The signing policy stays on this Hero**, in `db.foundry.policy.json` beside the repository. With `advisory` a commit that cannot be signed lands and is counted; with `required` it is refused.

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
