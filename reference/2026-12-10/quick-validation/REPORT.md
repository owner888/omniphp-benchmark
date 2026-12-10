# Quick verification results — 1-second measurements

This run verifies the benchmark applications in this repository. It uses a shorter measurement duration than the [six-second reference run](../BENCHMARK_REPORT.md); the two sets of results are presented separately. All 36 measurements returned HTTP 200 with zero errors.

```
Darwin 27.0.0 arm64
PHP 8.6.0 (cli) (built: Nov 17 2026 14:21:54) (NTS)
go version go1.27.4 darwin/arm64
rustc 1.100.1 (20ddd0171 2026-11-25)
oha 1.17.0
18.7 (Homebrew)
duration=1s
```

## 1 worker

| Scenario | Framework | RPS | Avg ms | p50 ms | p95 ms | p99 ms | HTTP 200 | Errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ping | omniphp | 134,950 | 0.472 | 0.427 | 0.843 | 0.938 | 135,341 | 0 |
| ping | laravel-go | 72,063 | 0.886 | 0.736 | 1.834 | 2.127 | 72,231 | 0 |
| ping | laravel-rust | 119,532 | 0.534 | 0.532 | 0.621 | 0.819 | 119,735 | 0 |
| json | omniphp | 65,245 | 0.979 | 0.799 | 1.796 | 3.538 | 65,425 | 0 |
| json | laravel-go | 42,746 | 1.494 | 1.237 | 2.708 | 2.983 | 42,835 | 0 |
| json | laravel-rust | 69,037 | 0.925 | 0.920 | 1.074 | 1.185 | 69,132 | 0 |
| db_single | omniphp | 59,535 | 1.072 | 0.998 | 1.521 | 1.950 | 59,683 | 0 |
| db_single | laravel-go | 39,541 | 1.616 | 1.370 | 3.370 | 3.675 | 39,619 | 0 |
| db_single | laravel-rust | 54,307 | 1.176 | 1.133 | 1.373 | 1.928 | 54,414 | 0 |
| db_list | omniphp | 38,859 | 1.643 | 1.415 | 2.970 | 5.322 | 38,977 | 0 |
| db_list | laravel-go | 28,255 | 2.261 | 1.876 | 4.288 | 5.032 | 28,352 | 0 |
| db_list | laravel-rust | 37,711 | 1.693 | 1.612 | 2.281 | 3.228 | 37,811 | 0 |
| io_sleep_64 | omniphp | 5,426 | 11.725 | 11.388 | 14.055 | 16.777 | 5,488 | 0 |
| io_sleep_64 | laravel-go | 5,469 | 11.642 | 11.237 | 12.688 | 39.468 | 5,532 | 0 |
| io_sleep_64 | laravel-rust | 5,441 | 11.729 | 11.387 | 13.847 | 18.823 | 5,512 | 0 |
| io_sleep_128 | omniphp | 5,642 | 22.439 | 22.314 | 24.634 | 27.818 | 5,774 | 0 |
| io_sleep_128 | laravel-go | 5,328 | 23.687 | 20.933 | 47.736 | 68.141 | 5,459 | 0 |
| io_sleep_128 | laravel-rust | 5,543 | 22.857 | 22.309 | 25.902 | 39.795 | 5,673 | 0 |

| Framework | Warm RSS (MiB) | Final RSS (MiB) |
|---|---:|---:|
| omniphp | 35.31 | 39.83 |
| laravel-go | 33.69 | 45.97 |
| laravel-rust | 24.05 | 20.44 |

## 8 workers

| Scenario | Framework | RPS | Avg ms | p50 ms | p95 ms | p99 ms | HTTP 200 | Errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ping | omniphp | 125,964 | 0.507 | 0.506 | 0.563 | 0.602 | 126,347 | 0 |
| ping | laravel-go | 104,524 | 0.611 | 0.540 | 1.385 | 2.526 | 104,671 | 0 |
| ping | laravel-rust | 124,084 | 0.514 | 0.512 | 0.592 | 0.661 | 124,386 | 0 |
| json | omniphp | 122,313 | 0.522 | 0.518 | 0.625 | 0.840 | 122,454 | 0 |
| json | laravel-go | 87,354 | 0.731 | 0.551 | 1.894 | 3.131 | 87,634 | 0 |
| json | laravel-rust | 121,078 | 0.527 | 0.528 | 0.672 | 0.820 | 121,487 | 0 |
| db_single | omniphp | 62,590 | 1.020 | 0.936 | 1.476 | 1.786 | 62,724 | 0 |
| db_single | laravel-go | 46,313 | 1.379 | 1.067 | 3.217 | 8.901 | 46,458 | 0 |
| db_single | laravel-rust | 58,336 | 1.095 | 1.055 | 1.565 | 2.386 | 58,442 | 0 |
| db_list | omniphp | 55,769 | 1.145 | 1.086 | 1.793 | 3.117 | 55,900 | 0 |
| db_list | laravel-go | 40,591 | 1.573 | 0.348 | 3.286 | 19.982 | 40,695 | 0 |
| db_list | laravel-rust | 53,442 | 1.194 | 1.088 | 1.958 | 7.678 | 53,591 | 0 |
| io_sleep_64 | omniphp | 3,390 | 18.391 | 12.453 | 37.724 | 43.521 | 3,524 | 0 |
| io_sleep_64 | laravel-go | 5,479 | 11.589 | 11.391 | 13.237 | 16.177 | 5,547 | 0 |
| io_sleep_64 | laravel-rust | 5,620 | 11.303 | 11.248 | 12.383 | 14.572 | 5,687 | 0 |
| io_sleep_128 | omniphp | 5,633 | 22.232 | 21.439 | 34.454 | 39.294 | 5,831 | 0 |
| io_sleep_128 | laravel-go | 5,635 | 22.450 | 20.199 | 43.812 | 60.182 | 5,777 | 0 |
| io_sleep_128 | laravel-rust | 5,654 | 22.395 | 22.255 | 24.630 | 27.853 | 5,791 | 0 |

| Framework | Warm RSS (MiB) | Final RSS (MiB) |
|---|---:|---:|
| omniphp | 222.81 | 196.52 |
| laravel-go | 42.42 | 53.55 |
| laravel-rust | 23.80 | 27.92 |
