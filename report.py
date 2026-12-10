"""Render measured throughput (median + min/max + CV%), latency, errors and RSS."""
import json
import statistics
import sys
from pathlib import Path

root = Path(sys.argv[1])
frameworks = ('omniphp', 'laravel-go', 'laravel-rust')
cases = ('ping', 'json', 'db_single', 'db_list', 'io_sleep_64', 'io_sleep_128')
lines = ['# Benchmark results', '', '```', (root / 'environment.txt').read_text().strip(), '```']


def load_runs(folder: Path, fw: str, case: str) -> list[dict]:
    multi = sorted(folder.glob(f'{fw}_{case}_r*.json'), key=lambda p: int(p.stem.rsplit('_r', 1)[1]))
    if multi:
        return [json.loads(p.read_text()) for p in multi]
    single = folder / f'{fw}_{case}.json'
    return [json.loads(single.read_text())] if single.exists() else []


for folder in sorted(root.glob('workers-*')):
    has_multi = any(folder.glob('*_r*.json'))
    if has_multi:
        lines += ['', f'## {folder.name}', '',
                  '| Scenario | Framework | Median RPS | Min–Max RPS | CV% | Avg ms | p50 ms | p95 ms | p99 ms | HTTP 200 | Errors |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    else:
        lines += ['', f'## {folder.name}', '',
                  '| Scenario | Framework | RPS | Avg ms | p50 ms | p95 ms | p99 ms | HTTP 200 | Errors |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|']

    for case in cases:
        for fw in frameworks:
            runs = load_runs(folder, fw, case)
            if not runs:
                continue
            rps = [r['summary']['requestsPerSec'] for r in runs]
            avg = [r['summary']['average'] * 1000.0 for r in runs]
            p50 = [r['latencyPercentiles']['p50'] * 1000.0 for r in runs]
            p95 = [r['latencyPercentiles']['p95'] * 1000.0 for r in runs]
            p99 = [r['latencyPercentiles']['p99'] * 1000.0 for r in runs]
            ok_total = sum(r['statusCodeDistribution'].get('200', 0) for r in runs)
            err_total = sum(
                sum(r['errorDistribution'].values())
                + sum(v for k, v in r['statusCodeDistribution'].items() if k != '200')
                for r in runs
            )
            if has_multi:
                cv = (statistics.stdev(rps) / statistics.mean(rps) * 100.0) if len(rps) > 1 else 0.0
                cells = [
                    case, fw,
                    f'{statistics.median(rps):,.0f}',
                    f'{min(rps):,.0f}–{max(rps):,.0f}',
                    f'{cv:.1f}%',
                    f'{statistics.median(avg):.3f}',
                    f'{statistics.median(p50):.3f}',
                    f'{statistics.median(p95):.3f}',
                    f'{statistics.median(p99):.3f}',
                    f'{ok_total:,}',
                    str(err_total),
                ]
            else:
                cells = [
                    case, fw,
                    f'{rps[0]:,.0f}',
                    f'{avg[0]:.3f}',
                    f'{p50[0]:.3f}',
                    f'{p95[0]:.3f}',
                    f'{p99[0]:.3f}',
                    f'{ok_total:,}',
                    str(err_total),
                ]
            lines.append('| ' + ' | '.join(cells) + ' |')

    lines += ['', '| Framework | Warm RSS (MiB) | Final RSS (MiB) |', '|---|---:|---:|']
    for fw in frameworks:
        path = folder / f'{fw}_meta.json'
        if path.exists():
            m = json.loads(path.read_text())
            lines.append(f"| {fw} | {m['rss_warmup_mb']:.2f} | {m['rss_after_mb']:.2f} |")

(root / 'REPORT.md').write_text('\n'.join(lines) + '\n')
