# How It Is Checked

```bash
blood check && blood lint
blood test         # all in memory
interop/run.sh     # Blood and Rust on each other's files
```

`interop/run.sh` has each library make a repository and change the one of the other. Both then print what they read, and that must be the same to the byte. SQLite's own check has to pass too. It needs `hero_foundry` checked out beside this repo.
