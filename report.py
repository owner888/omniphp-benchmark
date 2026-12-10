"""Render measured throughput, latency, errors and RSS without hardcoded results."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
frameworks = ('omniphp', 'laravel-go', 'laravel-rust')
cases = ('ping', 'json', 'db_single', 'db_list', 'io_sleep_64', 'io_sleep_128')
lines = ['# Benchmark results', '', '```', (root / 'environment.txt').read_text().strip(), '```']
for folder in sorted(root.glob('workers-*')):
    lines += ['', f'## {folder.name}', '',
              '| Scenario | Framework | RPS | Avg ms | p50 ms | p95 ms | p99 ms | HTTP 200 | Errors |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for case in cases:
        for fw in frameworks:
            path = folder / f'{fw}_{case}.json'
            if not path.exists():
                continue
            d = json.loads(path.read_text())
            s, p, codes = d['summary'], d['latencyPercentiles'], d['statusCodeDistribution']
            errors = sum(d['errorDistribution'].values()) + sum(v for k, v in codes.items() if k != '200')
            latency = [s['average'], p['p50'], p['p95'], p['p99']]
            cells = [case, fw, f"{s['requestsPerSec']:,.0f}", *(f'{v*1000:.3f}' for v in latency),
                     f"{codes.get('200', 0):,}", str(errors)]
            lines.append('| ' + ' | '.join(cells) + ' |')
    lines += ['', '| Framework | Warm RSS (MiB) | Final RSS (MiB) |', '|---|---:|---:|']
    for fw in frameworks:
        path = folder / f'{fw}_meta.json'
        if path.exists():
            m = json.loads(path.read_text())
            lines.append(f"| {fw} | {m['rss_warmup_mb']:.2f} | {m['rss_after_mb']:.2f} |")
(root / 'REPORT.md').write_text('\n'.join(lines) + '\n')
