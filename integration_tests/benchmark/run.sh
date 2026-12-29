#!/usr/bin/env bash
# How much memory and processor time a foundry server takes for the same work, in Blood and in Rust.
#   run.sh LABEL=blood:PROGRAM LABEL=rust:PROGRAM ...
# Each gets its own empty data, and all of it is removed afterwards. The Rust one runs beside the
# hero_foundry of this Hero, on the second socket that a handover uses.
set -euo pipefail
cd "$(dirname "$0")/../.."
socks=${PATH_SOCKETS:-$HOME/hero/var/sockets}/local
hz=$(getconf CLK_TCK) server=
ALL="bulk=bulk:4:1 commits=commits:15:4 commits_alone=commits:60:1 medium=medium:10:4 staged=staged:100:4
 reads=reads:1000:4 reads_alone=reads:1000:1 reads_32=reads:125:32 stats=stats:250:4 lists=lists:100:4 finds=finds:25:4
 history=history:50:4 diffs=diffs:50:4 recent=recent:3:4
 large=large:2:4 large_alone=large:4:1 edits=edits:3:4 noise=noise:2:4 large_reads=large_reads:5:4
 others=others:40:1 other_reads=other_reads:250:4
 more=more:16:1 reads_10000=reads:250:4 lists_10000=lists:25:4 commits_10000=commits:5:4"
stop() { [ -z "$server" ] || { kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; server=; }; }
made=()
clean() { stop; for d in "${made[@]}"; do case $d in */test_bench_foundry_blood) rm -rf "$d" ;; */test_bench_foundry_rust) rm -rf "$d"; rm -f "$socks/hero_foundry/rpc.sock.test" "$socks/hero_foundry/rpc_bin.sock.test" ;; esac; done; }
trap clean EXIT
if [ "$(uname -s)" = Darwin ]; then
    # macOS has no /proc. Its peak is since the start, not of one step, and it does not say what was written.
    ticks() { ps -o time= -p "$server" | awk -v hz="$hz" '{ n = split($1, p, ":"); s = 0; for (i = 1; i <= n; i++) s = s * 60 + p[i]; printf "%d", s * hz }'; }
    mem() {
        if [ "$1" = VmRSS ]; then ps -o rss= -p "$server" | awk '{printf "%.1f", $1 / 1024}'; return; fi
        local k=phys_footprint:
        if [ "$1" = VmHWM ]; then k=phys_footprint_peak:; fi
        footprint -f bytes "$server" | awk -v k="$k" '$1 == k {printf "%.1f", $2 / 1048576}'
    }
    written() { echo 0; }
    forget_peak() { :; }
    since() { echo -; }
else
    ticks() { awk '{print $14 + $15}' "/proc/$server/stat"; }
    mem() { awk -v k="$1:" '$1 == k {printf "%.1f", $2 / 1024}' "/proc/$server/status"; }
    written() { awk '$1 == "write_bytes:" {printf "%d", $2 / 1048576}' "/proc/$server/io"; }
    forget_peak() { echo 5 > "/proc/$server/clear_refs"; }
    since() { echo $(( $(written) - $1 )); }
fi
printf 'server\tphase\tcalls\twall_ms\tcpu_ms\tpeak_mb\tafter_mb\tprivate_mb\twritten_mb\n'
for one in "$@"; do
    label=${one%%=*} rest=${one#*=}; kind=${rest%%:*} bin=${rest#*:}
    dir=$HOME/hero/var/test_bench_foundry_$kind; made+=("$dir")
    rm -rf "$dir"; mkdir -p "$dir/repositories"
    if [ "$kind" = blood ]; then
        name=test_blood_foundry end=
        "$bin" --server "$name" "$dir/repositories" "$dir/store" > "$dir/log" 2>&1 & server=$!
    else
        name=hero_foundry end=.test
        HERO_SOCKET_SUFFIX=.test "$bin" --server --path "$dir/repositories" --block-store-root "$dir/store" > "$dir/log" 2>&1 & server=$!
    fi
    for i in $(seq 200); do target/foundry_bench "$name" "$end" create 1 > /dev/null 2>"$dir/err" && break; sleep 0.1; [ "$i" -lt 200 ] || { cat "$dir/err" "$dir/log" >&2; exit 1; }; done
    sleep 3; printf '%s\tidle\t-\t-\t-\t%s\t%s\t%s\n' "$label" "$(mem VmHWM)" "$(mem VmRSS)" "$(mem RssAnon)"
    # name=step:times:clients, and each client does it so many times.
    for step in ${STEPS:-$ALL}; do
        name_=${step%%=*}; IFS=: read -r phase times clients <<< "${step#*=}"
        forget_peak; before=$(ticks) disk=$(written)
        ms=$(target/foundry_bench "$name" "$end" "$phase" "$times" "$clients")
        printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$name_" $((times * clients)) "$ms" $(( ($(ticks) - before) * 1000 / hz )) "$(mem VmHWM)" "$(mem VmRSS)" "$(mem RssAnon)" "$(since "$disk")"
    done
    [ -z "${SIZES:-}" ] || du -m "$dir"/repositories/test_bench/db.* >&2
    sleep 5; before=$(ticks); sleep 5
    printf '%s\trest 5 s\t-\t5000\t%s\t-\t%s\t%s\n' "$label" $(( ($(ticks) - before) * 1000 / hz )) "$(mem VmRSS)" "$(mem RssAnon)"
    stop
done
