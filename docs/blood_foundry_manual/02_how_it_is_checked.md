# How It Is Checked

| Command | What it does |
|---|---|
| `make check lint` | types, and the linter on our own code |
| `make test` | the library, all in memory |
| `make test-integration` | the Blood server and the Blood client, with the real hero_router |
| `make test-desktop` | the window, used as a person does, on the foundry that runs here |
| `make test-compat` | Blood and Rust on each other's files |
| `make test-compat-big` | the same, and a file of 421 MB and 2000 commits |

**The integration test** starts a server named `test_blood_foundry` with its own data, and removes both afterwards. It calls the methods as a client does, lets 8 writers commit at once, tries what a stranger may do, stops the server, kills it, and looks whether all is still there.

**The window test** opens `blood_foundry_app` in memory, seven times at once, and clicks and types in it: files, conflicts, the trash, branches, merges, history, issues, the board, settings, search, light and dark, a small window, and a foundry that is not there. What the window says is done is then looked up in the service itself. It needs a running service (`make run`) and `blood-ui-mcp` (`make install-mcp` in `blood_lib`). All it makes is called `test_desktop_...`, and is removed at the end.

**The compatibility test** has each library make a repository and change the one of the other. Both then print what they read, and that must be the same to the byte. Each also reads the exported file of the other, and both must join two copies in the same commit. SQLite's own check has to pass too. It needs `hero_foundry` checked out beside this repo. It compares files, not calls: a Rust client that calls this server was not tried.

## Memory and Processor, beside Rust

`make bench` measures this server, and `make bench RUST=<hero_foundry>` the Rust one beside it. Mostly four clients work at once, in a repository of 2000 files. These are the means of two rounds on 28 December 2026, after both were made quicker.

| | Rust memory | Blood memory | Rust processor | Blood processor | Rust time | Blood time |
|---|---|---|---|---|---|---|
| Just started | 22 MB | 12 MB | | | | |
| 60 commits by four at once | 69 MB | 52 MB | 1420 ms | 1010 ms | 2.6 s | 1.7 s |
| 60 commits by one | 70 MB | 63 MB | 3620 ms | 1960 ms | 6.0 s | 2.9 s |
| 400 staged writes | 63 MB | 91 MB | 840 ms | 1335 ms | 1.1 s | 1.7 s |
| 4000 reads of a small file | 64 MB | 92 MB | 705 ms | 1210 ms | 0.50 s | 0.32 s |
| 400 lists of a folder | 84 MB | 96 MB | 4500 ms | 1235 ms | 1.4 s | 0.32 s |
| 200 times the last 50 commits | 263 MB | 98 MB | 85 ms | 90 ms | 0.02 s | 0.03 s |
| 200 differences of a commit | 265 MB | 98 MB | 4005 ms | 1400 ms | 1.4 s | 0.41 s |
| 8 files of 4 MB written | 352 MB | 295 MB | 10090 ms | 9170 ms | 17.3 s | 9.6 s |
| 12 small changes in files of 4 MB | 208 MB | 293 MB | 2515 ms | 5695 ms | 4.3 s | 3.4 s |
| 100 lists with 10 000 files there | 165 MB | 163 MB | 1570 ms | 1010 ms | 0.44 s | 0.27 s |
| 20 commits with 10 000 files there | 190 MB | 200 MB | 4935 ms | 2890 ms | 6.2 s | 3.4 s |
| At rest after all of it | 124 MB | 79 MB | | | | |

Memory is the most that was in use in that step; at rest it is what the program holds for itself.

Both make one commit for each write, also when writes come at the same moment. The Rust server here is the one of commit a23506b7.

## What Keeps It Quick

- **Repositories stay open** between calls, at most 12, and go after 30 seconds without a call (`server/shelf.blood`). What was read of a commit is remembered, as a commit never changes.
- **A commit waits for the disk once.** The log beside the file is folded into it at 32 MB, so pages that change in every commit are not written twice each time.
- **A block of a large file is packed once.** The blocks of the version before, or of the same file elsewhere, are used again after they were read and compared.
- **Free memory goes back** to the system after a second without calls, or every five seconds.
