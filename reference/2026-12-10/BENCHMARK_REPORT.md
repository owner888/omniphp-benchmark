# OmniPHP vs Laravel Go vs Laravel Rust 性能基准测试报告

- **测试时间**: 2026-12-10 12:49:20
- **测试硬件**: Apple M5 (10 cores, arm64, macOS 27.0.1)
- **压测工具**: `oha 1.17.0` (HTTP/1.1 Keep-Alive, `-w` 等待收尾请求, 单项 6s + 预热)
- **数据库**: PostgreSQL 18.7 (`perf_bench_test.bench_users`, 10,000 行)
- **运行环境**: OmniPHP `v0.7.6` + `php-server v0.7.5` + `php-async v1.4.3` (PHP `8.6.0` OPcache + tracing JIT) / Laravel Go `v0.3.0` (`go version go1.27.4 darwin/arm64`, release) / Laravel Rust `v0.3.0` (`rustc 1.100.1 (20ddd0171 2026-11-25)`, `--release` + `mimalloc`)
- **所有 36 组压测结果均为 100.00% HTTP 200（0 错误）**。三个服务在同一台机器上依次测试，同一时间只运行一个被测服务。

## 1. 单 Worker 性能对比（1 Worker, DB Pool = 64）

三方分别设置 `BENCH_WORKERS=1`、`GOMAXPROCS=1`、`TOKIO_WORKER_THREADS=1`，配置相同的 PostgreSQL 连接池上限 64，以比较单 Worker 配置下的吞吐量与延迟。这些设置限制应用运行时的并发配置，未对物理 CPU 核心进行绑核。

### 吞吐量对比 (Requests / sec，越高越好)

| 压测场景 | 说明 | OmniPHP (PHP 8.6 JIT) | Laravel Go (Go 1.27) | Laravel Rust (Rust 1.100) | 最快 | OmniPHP / Go | OmniPHP / Rust |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| `GET /api/ping (c=64)` | 纯 HTTP 路由 + 极简 JSON | **135,638** | **75,164** | **120,069** | OmniPHP | 180.5% | 113.0% |
| `GET /api/json (c=64)` | 动态构建 20 条对象 + JSON 序列化 | **76,053** | **44,765** | **67,482** | OmniPHP | 169.9% | 112.7% |
| `GET /api/db/users/42 (c=64)` | PostgreSQL 18 主键单行查询 | **57,292** | **39,498** | **55,848** | OmniPHP | 145.1% | 102.6% |
| `GET /api/db/users?limit=20 (c=64)` | PostgreSQL 18 20行列表查询 | **42,252** | **29,054** | **39,073** | OmniPHP | 145.4% | 108.1% |
| `GET /api/io/sleep (c=64)` | 非阻塞 I/O 并发 (pg_sleep 10ms, 64并发) | **5,506** | **5,348** | **5,285** | OmniPHP | 103.0% | 104.2% |
| `GET /api/io/sleep (c=128)` | 连接池排队压力 (pg_sleep 10ms, 128并发/64池) | **5,656** | **5,420** | **5,479** | OmniPHP | 104.4% | 103.2% |

### 请求延迟与 HTTP 状态（avg / p50 / p95 / p99）

| 压测场景 | 框架 | Req/s | Avg | p50 | p95 | p99 | HTTP 200 / 错误数 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /api/ping (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 135,638 | 0.471 ms | 0.426 ms | 0.844 ms | 0.920 ms | 814,140 / 0 |
| `GET /api/ping (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 75,164 | 0.851 ms | 0.718 ms | 1.74 ms | 2.00 ms | 451,279 / 0 |
| `GET /api/ping (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 120,069 | 0.532 ms | 0.538 ms | 0.593 ms | 0.647 ms | 720,798 / 0 |
| `GET /api/json (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 76,053 | 0.841 ms | 0.805 ms | 0.908 ms | 1.63 ms | 456,598 / 0 |
| `GET /api/json (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 44,765 | 1.43 ms | 1.19 ms | 2.60 ms | 2.79 ms | 268,762 / 0 |
| `GET /api/json (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 67,482 | 0.948 ms | 0.945 ms | 1.05 ms | 1.38 ms | 405,064 / 0 |
| `GET /api/db/users/42 (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 57,292 | 1.12 ms | 1.07 ms | 1.54 ms | 1.65 ms | 343,895 / 0 |
| `GET /api/db/users/42 (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 39,498 | 1.62 ms | 1.40 ms | 3.35 ms | 3.65 ms | 237,101 / 0 |
| `GET /api/db/users/42 (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 55,848 | 1.15 ms | 1.16 ms | 1.25 ms | 1.38 ms | 335,197 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 42,252 | 1.51 ms | 1.46 ms | 2.11 ms | 2.34 ms | 253,625 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 29,054 | 2.20 ms | 1.86 ms | 4.10 ms | 4.46 ms | 174,445 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 39,073 | 1.64 ms | 1.64 ms | 1.75 ms | 1.84 ms | 234,517 / 0 |
| `GET /api/io/sleep (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 5,506 | 11.6 ms | 11.4 ms | 13.1 ms | 14.9 ms | 33,102 / 0 |
| `GET /api/io/sleep (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 5,348 | 12.0 ms | 11.9 ms | 13.8 ms | 15.2 ms | 32,157 / 0 |
| `GET /api/io/sleep (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 5,285 | 12.1 ms | 12.1 ms | 13.6 ms | 14.5 ms | 31,785 / 0 |
| `GET /api/io/sleep (c=128)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 5,656 | 22.6 ms | 22.4 ms | 24.4 ms | 27.3 ms | 34,077 / 0 |
| `GET /api/io/sleep (c=128)` | Laravel Go v0.3.0 (Go 1.27) | 5,420 | 23.6 ms | 21.2 ms | 45.3 ms | 62.0 ms | 32,656 / 0 |
| `GET /api/io/sleep (c=128)` | Laravel Rust v0.3.0 (Rust 1.100) | 5,479 | 23.3 ms | 23.3 ms | 25.0 ms | 26.1 ms | 33,028 / 0 |

### 内存占用 (RSS MB)

| 框架 | 进程/线程模型 | 预热后 RSS (MB) | 压测后 RSS (MB) |
| --- | --- | ---: | ---: |
| OmniPHP v0.7.6 (PHP 8.6 JIT) | 单进程 Fiber (BENCH_WORKERS=1, DB_POOL_SIZE=64) | 34.1 MB | 38.5 MB |
| Laravel Go v0.3.0 (Go 1.27) | Go 调度器 (GOMAXPROCS=1, DB_MAX_CONNECTIONS=64) | 34.0 MB | 46.7 MB |
| Laravel Rust v0.3.0 (Rust 1.100) | Tokio 运行时 (TOKIO_WORKER_THREADS=1, DB_MAX_CONNECTIONS=64) | 17.2 MB | 20.8 MB |

## 2. 8 Worker 性能对比（8 Workers, DB Pool = 64）

三方分别使用 8 个 PHP Worker、`GOMAXPROCS=8` 和 `TOKIO_WORKER_THREADS=8` 配置，PostgreSQL 连接池总上限均为 64。OmniPHP 在 Darwin 下共享监听 socket，在 Linux 下使用 `SO_REUSEPORT`。

### 吞吐量对比 (Requests / sec，越高越好)

| 压测场景 | 说明 | OmniPHP (PHP 8.6 JIT) | Laravel Go (Go 1.27) | Laravel Rust (Rust 1.100) | 最快 | OmniPHP / Go | OmniPHP / Rust |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| `GET /api/ping (c=64)` | 纯 HTTP 路由 + 极简 JSON | **127,621** | **107,926** | **123,597** | OmniPHP | 118.2% | 103.3% |
| `GET /api/json (c=64)` | 动态构建 20 条对象 + JSON 序列化 | **121,276** | **91,205** | **114,088** | OmniPHP | 133.0% | 106.3% |
| `GET /api/db/users/42 (c=64)` | PostgreSQL 18 主键单行查询 | **58,109** | **45,340** | **53,649** | OmniPHP | 128.2% | 108.3% |
| `GET /api/db/users?limit=20 (c=64)` | PostgreSQL 18 20行列表查询 | **53,721** | **39,548** | **48,688** | OmniPHP | 135.8% | 110.3% |
| `GET /api/io/sleep (c=64)` | 非阻塞 I/O 并发 (pg_sleep 10ms, 64并发) | **4,984** | **5,430** | **5,354** | Laravel Go | 91.8% | 93.1% |
| `GET /api/io/sleep (c=128)` | 连接池排队压力 (pg_sleep 10ms, 128并发/64池) | **5,463** | **5,349** | **5,534** | Laravel Rust | 102.1% | 98.7% |

### 请求延迟与 HTTP 状态（avg / p50 / p95 / p99）

| 压测场景 | 框架 | Req/s | Avg | p50 | p95 | p99 | HTTP 200 / 错误数 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /api/ping (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 127,621 | 0.501 ms | 0.497 ms | 0.563 ms | 0.626 ms | 766,127 / 0 |
| `GET /api/ping (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 107,926 | 0.592 ms | 0.547 ms | 1.16 ms | 2.11 ms | 647,981 / 0 |
| `GET /api/ping (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 123,597 | 0.517 ms | 0.519 ms | 0.605 ms | 0.678 ms | 741,773 / 0 |
| `GET /api/json (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 121,276 | 0.527 ms | 0.519 ms | 0.650 ms | 1.01 ms | 728,005 / 0 |
| `GET /api/json (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 91,205 | 0.701 ms | 0.527 ms | 1.96 ms | 3.31 ms | 547,459 / 0 |
| `GET /api/json (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 114,088 | 0.560 ms | 0.558 ms | 0.740 ms | 0.950 ms | 684,803 / 0 |
| `GET /api/db/users/42 (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 58,109 | 1.10 ms | 1.07 ms | 1.48 ms | 2.06 ms | 348,793 / 0 |
| `GET /api/db/users/42 (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 45,340 | 1.41 ms | 1.16 ms | 2.63 ms | 8.51 ms | 272,163 / 0 |
| `GET /api/db/users/42 (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 53,649 | 1.19 ms | 1.11 ms | 1.79 ms | 4.54 ms | 322,022 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 53,721 | 1.19 ms | 0.666 ms | 2.59 ms | 3.54 ms | 322,482 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 39,548 | 1.62 ms | 0.461 ms | 4.05 ms | 17.9 ms | 237,413 / 0 |
| `GET /api/db/users?limit=20 (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 48,688 | 1.31 ms | 1.03 ms | 2.47 ms | 11.5 ms | 292,240 / 0 |
| `GET /api/io/sleep (c=64)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 4,984 | 12.8 ms | 11.7 ms | 18.8 ms | 21.6 ms | 29,987 / 0 |
| `GET /api/io/sleep (c=64)` | Laravel Go v0.3.0 (Go 1.27) | 5,430 | 11.8 ms | 11.5 ms | 13.6 ms | 16.8 ms | 32,644 / 0 |
| `GET /api/io/sleep (c=64)` | Laravel Rust v0.3.0 (Rust 1.100) | 5,354 | 11.9 ms | 11.5 ms | 13.8 ms | 20.7 ms | 32,219 / 0 |
| `GET /api/io/sleep (c=128)` | OmniPHP v0.7.6 (PHP 8.6 JIT) | 5,463 | 23.3 ms | 21.7 ms | 54.2 ms | 57.1 ms | 33,083 / 0 |
| `GET /api/io/sleep (c=128)` | Laravel Go v0.3.0 (Go 1.27) | 5,349 | 23.9 ms | 20.6 ms | 47.7 ms | 68.1 ms | 32,231 / 0 |
| `GET /api/io/sleep (c=128)` | Laravel Rust v0.3.0 (Rust 1.100) | 5,534 | 23.1 ms | 22.5 ms | 25.8 ms | 31.0 ms | 33,333 / 0 |

### 内存占用 (RSS MB)

| 框架 | 进程/线程模型 | 预热后 RSS (MB) | 压测后 RSS (MB) |
| --- | --- | ---: | ---: |
| OmniPHP v0.7.6 (PHP 8.6 JIT) | 1 Master + 8 PHP Workers (共享监听 socket / Linux SO_REUSEPORT, 8×8 PG 池) | 205.5 MB | 206.9 MB |
| Laravel Go v0.3.0 (Go 1.27) | 单进程多线程 (GOMAXPROCS=8, DB_MAX_CONNECTIONS=64) | 42.1 MB | 54.8 MB |
| Laravel Rust v0.3.0 (Rust 1.100) | 单进程多线程 (TOKIO_WORKER_THREADS=8, mimalloc, DB_MAX_CONNECTIONS=64) | 31.2 MB | 28.0 MB |

## 3. OmniPHP 性能优化概览（v0.6.4 → v0.7.6）

OmniPHP 采用常驻 PHP 进程、原生 Fiber 和异步 I/O。以下是此版本的主要性能优化方向：

| 组件 | 优化方向 |
| --- | --- |
| [php-async](https://github.com/owner888/php-async) v1.4.3 | 优化事件循环、定时器调度和读事件分发，改善 tracing JIT 热路径。 |
| [php-server](https://github.com/owner888/php-server) v0.7.5 | 复用 Keep-Alive 连接的事件监听和定时器，减少 HTTP 解析、响应输出及对象创建开销。 |
| [OmniPHP](https://github.com/owner888/omniphp) v0.7.6 | 优化静态与单尾参路由查找、JSON 响应、PostgreSQL 预编译语句复用和查询结果处理。 |

这些优化共同作用于框架的请求处理路径。本报告衡量的是框架整体的表现，并未单独测量各项优化的性能贡献。

## 4. 结果解读与测试范围

- 在本次测试中，OmniPHP 在单 Worker 的六项吞吐量测试及 8 Worker 的四项测试中领先。Go 与 Rust 分别在 8 Worker 的两项 I/O 测试中领先，Rust 在两种 Worker 配置下的 RSS 均较低，单 Worker 的 p99 延迟也较低。
- RSS 为进程驻留内存；多进程 PHP 的 RSS 求和可能重复计算共享页，不等同于独占物理内存。
- 压测客户端、应用和 PostgreSQL 运行在同一台机器上，因此可能共享 CPU、内存等资源。本报告不代表独立数据库主机、其他操作系统或生产环境中的性能，也不用于推断语言本身的性能上限。
- 本报告的数字来自 [单 Worker 原始结果](results_1c/) 和 [8 Worker 原始结果](results/)。欢迎使用[测试仓库](../../README.zh-CN.md)在其他环境复测并分享结果。
