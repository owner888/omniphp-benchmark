#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
source "$ROOT/env.sh"
DURATION="${BENCH_DURATION:-6s}"
RUNS="${BENCH_RUNS:-3}"
if ! [[ "$RUNS" =~ ^[1-9][0-9]*$ ]]; then echo 'BENCH_RUNS must be a positive integer' >&2; exit 2; fi
PARITY="${BENCH_PARITY:-0}"
case "$PARITY" in 0|1) ;; *) echo 'BENCH_PARITY must be 0 or 1' >&2; exit 2;; esac
PROTO="${BENCH_PROTO:-http1}"
case "$PROTO" in http1|http2) ;; *) echo 'BENCH_PROTO must be http1 or http2' >&2; exit 2;; esac
H2_CONNS_OVERRIDE="${BENCH_H2_CONNS:-}"
MODE="${1:-all}"
case "$MODE" in all) modes=(1 8);; 1|8) modes=("$MODE");; *) echo 'Usage: [BENCH_PROTO=http1|http2] bash run.sh [all|1|8]' >&2; exit 2;; esac
ONLY_FW="${ONLY_FW:-}"
case "$ONLY_FW" in ''|omniphp|laravel-go|laravel-rust) ;; *) echo 'Unknown framework' >&2; exit 2;; esac
mkdir -p runs
RUN_DIR=$(mktemp -d "$ROOT/runs/$(date +%Y%m%d-%H%M%S)-XXXXXX")
CURRENT_PID=''
cleanup() {
    if [[ -n "$CURRENT_PID" ]]; then
        kill -TERM "$CURRENT_PID" 2>/dev/null || true
        wait "$CURRENT_PID" 2>/dev/null || true
        CURRENT_PID=''
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Capture actual toolchain and database versions, without environment secrets.
{
    uname -smr
    if [[ "$(uname -s)" == Darwin ]]; then
        sysctl -n machdep.cpu.brand_string hw.ncpu
        sw_vers -productVersion
    elif [[ -r /proc/cpuinfo ]]; then
        awk -F': ' '/^(model name|Hardware)[[:space:]]*:/ {print $2; exit}' /proc/cpuinfo
        getconf _NPROCESSORS_ONLN
    fi
    php -v | head -n 1
    go version
    rustc --version
    oha --version
    psql -X -Atc 'SHOW server_version'
    printf 'duration=%s\nruns=%s\nprotocol=%s\nparity=%s\n' "$DURATION" "$RUNS" "$PROTO" "$PARITY"
    if [[ "$PROTO" == http2 ]]; then printf 'h2_connections=%s\n' "${H2_CONNS_OVERRIDE:-auto(max(4,workers))}"; fi
} > "$RUN_DIR/environment.txt"

rss_mb() {
    local pids children
    children=$(pgrep -P "$CURRENT_PID" | paste -sd ',' - || true)
    pids="$CURRENT_PID${children:+,$children}"
    ps -o rss= -p "$pids" | awk '{sum+=$1} END {if (NR==0) exit 1; printf "%.2f", sum/1024}'
}

run_suite() {
    local fw="$1" port="$2" workers="$3" out="$4"
    local base="http://127.0.0.1:$port"
    # Refuse to run against an already listening service on this port.
    python3 - "$port" <<'PY'
import socket, sys
with socket.socket() as sock:
    sock.bind(('127.0.0.1', int(sys.argv[1])))
PY
    local h2_flag=0
    local h2_conns="${H2_CONNS_OVERRIDE:-$((workers > 4 ? workers : 4))}"
    if [[ "$PROTO" == http2 ]]; then
        h2_flag=1
        echo "Benchmarking $fw ($workers workers, http2, $h2_conns TCP conns, runs=$RUNS, parity=$PARITY, local port $port)"
    else
        echo "Benchmarking $fw ($workers workers, http1, runs=$RUNS, parity=$PARITY, local port $port)"
    fi
    (
        export APP_URL="$base" APP_NAME=Laravel BENCH_HTTP2="$h2_flag" BENCH_PORT="$port" BENCH_PARITY="$PARITY"
        case "$fw" in
            omniphp) cd apps/omniphp; exec env BENCH_WORKERS="$workers" DB_POOL_SIZE="$((64 / workers))" php -d zend.assertions=-1 -d opcache.enable_cli=1 -d opcache.jit=tracing -d opcache.jit_buffer_size=128M server.php start ;;
            laravel-go) cd apps/laravel-go; exec env GOMAXPROCS="$workers" ./app serve --host 127.0.0.1 --port "$port" -q ;;
            laravel-rust) cd apps/laravel-rust; exec env DB_CONNECTION=postgres TOKIO_WORKER_THREADS="$workers" ./target/release/laravel-rust serve --host 127.0.0.1 --port "$port" -q ;;
        esac
    ) > "$out/$fw.log" 2>&1 &
    CURRENT_PID=$!
    local ready=0
    local curl_args=(-sf --max-time 1)
    if [[ "$PROTO" == http2 ]]; then curl_args=(--http2-prior-knowledge -sf --max-time 1); fi
    for _ in $(seq 1 150); do
        if ! kill -0 "$CURRENT_PID" 2>/dev/null; then break; fi
        if curl "${curl_args[@]}" "$base/api/ping" >/dev/null 2>&1; then ready=1; break; fi
        sleep 0.1
    done
    if [[ "$ready" != 1 ]]; then echo "Server failed to start; see $out/$fw.log" >&2; exit 1; fi
    local smoke_args=()
    if [[ "$PROTO" == http2 ]]; then smoke_args+=(--http2); fi
    if [[ "$PARITY" == 1 ]]; then smoke_args+=(--parity); fi
    python3 "$ROOT/smoke.py" "$fw" "$base" "${smoke_args[@]}"
    for spec in '2s /api/ping' '1s /api/json' '2s /api/db/users/42' '1s /api/db/users?limit=20'; do
        if [[ "$PROTO" == http2 ]]; then
            oha --http2 --no-tui -w -z "${spec%% *}" -c "$h2_conns" -p 8 "$base${spec#* }" >/dev/null
        else
            oha --no-tui -w -z "${spec%% *}" -c 32 "$base${spec#* }" >/dev/null
        fi
    done
    local before after
    before=$(rss_mb)
    run_case() {
        local scenario="$1" concurrency="$2" path="$3"
        local files=()
        for ((r = 1; r <= RUNS; r++)); do
            local file="$out/${fw}_${scenario}.json"
            if (( RUNS > 1 )); then file="$out/${fw}_${scenario}_r${r}.json"; fi
            if [[ "$PROTO" == http2 ]]; then
                oha --http2 --no-tui -w -t 10s -z "$DURATION" -c "$h2_conns" -p "$((concurrency / h2_conns))" --output-format json "$base$path" > "$file"
            else
                oha --no-tui -w -t 10s -z "$DURATION" -c "$concurrency" --output-format json "$base$path" > "$file"
            fi
            files+=("$file")
            if (( r < RUNS )); then sleep 0.3; fi
        done
        python3 - "$scenario" "${files[@]}" <<'PY'
import json, statistics, sys
scenario, paths = sys.argv[1], sys.argv[2:]
rps_list, p99_list, ok_total, err_total = [], [], 0, 0
for p in paths:
    with open(p) as f:
        d = json.load(f)
    codes = d['statusCodeDistribution']
    errs = sum(d['errorDistribution'].values()) + sum(v for k, v in codes.items() if k != '200')
    ok = codes.get('200', 0)
    if errs or not ok:
        raise SystemExit(f'Benchmark failed in {p}; inspect raw JSON')
    rps_list.append(d['summary']['requestsPerSec'])
    p99_list.append(d['latencyPercentiles']['p99'] * 1000.0)
    ok_total += ok
    err_total += errs
med = statistics.median(rps_list)
p99_med = statistics.median(p99_list)
if len(rps_list) > 1:
    cv = (statistics.stdev(rps_list) / statistics.mean(rps_list)) * 100.0
    print(f"  {scenario}: median {med:,.0f} RPS (range {min(rps_list):,.0f}–{max(rps_list):,.0f}, CV {cv:.1f}%); p99={p99_med:.3f} ms; HTTP 200={ok_total:,}; errors={err_total}")
else:
    print(f"  {scenario}: {med:,.0f} RPS; p99={p99_med:.3f} ms; HTTP 200={ok_total:,}; errors={err_total}")
PY
    }
    run_case ping 64 /api/ping
    run_case json 64 /api/json
    run_case db_single 64 /api/db/users/42
    run_case db_list 64 '/api/db/users?limit=20'
    run_case io_sleep_64 64 /api/io/sleep
    run_case io_sleep_128 128 /api/io/sleep
    after=$(rss_mb)
    printf '{"framework":"%s","workers":%s,"db_max_connections":64,"rss_warmup_mb":%s,"rss_after_mb":%s}\n' "$fw" "$workers" "$before" "$after" > "$out/${fw}_meta.json"
    cleanup
    sleep 1
}

for workers in "${modes[@]}"; do
    out="$RUN_DIR/workers-$workers"
    mkdir -p "$out"
    port=18081
    for fw in omniphp laravel-go laravel-rust; do
        if [[ -z "$ONLY_FW" || "$ONLY_FW" == "$fw" ]]; then run_suite "$fw" "$port" "$workers" "$out"; fi
        port=$((port + 1))
    done
done
python3 "$ROOT/report.py" "$RUN_DIR"
echo "Results: $RUN_DIR"
