#!/usr/bin/env bash
# Has the Blood and the Rust library make a repository each, change each other's, and read both.
# What they print must be the same to the byte. Needs hero_foundry checked out beside this repo.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dir=$HOME/hero/var/test_foundry_interop
export CARGO_TARGET_DIR=$(lab builder target-dir)
rust=$CARGO_TARGET_DIR/debug/foundry_interop
blood=$here/../target/interop
# Cargo waits for every other build on this box, so it only runs when the Rust side changed.
if [ ! "$rust" -nt "$here/rust/src/main.rs" ]; then (cd "$here/rust" && cargo build --quiet) & fi
(cd "$here/.." && blood build foundry_interop.main -o target/interop)
wait

rm -rf "$dir"; mkdir -p "$dir"
trap 'rm -rf "$dir"' EXIT

same() { diff <("$rust" show "$1") <("$blood" show "$1") && echo "same: $2 ($("$blood" show "$1" | wc -l) lines)"; }
sqlite_ok() { python3 -I -c 'import sqlite3,sys; r=sqlite3.connect(sys.argv[1]).execute("PRAGMA integrity_check").fetchone()[0]; print("sqlite:",r); sys.exit(r!="ok")' "$1"; }

for maker in rust blood; do
    db=$dir/$maker.foundry
    "${!maker}" make "$db"; same "$db" "made by $maker"
    "$blood" more "$db";    same "$db" "made by $maker, changed by blood"
    "$rust" more "$db";     same "$db" "made by $maker, changed by both"
    sqlite_ok "$db"
done
