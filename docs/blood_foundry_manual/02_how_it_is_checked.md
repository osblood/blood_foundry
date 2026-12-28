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

## Memory and Processor, beside Rust

`make bench` measures this server, and `make bench RUST=<hero_foundry>` the Rust one beside it. Four clients work at once in a repository of 2000 files. These are the means of two rounds on 28 December 2026, both servers as they are released.

| | Rust memory | Blood memory | Rust processor | Blood processor |
|---|---|---|---|---|
| Just started | 20 MB | 11 MB | | |
| 2000 files in 4 commits | 55 MB | 37 MB | 480 ms | 245 ms |
| 60 commits of one file | 75 MB | 49 MB | 1600 ms | 1890 ms |
| 1000 reads of a small file | 75 MB | 50 MB | 150 ms | 3105 ms |
| 200 lists of a folder | 75 MB | 50 MB | 865 ms | 2455 ms |
| 200 times the last 50 commits | 75 MB | 57 MB | 10890 ms | 6715 ms |
| 8 files of 4 MB written | 267 MB | 481 MB | 12930 ms | 33785 ms |
| 20 files of 4 MB read | 193 MB | 159 MB | 375 ms | 360 ms |

Memory is the most that was in use in that step. The most optimised builds (`--opt 3 --lto full` for Blood, `opt-level = 3` for `x86-64-v3` for Rust) differ little from these: Rust takes up to 40% less processor time in some steps and some more memory, Blood stays the same.

**Small reads are slow in Blood**, because each call opens the repository and reads the list of all files of the commit again. Rust keeps both. **Large files cost Blood more** processor time and memory to write.
