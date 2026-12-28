# How It Is Checked

| Command | What it does |
|---|---|
| `make check lint` | types, and the linter on our own code |
| `make test` | the library, all in memory |
| `make test-integration` | the Blood server and the Blood client, with the real hero_router |
| `make test-compat` | Blood and Rust on each other's files |
| `make test-compat-big` | the same, and a file of 421 MB and 2000 commits |

**The integration test** starts a server named `test_blood_foundry` with its own data, and removes both afterwards. It calls the methods as a client does, lets 8 writers commit at once, tries what a stranger may do, stops the server, kills it, and looks whether all is still there.

**The compatibility test** has each library make a repository and change the one of the other. Both then print what they read, and that must be the same to the byte. SQLite's own check has to pass too. It needs `hero_foundry` checked out beside this repo. It compares files, not calls: a Rust client that calls this server was not tried.
