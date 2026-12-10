# OmniPHP vs Laravel Go vs Laravel Rust — Framework Benchmarks

[中文说明](README.zh-CN.md) · [OmniPHP](https://omniphp.com/) · [Framework source](https://github.com/owner888/omniphp)

An open benchmark suite comparing OmniPHP, Laravel Go and Laravel Rust under equivalent workloads, database fixtures and load conditions. Reproduce the tests on your own machine, explore the raw measurements, and compare the results.

![OmniPHP v0.8.0 HTTP/2 benchmark results](reference/2026-12-10-http2/benchmark-comparison-http2.png)

## Published native HTTP/2 run — OmniPHP v0.8.0 (2026-12-10)

Apple M5 (10 cores, macOS 27.0.1), PHP 8.6.0 with tracing JIT, Go 1.27.4, Rust 1.100.1, PostgreSQL 18.7, and oha 1.17.0. Native HTTP/2 cleartext (h2c, prior knowledge) with 4 TCP connections × 16 streams for single-worker (64 concurrent; 4 × 32 for 128) and 8 TCP connections × 8 streams for eight-worker (64 concurrent; 8 × 16 for 128), six-second measurements after warmup.

| Single-worker HTTP/2 throughput (requests/sec) | OmniPHP 0.8.0 | Laravel Go 0.3.0 | Laravel Rust 0.3.0 |
|---|---:|---:|---:|
| Minimal HTTP / JSON | **283,910** | 38,479 | 141,558 |
| Dynamic JSON (20 objects) | **99,620** | 28,542 | 61,553 |
| PostgreSQL primary-key lookup | **70,151** | 25,959 | 52,016 |
| PostgreSQL list (20 rows) | **42,416** | 20,673 | 33,708 |
| Async database I/O (c=64) | 5,634 | 5,590 | **5,728** |
| Async database I/O (c=128) | 5,695 | 5,682 | **5,728** |

**OmniPHP v0.8.0 led 4/6 single-worker and 4/6 eight-worker HTTP/2 throughput tests.** For minimal HTTP/JSON, single-worker throughput reached **283,910 RPS** (+100.6% vs Laravel Rust, 7.38× vs Laravel Go) with 0.404 ms p99 latency (vs 0.860 ms Rust, 3.632 ms Go). All 36 measurements returned HTTP 200 with zero errors. Rust led the database sleep I/O cases and used less memory (RSS). In eight-worker mode, OmniPHP splits the 64-connection pool across 8 separate worker processes (8 PG connections each), so uneven TCP connection distribution across workers reduces throughput in sleep-bound pool-queueing scenarios.

- [Full HTTP/2 report](reference/2026-12-10-http2/REPORT.md) · [Raw JSON, 1 worker](reference/2026-12-10-http2/workers-1) · [8 workers](reference/2026-12-10-http2/workers-8) · [SVG graphic](reference/2026-12-10-http2/benchmark-comparison-http2.svg)

## Header parity & multi-run variance (`BENCH_PARITY=1 BENCH_RUNS=3`)

By default, Laravel Go and Laravel Rust attach per-request `Date`, `X-Request-Id` (32-hex random ID), `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Vary` and CORS headers on every API response, whereas OmniPHP keeps those headers opt-in.

To compare with identical middleware & response-header work, `BENCH_PARITY=1` enables a real OmniPHP onion middleware that generates a per-request `bin2hex(random_bytes(16))` `X-Request-Id`, formats `Date`, sets security/CORS headers, and bypasses OmniPHP's zero-header response fast path (verified by `smoke.py --parity`). Each case is measured across **3 runs** (4 seconds each) reporting median, min–max range, and CV%.

### Single-worker HTTP/2 with header parity (3-run median)

| Scenario | OmniPHP v0.8.0 (`php-server v0.8.1`) | Laravel Go v0.3.0 | Laravel Rust v0.3.0 |
|---|---:|---:|---:|
| Minimal HTTP / JSON | 152,693 RPS (p99 **0.527 ms**, CV 2.6%) | 39,759 RPS (`3.091 ms`, CV 2.4%) | **159,728 RPS** (`0.725 ms`, CV 1.6%) |
| Dynamic JSON (20 objects) | **69,740 RPS** (p99 **1.203 ms**, CV 3.5%) | 28,916 RPS (`3.973 ms`, CV 4.1%) | 67,173 RPS (`1.525 ms`, CV 1.1%) |
| PostgreSQL primary-key lookup | **54,009 RPS** (p99 **1.880 ms**, CV 0.7%) | 26,206 RPS (`5.292 ms`, CV 0.5%) | 48,085 RPS (`2.953 ms`, CV 9.9%) |
| PostgreSQL list (20 rows) | **36,756 RPS** (p99 **2.453 ms**, CV 1.0%) | 21,097 RPS (`6.335 ms`, CV 0.5%) | 29,237 RPS (`3.709 ms`, CV 7.7%) |
| Async database I/O (c=64) | 5,582 RPS (CV 0.2%) | 5,520 RPS (CV 1.1%) | **5,605 RPS** (CV 0.5%) |
| Async database I/O (c=128) | 5,735 RPS (CV 0.4%) | 5,730 RPS (CV 0.5%) | **5,757 RPS** (CV 0.1%) |

- [HTTP/2 parity full report (3-run median, range, CV%)](reference/2026-12-10-parity-http2/REPORT.md) · [Raw JSON](reference/2026-12-10-parity-http2/workers-1)
- [HTTP/1.1 parity full report (3-run median, range, CV%)](reference/2026-12-10-parity-http1/REPORT.md) · [Raw JSON](reference/2026-12-10-parity-http1/workers-1)

In HTTP/1.1 parity mode (3-run median), OmniPHP achieves 105,676 RPS on `/ping`, 63,748 on `/json`, 50,836 on single-row DB lookup (p99 1.907 ms vs Rust's 2.089 ms), and **37,551** on 20-row DB list (leading both Rust's 36,041 and Go's 28,431).

## Published HTTP/1.1 run — OmniPHP v0.7.6 (2026-12-10)

![OmniPHP v0.7.6 HTTP/1.1 benchmark results](reference/2026-12-10/benchmark-comparison.png)

Apple M5 (10 cores, macOS 27.0.1), PHP 8.6.0 with tracing JIT, Go 1.27.4, Rust 1.100.1, PostgreSQL 18.7, and oha 1.17.0. Each framework runs separately on the same machine, with six-second HTTP/1.1 keep-alive measurements after warmup. All three use the same 10,000-row database fixture and a total connection pool limit of 64.

| Single-worker throughput (requests/sec) | OmniPHP 0.7.6 | Laravel Go 0.3.0 | Laravel Rust 0.3.0 |
|---|---:|---:|---:|
| Minimal HTTP / JSON | **135,638** | 75,164 | 120,069 |
| Dynamic JSON (20 objects) | **76,053** | 44,765 | 67,482 |
| PostgreSQL primary-key lookup | **57,292** | 39,498 | 55,848 |
| PostgreSQL list (20 rows) | **42,252** | 29,054 | 39,073 |
| Async database I/O (c=64) | **5,506** | 5,348 | 5,285 |
| Async database I/O (c=128) | **5,656** | 5,420 | 5,479 |

**OmniPHP led 6/6 single-worker and 4/6 eight-worker throughput tests.** For the minimal HTTP/JSON endpoint, its single-worker throughput was 80.5% higher than Laravel Go and 13.0% higher than Laravel Rust. All 36 measurements returned HTTP 200 with zero errors. At eight workers, Go led the 64-concurrency I/O test and Rust led the 128-concurrency I/O test. Rust also used less memory (RSS) in both worker configurations and had lower p99 latency than OmniPHP in all six single-worker tests.

- [Detailed reference report](reference/2026-12-10/BENCHMARK_REPORT.md) (Chinese; includes full latency and RSS tables)
- [Raw oha JSON, 1 worker](reference/2026-12-10/results_1c) and [8 workers](reference/2026-12-10/results)
- [SVG graphic](reference/2026-12-10/benchmark-comparison.svg)
- [Quick verification run](reference/2026-12-10/quick-validation/REPORT.md): 36 one-second measurements with zero errors, using the applications in this repository.

### Interpreting the results

The reference measurements and the verification run use the same benchmark handlers and framework versions. The reference applications used the full project scaffolds; this repository uses minimal application entry points. The verification results are listed separately because both the entry points and measurement duration differ.

Worker counts configure application concurrency rather than physical CPU affinity; the database, load generator and runtime threads may use other cores. Multi-worker PHP RSS includes the master and worker processes and may count shared pages more than once. Throughput, tail latency, error rates and memory usage should be considered together. Results vary with hardware, operating system and database configuration.

## Reproduce locally

### Requirements

- macOS or Linux; Bash, Python 3, curl, PostgreSQL 18 (server and `psql`/`createdb` client), oha 1.17.0
- PHP 8.6 with OPcache/JIT, pcntl, posix, pgsql, sockets, mbstring, OpenSSL and PDO; Composer 2
- Go 1.27; Rust 1.100 (Cargo; native build toolchain)
- First setup requires package registry access. Laravel Go and Rust use release builds; no frontend build is necessary.

### Setup and run

Create a dedicated local PostgreSQL database for the 10,000-row test fixture. Use a role with permission to create and populate tables. Configure the connection through `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASS` as needed.

```bash
git clone https://github.com/owner888/omniphp-benchmark.git
cd omniphp-benchmark

export DB_NAME=perf_bench_test
export DB_USER="$(id -un)"     # or your dedicated PostgreSQL role
# DB_HOST defaults to 127.0.0.1, DB_PORT to 5432
# For password authentication, set DB_PASS; createdb prompts for the password if needed.
createdb -h "${DB_HOST:-127.0.0.1}" -p "${DB_PORT:-5432}" -U "$DB_USER" "$DB_NAME"
bash setup.sh
bash run.sh all
```

`setup.sh` installs pinned versions using Composer, Go modules and Cargo, then validates the deterministic fixture. Repeat setup safely against the same fixture; it does not delete existing rows. `run.sh` launches only one framework at a time, validates exact JSON payloads for all five endpoints, warms up each server, and runs six workloads. HTTP requests are sent over loopback. Each run produces a separate directory under `runs/` containing raw JSON, environment details, RSS measurements, server logs and `REPORT.md`. The runner stops if an endpoint fails validation or returns an error during measurement.

```bash
bash run.sh 1                                             # HTTP/1.1, 1 worker, 3 runs (median + CV%)
bash run.sh 8                                             # HTTP/1.1, 8 workers, 3 runs
BENCH_PARITY=1 bash run.sh 1                              # HTTP/1.1 with Date/X-Request-Id/security header parity
BENCH_PROTO=http2 bash run.sh all                         # Native HTTP/2 (h2c), 1 and 8 workers
BENCH_PROTO=http2 BENCH_PARITY=1 bash run.sh 1            # Native HTTP/2 with full header parity, 3 runs
BENCH_RUNS=1 BENCH_DURATION=1s bash run.sh all            # quick verification run
ONLY_FW=omniphp bash run.sh 1                             # a single implementation
```

## Benchmark methodology and source code

| Application | Handlers | Dependencies |
|---|---|---|
| OmniPHP | [server.php](apps/omniphp/server.php) | [composer.lock](apps/omniphp/composer.lock) |
| Laravel Go | [api.go](apps/laravel-go/routes/api.go) | [go.mod](apps/laravel-go/go.mod), [go.sum](apps/laravel-go/go.sum) |
| Laravel Rust | [api.rs](apps/laravel-rust/src/routes/api.rs) | [Cargo.lock](apps/laravel-rust/Cargo.lock) |

- [Database fixture](seed.sql): primary-key and email indexes, deterministic values, 10,000 rows.
- [Runner](run.sh): 64 concurrent HTTP connections by default; 128 for the last I/O case; HTTP/1.1 keep-alive; `oha -w` waits for outstanding requests.
- [Correctness check](smoke.py): compares response fields and values, not just status codes.
- One PHP worker has a 64-connection pool; eight PHP workers have eight connections each. Go's `GOMAXPROCS` and Rust's `TOKIO_WORKER_THREADS` are set to the selected worker count, with `DB_MAX_CONNECTIONS=64`.
- OmniPHP uses OPcache tracing JIT with request logging disabled. In HTTP/2 mode (`BENCH_PROTO=http2`), OmniPHP uses `php-server` v0.8.0 native HTTP/2 with `streamFiberPoolSize=16` (with per-request database Fiber-state cleanup in `FiberKernel`). Because Laravel Go and Laravel Rust v0.3.0 built-in CLI listeners serve HTTP/1.1 only, `BENCH_PROTO=http2` serves the same application handlers over Go's `http.Server` (`SetUnencryptedHTTP2(true)`) and Rust's Axum/Hyper HTTP/2 transport (`Application::into_router()`). Laravel Rust uses the mimalloc allocator.
- No caching of application responses: JSON is constructed for each request; database cases execute a query for each request.

Independent reproductions, methodology improvements and contrary results are welcome. Share your benchmark results, commands, toolchain and hardware details through GitHub Issues or Pull Requests.

## License

MIT. The Go and Rust starter-derived files retain their respective upstream license notices in the application directories.
