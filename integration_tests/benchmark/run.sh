#!/usr/bin/env bash
# How much memory and processor time a foundry server takes for the same work, in Blood and in Rust.
#   run.sh LABEL=blood:PROGRAM LABEL=rust:PROGRAM ...
# Each gets its own empty data, and all of it is removed afterwards. The Rust one runs beside the
# hero_foundry of this Hero, on the second socket that a handover uses.
set -euo pipefail
cd "$(dirname "$0")/../.."
dir=$HOME/hero/var/test_bench_foundry
socks=${PATH_SOCKETS:-$HOME/hero/var/sockets}/local
hz=$(getconf CLK_TCK) server=
stop() { [ -z "$server" ] || { kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; server=; }; }
trap 'stop; rm -rf "$HOME/hero/var/test_bench_foundry"; rm -f "$socks/hero_foundry/rpc.sock.test" "$socks/hero_foundry/rpc_bin.sock.test"' EXIT
ticks() { awk '{print $14 + $15}' "/proc/$server/stat"; }
mem() { awk -v k="$1:" '$1 == k {printf "%.1f", $2 / 1024}' "/proc/$server/status"; }
printf 'server\tphase\tcalls\twall_ms\tcpu_ms\tpeak_mb\tafter_mb\tprivate_mb\n'
for one in "$@"; do
    label=${one%%=*} rest=${one#*=}; kind=${rest%%:*} bin=${rest#*:}
    rm -rf "$HOME/hero/var/test_bench_foundry"; mkdir -p "$dir/repositories"
    if [ "$kind" = blood ]; then
        name=test_blood_foundry end=
        "$bin" "$name" "$dir/repositories" "$dir/store" > "$dir/log" 2>&1 & server=$!
    else
        name=hero_foundry end=.test
        HERO_SOCKET_SUFFIX=.test "$bin" --server --path "$dir/repositories" --block-store-root "$dir/store" > "$dir/log" 2>&1 & server=$!
    fi
    for i in $(seq 200); do target/foundry_bench "$name" "$end" create 1 > /dev/null 2>"$dir/err" && break; sleep 0.1; [ "$i" -lt 200 ] || { cat "$dir/err" "$dir/log" >&2; exit 1; }; done
    sleep 3; printf '%s\tidle\t-\t-\t-\t%s\t%s\t%s\n' "$label" "$(mem VmHWM)" "$(mem VmRSS)" "$(mem RssAnon)"
    for step in ${STEPS:-bulk:1:4 commits:15:60 reads:2500:10000 lists:500:2000 history:250:1000 large:2:8 large_reads:5:20}; do
        IFS=: read -r phase times calls <<< "$step"
        echo 5 > "/proc/$server/clear_refs"; before=$(ticks)
        ms=$(target/foundry_bench "$name" "$end" "$phase" "$times")
        printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$phase" "$calls" "$ms" $(( ($(ticks) - before) * 1000 / hz )) "$(mem VmHWM)" "$(mem VmRSS)" "$(mem RssAnon)"
    done
    sleep 5; before=$(ticks); sleep 5
    printf '%s\trest 5 s\t-\t5000\t%s\t-\t%s\t%s\n' "$label" $(( ($(ticks) - before) * 1000 / hz )) "$(mem VmRSS)" "$(mem RssAnon)"
    stop
done
