#!/usr/bin/env bash
# Has the Blood and the Rust library make repositories and stores, change each other's, and read
# all of them. What they print, and what lies in the stores, must be the same to the byte.
# Needs hero_foundry checked out beside this repository. `run.sh big` adds the slow part.
set -euo pipefail
export PATH=$HOME/.local/blood:$PATH
here=$(cd "$(dirname "$0")" && pwd)
dir=$HOME/hero/var/test_foundry_interop
export CARGO_TARGET_DIR=$(lab builder target-dir)
rust=$CARGO_TARGET_DIR/release/foundry_interop
root=$here/../..
blood=$root/target/interop
core=$root/../hero_foundry/crates/hero_foundry_core/src
# What is tested is the checkout beside this one, not what is on the Forge.
# Cargo waits for every other build on this box, so it only runs when the Rust side changed.
if [ ! -e "$rust" ] || [ -n "$(find "$core" "$here/rust/src" "$here/rust/Cargo.toml" -newer "$rust" -name '*.*' -type f | head -1)" ]; then
    # In a copy: this writes the lock for the local checkout, and the one in git names the Forge.
    mkdir -p "$root/target/interop_rust"; cp -rp "$here/rust/." "$root/target/interop_rust"
    (cd "$root/target/interop_rust" && nice -n 10 cargo build --release --offline --quiet -j 5 \
        --config "patch.'https://forge.ourworld.tf/lhumina_code/hero_foundry.git'.hero_foundry_core.path='$core/..'") & cargo=$!
fi
(cd "$root" && blood build foundry_interop.main -o target/interop)
# A build that failed must not leave the test to an old program.
[ -z "${cargo:-}" ] || wait "$cargo" || { echo "Rust does not build" >&2; exit 1; }

rm -rf "$dir"; mkdir -p "$dir"
trap 'rm -rf "$dir"' EXIT

fail() { echo "NOT THE SAME: $1" >&2; exit 1; }
same() { # DB STORE WHAT
    diff <("$rust" show "$1" $2) <("$blood" show "$1" $2) >&2 || fail "$3"
    echo "same: $3 ($("$blood" show "$1" $2 | wc -l) lines)"
}
sqlite_ok() { python3 -I "$here/index.py" ok "$1"; }
index() { python3 -I "$here/index.py" rows "$1"; }

small() {
    for maker in rust blood; do
        db=$dir/$maker.foundry
        "${!maker}" make "$db"; same "$db" "" "made by $maker"
        "$blood" more "$db";    same "$db" "" "made by $maker, changed by blood"
        "$rust" more "$db";     same "$db" "" "made by $maker, changed by both"
        sqlite_ok "$db"
        # The index made again from the artifacts alone, by each, is the one that was there.
        index "$db" > "$dir/$maker.rows"
        for by in rust blood; do
            cp "$db" "$dir/again.foundry"
            [ $by = blood ] || python3 -I "$here/index.py" drop "$dir/again.foundry"
            "${!by}" rebuild "$dir/again.foundry"
            diff "$dir/$maker.rows" <(index "$dir/again.foundry") >&2 || fail "index made again by $by"
            echo "same: index of $maker made again by $by ($(wc -l < "$dir/$maker.rows") rows)"
            rm "$dir/again.foundry"
        done
    done
}

sum=$(command -v sha256sum || echo "shasum -a 256")   # macOS before 15 has only the second
blobs() { (cd "$1/blobs" && find . -type f | sort | xargs $sum); }

stores() { # COMMAND: what `large` or `huge` makes
    for maker in rust blood; do
        mkdir -p "$dir/$1/$maker"
        "${!maker}" "$1" "$dir/$1/$maker/db.foundry" "$dir/$1/$maker-store" &
    done
    wait $(jobs -p)
    diff <(blobs "$dir/$1/rust-store") <(blobs "$dir/$1/blood-store") >&2 || fail "the blocks of $1"
    echo "same: $(blobs "$dir/$1/blood-store" | wc -l) blocks of $1"
    # Without a store the lists show: the same files, hash for hash.
    diff <("$rust" show "$dir/$1/rust/db.foundry" | grep '^  ') <("$blood" show "$dir/$1/blood/db.foundry" | grep '^  ') >&2 || fail "the lists of $1"
}

large() {
    stores large
    for maker in rust blood; do
        db=$dir/large/$maker/db.foundry store=$dir/large/$maker-store
        same "$db" "$store" "large files of $maker"
        other=$([ $maker = rust ] && echo blood || echo rust)
        "${!other}" edit "$db" "$store"; same "$db" "$store" "large files of $maker, changed by $other"
        # Blocks that Rust left behind: Blood frees those and no other.
        n=$(blobs "$store" | wc -l)
        "$rust" lose "$db" "$store"
        lost=$(( $(blobs "$store" | wc -l) - n ))
        [ "$("$blood" free "$db" "$store")" = 0 ] || fail "new blocks were freed"
        python3 -I "$here/index.py" late "$store/meta/index.db"
        freed=$("$blood" free "$db" "$store")
        [ "$freed" = "$lost" ] && [ "$freed" -gt 0 ] || fail "freed $freed of $lost lost blocks"
        same "$db" "$store" "large files of $maker, after $freed lost blocks were freed"
        "$blood" check "$db" "$store"
        sqlite_ok "$db"; sqlite_ok "$store/meta/index.db"
    done
    diff <(blobs "$dir/large/rust-store") <(blobs "$dir/large/blood-store") >&2 || fail "the blocks after a change"
}

# A repository as one file: each reads that of the other. Two copies that went on by themselves
# become one again, and whoever joins them, and on whichever side, makes the same commit.
moved() {
    m=$dir/moved; mkdir -p "$m/start"
    "$rust" make "$m/start/db.foundry"; "$blood" more "$m/start/db.foundry"
    "$blood" fork "$m/start/db.foundry" "$m/store" 0
    for by in rust blood; do "${!by}" export "$m/start/db.foundry" "$m/store" "$m/$by.0"; done
    for by in rust blood; do for from in rust blood; do
        [ $by = rust ] || mkdir -p "$m/$by-$from"
        "${!by}" import "$m/$by-$from/db.foundry" "$m/$by-store" "$m/$from.0"
        same "$m/$by-$from/db.foundry" "$m/$by-store" "made by $by from the file of $from"
        diff <("$rust" show "$m/start/db.foundry" "$m/store") <("$rust" show "$m/$by-$from/db.foundry" "$m/$by-store") >&2 || fail "a repository that was moved"
        diff <(index "$m/start/db.foundry") <(index "$m/$by-$from/db.foundry") >&2 || fail "the index of a repository that was moved"
        sqlite_ok "$m/$by-$from/db.foundry"
    done; done
    # The name of a Hero among others: the key that one makes is the key of the other.
    for by in rust blood; do
        mkdir -p "$m/key-$by"; name=$("${!by}" identity "$m/key-$by")
        [ ${#name} = 64 ] && [ "$name" = "$("$rust" identity "$m/key-$by")" ] && [ "$name" = "$("$blood" identity "$m/key-$by")" ] || fail "the key that $by made"
        [ "$(stat -c %a "$m/key-$by/sync_identity.key")" = 600 ] || fail "a key that others can read"
    done
    # The two sides, apart from each other.
    for side in 1 2; do
        mkdir -p "$m/side$side"; "$blood" import "$m/side$side/db.foundry" "$m/store$side" "$m/rust.0"
        "$blood" fork "$m/side$side/db.foundry" "$m/store$side" $side; sleep 0.02
        for by in rust blood; do "${!by}" export "$m/side$side/db.foundry" "$m/store$side" "$m/$by.$side"; done
    done
    for by in rust blood; do for side in 1 2; do
        to=$m/joined-$by-$side; mkdir -p "$to"
        "$blood" import "$to/db.foundry" "$to/store" "$m/$by.$side"
        "${!by}" merge "$to/db.foundry" "$to/store" "$m/$by.$((3 - side))"
        same "$to/db.foundry" "$to/store" "two copies joined by $by at side $side"
        diff <("$rust" show "$m/joined-rust-1/db.foundry" "$m/joined-rust-1/store") <("$rust" show "$to/db.foundry" "$to/store") >&2 || fail "who joins two copies, and where"
        "$blood" check "$to/db.foundry" "$to/store"; sqlite_ok "$to/db.foundry"
    done; done
    "$blood" show "$to/db.foundry" "$to/store" | grep -c 'conflict-' | grep -qv '^0$' || fail "nothing was kept beside"
}

# Both write to one repository and one store at the same time.
together() {
    n=${1:-60}; both=$dir/both$n
    mkdir -p "$both"; db=$both/db.foundry store=$both/store
    "$blood" make "$db"
    first=$("$blood" show "$db" | awk '$1=="commit"{h=$2} END{print h}')
    "$rust" branch "$db" rust "$first"; "$rust" branch "$db" blood "$first"
    "$rust" many "$db" "$store" rust "$n" > "$both/rust.out" & a=$!
    "$blood" many "$db" "$store" blood "$n" > "$both/blood.out" & b=$!
    while kill -0 $b 2>/dev/null; do "$blood" free "$db" "$store" > /dev/null; sleep 0.2; done
    wait $a; wait $b
    [ "$(wc -l < "$both/rust.out")" = "$n" ] && [ "$(wc -l < "$both/blood.out")" = "$n" ] || fail "commits went missing"
    [ "$("$blood" show "$db" "$store" | grep -cE '^commit .* (rust|blood) [0-9]+ ')" = $((2 * n)) ] || fail "not all commits are there"
    same "$db" "$store" "$n commits by each at the same time"
    "$blood" check "$db" "$store"; sqlite_ok "$db"; sqlite_ok "$store/meta/index.db"
}

# A writer is killed at any moment. What it said is there stays, and nothing else is broken.
killed() {
    mkdir -p "$dir/kill"; db=$dir/kill/db.foundry store=$dir/kill/store
    "$blood" make "$db"
    first=$("$blood" show "$db" | awk '$1=="commit"{h=$2} END{print h}')
    "$rust" branch "$db" rust "$first"; "$rust" branch "$db" blood "$first"
    said=0
    for i in $(seq "${1:-12}"); do
        by=$([ $((i % 2)) = 0 ] && echo rust || echo blood)
        "${!by}" many "$db" "$store" $by 100000 > "$dir/kill/out" 2>/dev/null & p=$!
        sleep "0.$((RANDOM % 9 + 1))"; sleep 0.3
        kill -9 $p; wait $p 2>/dev/null || true
        said=$((said + $(wc -l < "$dir/kill/out")))
        "$blood" check "$db" "$store" > /dev/null; sqlite_ok "$db" > /dev/null; sqlite_ok "$store/meta/index.db" > /dev/null
        n=$("$blood" show "$db" "$store" | grep -cE '^commit .* (rust|blood) [0-9]+ ' || true)
        # Each kill can fall between a commit and the word of it.
        [ "$n" -ge "$said" ] && [ "$n" -le $((said + i)) ] || fail "$n commits, and $said were told"
    done
    same "$db" "$store" "$n commits, with $i writers killed"
}

# `run.sh only together 1000`: one part.
if [ "${1:-}" = only ]; then "${@:2}"; echo "the same"; exit; fi
small
large
moved
together
killed
if [ "${1:-}" = big ]; then
    time stores huge
    for maker in rust blood; do same "$dir/huge/$maker/db.foundry" "$dir/huge/$maker-store" "a file of 421 MB of $maker"; done
    time together 1000
fi
echo "all the same"
