# OmniPHP、Laravel Go 与 Laravel Rust 性能基准测试

[English](README.md) · [官方网站](https://omniphp.com/)

这是 OmniPHP、Laravel Go 和 Laravel Rust 的开源性能对比项目。三个框架在相同的测试场景、数据库和负载条件下运行，任何人都可以复现测试、查看完整数据并比较结果。

![OmniPHP v0.8.0 HTTP/2 性能对比](reference/2026-12-10-http2/benchmark-comparison-http2.png)

## 2026-12-10 原生 HTTP/2 性能测试（OmniPHP v0.8.0）

测试环境为 Apple M5（10 核，macOS 27.0.1）、PHP 8.6.0（Tracing JIT）、Go 1.27.4、Rust 1.100.1、PostgreSQL 18.7 和 oha 1.17.0。采用原生 HTTP/2 明文直连（h2c），单 Worker 使用 4 条 TCP 连接 × 16 并发 Stream（64 并发；128 并发为 4 × 32），8 Worker 使用 8 条 TCP 连接 × 8 并发 Stream（64 并发；128 并发为 8 × 16），预热后每项测量 6 秒。

**OmniPHP v0.8.0 在单 Worker 的 4/6 项及 8 Worker 的 4/6 项 HTTP/2 吞吐量测试中领先。** 极简 HTTP/JSON 接口单 Worker 达 **283,910 RPS**（比 Laravel Rust 高 100.6%，达到 Laravel Go 的 7.38 倍），p99 延迟 0.404 ms（Rust 0.860 ms，Go 3.632 ms）。动态 JSON 达 99,620 RPS（+61.8% vs Rust），数据库单行查询达 70,151 RPS（+34.9% vs Rust），列表查询达 42,416 RPS（+25.8% vs Rust）。全部 36 组测量均返回 HTTP 200，零错误。

Rust 在数据库连接池阻塞休眠（`pg_sleep`）场景领先，且驻留内存（RSS）更低。8 Worker 模式下 OmniPHP 将 64 个数据库连接均分到 8 个独立进程（每进程 8 连接），在少量长连接分配不均时，连接池排队场景吞吐量会受影响。由于 Laravel Go 和 Laravel Rust v0.3.0 原生 CLI 监听仅支持 HTTP/1.1，HTTP/2 模式通过二者公开的应用入口启用 Go 原生 `http.Protocols` 与 Rust Axum/Hyper HTTP/2，业务 Handler 完全一致。

[完整 HTTP/2 报告](reference/2026-12-10-http2/REPORT.md) · [单 Worker 原始 JSON](reference/2026-12-10-http2/workers-1) · [8 Worker 原始 JSON](reference/2026-12-10-http2/workers-8)

## 响应头对齐与 3 轮重复方差测试（`BENCH_PARITY=1 BENCH_RUNS=3`）

Laravel Go 与 Laravel Rust 默认对每个响应附加 `Date`、每请求随机 `X-Request-Id`、`X-Content-Type-Options`、`X-Frame-Options`、`Vary` 与 CORS 响应头，而 OmniPHP 默认将这些头设为按需启用。

开启 `BENCH_PARITY=1` 后，OmniPHP 会挂载真实洋葱中间件，对每个请求通过 `bin2hex(random_bytes(16))` 生成独立 `X-Request-Id` 并完整输出上述所有响应头（同时绕过零额外头的快速路径，由 `smoke.py --parity` 逐项核验）。`run.sh` 默认执行 **3 轮重复测量**并统计中位数、最小–最大值区间与变异系数（CV%）。

在 3 轮单 Worker HTTP/2 对齐模式（4 秒/轮）下：
- **极简 HTTP/JSON**：OmniPHP 中位数 **152,693 RPS**（p99 **0.527 ms**，CV 2.6%），接近 Laravel Rust 的 159,728 RPS（p99 `0.725 ms`），达到 Laravel Go 39,759 RPS 的 **3.84 倍**；
- **动态 JSON（20 对象）**：OmniPHP **69,740 RPS**（p99 **1.203 ms**）领先 Rust（67,173 RPS，p99 `1.525 ms`）与 Go（28,916 RPS）；
- **PostgreSQL 单行查询**：OmniPHP **54,009 RPS**（p99 **1.880 ms**，CV 0.7%）领先 Rust（48,085 RPS，p99 `2.953 ms`）**+12.3%**、领先 Go（26,206 RPS）**2.06 倍**；
- **PostgreSQL 20 行列表**：OmniPHP **36,756 RPS**（p99 **2.453 ms**，CV 1.0%）领先 Rust（29,237 RPS，p99 `3.709 ms`）**+25.7%**、领先 Go（21,097 RPS）**1.74 倍**。

[HTTP/2 对齐完整报告（3 轮中位数 / CV%）](reference/2026-12-10-parity-http2/REPORT.md) · [HTTP/1.1 对齐完整报告（3 轮中位数 / CV%）](reference/2026-12-10-parity-http1/REPORT.md)

## 2026-12-10 HTTP/1.1 性能测试结果（OmniPHP v0.7.6）

![HTTP/1.1 性能对比](reference/2026-12-10/benchmark-comparison.png)

测试环境为 Apple M5（10 核，macOS 27.0.1）、PHP 8.6.0（Tracing JIT）、Go 1.27.4、Rust 1.100.1、PostgreSQL 18.7 和 oha 1.17.0。三个框架在同一台机器上依次运行，使用相同的 10,000 行测试数据和总上限为 64 的数据库连接池。预热后通过 HTTP/1.1 Keep-Alive 对每项场景测量 6 秒。

OmniPHP v0.7.6 在单 Worker 的 **6/6 项**及 8 Worker 的 **4/6 项**吞吐量测试中领先。极简 HTTP/JSON 接口的单 Worker 吞吐量达 **135,638 RPS**，比 Laravel Go v0.3.0 高 80.5%，比 Laravel Rust v0.3.0 高 13.0%。全部 36 组测量均返回 HTTP 200，零错误。

在 8 Worker 配置下，Go 在 64 并发 I/O 场景领先，Rust 在 128 并发 I/O 场景领先。Rust 在两种 Worker 配置下的驻留内存（RSS）均更低，单 Worker 六项测试的 p99 延迟均低于 OmniPHP。

[详细测试报告](reference/2026-12-10/BENCHMARK_REPORT.md) · [单 Worker 原始 JSON](reference/2026-12-10/results_1c) · [8 Worker 原始 JSON](reference/2026-12-10/results)

[快速验证报告](reference/2026-12-10/quick-validation/REPORT.md)：使用本仓库的测试应用完成 36 组 1 秒测试，全部零错误。

### 如何解读测试结果

参考测试与快速验证使用相同的 API 处理逻辑和框架版本。参考测试采用完整项目脚手架，本仓库采用最小应用入口。由于运行入口和测量时长不同，两组结果分别展示。

Worker 数量表示应用运行时的并发配置，并非物理 CPU 绑核；数据库、压测工具及运行时线程可能使用其他核心。多进程 PHP 的 RSS 包含主进程和各 Worker，可能重复计算共享内存。建议结合吞吐量、尾延迟、错误率和内存占用综合评估。实际结果因硬件、操作系统和数据库配置而异。

## 本地复测

macOS/Linux，PHP 8.6（含 OPcache/JIT、pgsql、pcntl、posix 等扩展）、Composer、Go 1.27、Rust 1.100、PostgreSQL 18、Python 3、oha 1.17.0、curl。首次安装依赖需联网。不需要 Node.js 或前端编译。

创建专用的本地 PostgreSQL 测试数据库，并使用具有建表及写入测试数据权限的角色。可通过 `DB_USER`、`DB_PASS`、`DB_HOST`、`DB_PORT` 和 `DB_NAME` 配置连接。

```bash
git clone https://github.com/owner888/omniphp-benchmark.git
cd omniphp-benchmark
export DB_NAME=perf_bench_test
export DB_USER="$(id -un)" # 或指定 PostgreSQL 测试角色
createdb -h "${DB_HOST:-127.0.0.1}" -p "${DB_PORT:-5432}" -U "$DB_USER" "$DB_NAME"
bash setup.sh
bash run.sh all
```

`setup.sh` 创建并校验统一测试数据，安装锁定版本的依赖并编译 Go/Rust。重复执行不会删除已有数据。`run.sh` 顺序运行三个服务，核对五个接口的完整 JSON 值，再执行预热和六项压测，任一请求错误都会中止。每次生成独立 `runs/` 目录，包括原始 JSON、日志、版本信息、RSS 和 `REPORT.md`。

```bash
bash run.sh 1                                             # HTTP/1.1，单 Worker，3 轮中位数 + CV%
bash run.sh 8                                             # HTTP/1.1，8 Worker，3 轮
BENCH_PARITY=1 bash run.sh 1                              # HTTP/1.1 完整响应头与中间件对齐模式
BENCH_PROTO=http2 bash run.sh all                         # 原生 HTTP/2（h2c），1 与 8 Worker
BENCH_PROTO=http2 BENCH_PARITY=1 bash run.sh 1            # 原生 HTTP/2 完整响应头对齐，3 轮
BENCH_RUNS=1 BENCH_DURATION=1s bash run.sh all            # 快速验证
ONLY_FW=omniphp bash run.sh 1                             # 仅测试 OmniPHP
```

欢迎通过 GitHub Issues 或 Pull Requests 分享你的复测结果、硬件配置和改进建议。详细测试方法见 [英文 README](README.md)。
