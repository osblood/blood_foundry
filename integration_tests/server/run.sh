#!/usr/bin/env bash
# The Blood server and the Blood client, with nothing of Rust in between but the real hero_router,
# which says who is calling. The server runs as `test_blood_foundry` at its standard socket, with
# its own data, and all of it is removed afterwards.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
name=test_blood_foundry
dir=$HOME/hero/var/$name
socket=${PATH_SOCKETS:-$HOME/hero/var/sockets}/local/$name/rpc_bin.sock
cd "$root"
blood build foundry_server.main -o target/hfoundry
blood build foundry_live_test.main -o target/foundry_live_test

rm -rf "$dir"; mkdir -p "$dir/elsewhere"
server=
stop() { [ -z "$server" ] || { kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; server=; }; }
trap 'stop; rm -rf "$dir" "$(dirname "$socket")"' EXIT
# $1: after how many milliseconds without a change the server commits what is staged, by itself. 0: it does not.
start() {
    FOUNDRY_STAGE_IDLE_MS=$1 target/hfoundry --server "$name" "$dir/repositories" "$dir/dedupestor" & server=$!
    # A server that was killed leaves its socket, so the file says nothing: ask.
    for _ in $(seq 100); do target/hfoundry "$name" list > /dev/null 2>&1 && return; sleep 0.05; done
    echo "the server did not start" >&2; exit 1
}
# Here only the test commits, so a slow machine cannot make two commits of what the test wants in one.
start 0
target/foundry_live_test "$name" "$dir" all
stop
[ ! -e "$socket" ] || { echo "a stopped server left its socket" >&2; exit 1; }
# Here it commits by itself, and the test waits for that.
start 1000
target/foundry_live_test "$name" "$dir" remains

# By hand, and through a server that was killed.
c() { target/hfoundry "$name" "$@"; }
c create notes > /dev/null
c put notes a.md hello > /dev/null
kill -9 "$server"; wait "$server" 2>/dev/null || true
start 1000
[ "$(c cat notes a.md)" = hello ] && [ "$(c ls notes | tail -1)" = "a.md  5" ] || { echo "the client reads something else" >&2; exit 1; }
c delete notes > /dev/null
echo "ok: the client by hand, and a server that was killed"
echo "all good"
