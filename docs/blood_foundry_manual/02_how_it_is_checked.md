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

`make bench` measures this server, and `make bench RUST=<hero_foundry>` the Rust one beside it. Mostly four clients work at once, in a repository of 2000 files. These are the means of two rounds on 28 December 2026, after both were made quicker.

| | Rust memory | Blood memory | Rust processor | Blood processor | Rust time | Blood time |
|---|---|---|---|---|---|---|
| Just started | 23 MB | 11 MB | | | | |
| 60 commits by four at once | 68 MB | 51 MB | 1365 ms | 985 ms | 2.7 s | 1.8 s |
| 60 commits by one | 69 MB | 62 MB | 2290 ms | 1585 ms | 3.7 s | 2.6 s |
| 400 staged writes | 62 MB | 92 MB | 685 ms | 1345 ms | 0.8 s | 1.7 s |
| 4000 reads of a small file | 62 MB | 92 MB | 575 ms | 1150 ms | 0.16 s | 0.30 s |
| 400 lists of a folder | 71 MB | 97 MB | 4040 ms | 2180 ms | 1.1 s | 0.6 s |
| 200 times the last 50 commits | 75 MB | 97 MB | 400 ms | 325 ms | 0.11 s | 0.08 s |
| 8 files of 4 MB written | 237 MB | 290 MB | 7140 ms | 7065 ms | 14.7 s | 8.4 s |
| 12 small changes in files of 4 MB | 198 MB | 284 MB | 1895 ms | 4215 ms | 4.2 s | 2.8 s |
| 20 commits with 10 000 files there | 217 MB | 199 MB | 910 ms | 2785 ms | 1.1 s | 3.6 s |
| At rest after all of it | 77 MB | 84 MB | | | | |

Memory is the most that was in use in that step; at rest it is what the program holds for itself.

**The last commits cost Blood three times the processor time of Rust**, and it is not known yet why. Both make one commit for each write, also when writes come at the same moment (counted: 60 writes by four clients are 60 commits in each), and both add a row to the index for each of the 10 000 files.

## What Keeps It Quick

- **Repositories stay open** between calls, at most 12, and go after 30 seconds without a call (`server/shelf.blood`). What was read of a commit is remembered, as a commit never changes.
- **A commit waits for the disk once.** The log beside the file is folded into it at 32 MB, so pages that change in every commit are not written twice each time.
- **A block of a large file is packed once.** The blocks of the version before, or of the same file elsewhere, are used again after they were read and compared.
- **Free memory goes back** to the system after a second without calls, or every five seconds.
