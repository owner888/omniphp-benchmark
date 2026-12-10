# OmniPHP vs Laravel Go vs Laravel Rust — Framework Benchmarks

[中文说明](README.zh-CN.md) · [OmniPHP](https://omniphp.com/) · [Framework source](https://github.com/owner888/omniphp)

An open benchmark suite comparing OmniPHP, Laravel Go and Laravel Rust under equivalent workloads, database fixtures and load conditions. Reproduce the tests on your own machine, explore the raw measurements, and compare the results.

![OmniPHP v0.7.6 benchmark results](reference/2026-12-10/benchmark-comparison.png)

## Published reference run — 2026-12-10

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
bash run.sh 1                       # 1 worker only
bash run.sh 8                       # 8 workers only
BENCH_DURATION=1s bash run.sh all   # quick verification run
ONLY_FW=omniphp bash run.sh 1       # a single implementation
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
- OmniPHP uses OPcache tracing JIT with request logging disabled. Laravel Go and Laravel Rust use production settings, release binaries, standard API routing and error-level logging. Laravel Rust uses the mimalloc allocator.
- No caching of application responses: JSON is constructed for each request; database cases execute a query for each request.

Independent reproductions, methodology improvements and contrary results are welcome. Share your benchmark results, commands, toolchain and hardware details through GitHub Issues or Pull Requests.

## License

MIT. The Go and Rust starter-derived files retain their respective upstream license notices in the application directories.
