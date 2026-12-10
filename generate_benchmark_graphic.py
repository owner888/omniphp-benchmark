"""Generate shareable SVGs from recorded oha benchmark results."""

import json
from pathlib import Path
from xml.sax.saxutils import escape

BASE = Path(__file__).resolve().parent / 'reference'
FRAMEWORKS = ('omniphp', 'laravel-go', 'laravel-rust')
CASES = (
    ('ping', 'HTTP routing / JSON', 'Minimal response'),
    ('json', 'Dynamic JSON', '20 objects'),
    ('db_single', 'PostgreSQL lookup', '1 row by primary key'),
    ('db_list', 'PostgreSQL list', '20 rows'),
    ('io_sleep_64', 'Async database I/O', '10 ms sleep · c=64'),
    ('io_sleep_128', 'Connection pool load', '10 ms sleep · c=128'),
)
COLORS = ('#a9a0ff', '#43c9e7', '#ffad76')
WHITE, MUTED, GREEN = '#f4f6fc', '#a1afc4', '#54e5a6'


def render(root, single_dir, multi_dir, out_name, kicker, title, subtitle, hero_sub, footer_note):
    def load(folder):
        return [[json.loads((root / folder / f'{framework}_{case}.json').read_text())
                 for framework in FRAMEWORKS] for case, _, _ in CASES]

    def rates(group):
        return [[item['summary']['requestsPerSec'] for item in row] for row in group]

    single, multi = load(single_dir), load(multi_dir)
    all_runs = [item for group in (single, multi) for row in group for item in row]
    assert all(item['statusCodeDistribution'].keys() == {'200'}
               and not item['errorDistribution']
               and item['summary']['successRate'] == 1 for item in all_runs)
    single_rates, multi_rates = rates(single), rates(multi)

    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">
<defs>
  <linearGradient id="bg" x2="1" y2="1"><stop stop-color="#101524"/><stop offset="1" stop-color="#0b1020"/></linearGradient>
  <radialGradient id="glow"><stop stop-color="#5640a4" stop-opacity=".36"/><stop offset="1" stop-color="#5640a4" stop-opacity="0"/></radialGradient>
  <radialGradient id="blue"><stop stop-color="#13617c" stop-opacity=".22"/><stop offset="1" stop-color="#13617c" stop-opacity="0"/></radialGradient>
  <linearGradient id="card" x2="0" y2="1"><stop stop-color="#20283c"/><stop offset="1" stop-color="#161e30"/></linearGradient>
  <linearGradient id="hero" x2="1" y2="0"><stop stop-color="#302951"/><stop offset="1" stop-color="#1a2235"/></linearGradient>
  <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="#9bb3d8" stroke-opacity=".075"/></pattern>
</defs>
<rect width="1600" height="900" fill="url(#bg)"/>
<ellipse cx="220" cy="130" rx="800" ry="550" fill="url(#glow)"/>
<ellipse cx="1450" cy="140" rx="650" ry="530" fill="url(#blue)"/>
<rect width="1600" height="900" fill="url(#grid)"/>
<g font-family="Arial, Helvetica, sans-serif">''']

    def rect(x, y, w, h, fill, stroke='none', radius=12):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')

    def text(x, y, content, size=20, color=WHITE, weight=400, anchor='start', spacing=0):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(content))}</text>')

    def line(x1, y, x2):
        svg.append(f'<path d="M{x1} {y}H{x2}" stroke="#344057" stroke-opacity=".8"/>')

    def wins(rows):
        return sum(row[0] == max(row) for row in rows)

    def panel(x, panel_title, rows, accent):
        y, w = 316, 738
        rect(x, y, w, 414, 'url(#card)', '#3b4660', 16)
        rect(x + 1, y + 1, w - 2, 5, accent, radius=2)
        text(x + 24, y + 42, panel_title, 27, weight=700)
        count = wins(rows)
        rect(x + w - 165, y + 17, 141, 33, '#183b35', '#28604d', 16)
        text(x + w - 94, y + 39, f'{count}/6 fastest', 17, GREEN, 700, 'middle')
        text(x + 24, y + 69, 'Requests/sec · higher is better', 16, MUTED)
        rect(x + 282, y + 83, 139, 310, '#292a46', '#49436d', 9)
        columns = (x + 351, x + 489, x + 641)
        for col, label, color in zip(columns, ('OmniPHP', 'Laravel Go', 'Laravel Rust'), COLORS):
            text(col, y + 106, label, 17, color, 700, 'middle')
        for i, ((_, label, detail), row) in enumerate(zip(CASES, rows)):
            yy = y + 139 + i * 47
            if i:
                line(x + 24, yy - 22, x + w - 24)
            text(x + 24, yy - 1, label, 17, WHITE, 700)
            text(x + 24, yy + 17, detail, 14, MUTED)
            for col, value in zip(columns, row):
                best = value == max(row)
                if best:
                    rect(col - 61, yy - 21, 122, 33, '#1a483e', '#2b6856', 7)
                text(col, yy + 2, f'{value:,.0f}', 22, GREEN if best else '#d9e2f2', 700 if best else 500, 'middle')

    text(800, 36, kicker, 16, COLORS[0], 700, 'middle', 2.6)
    text(800, 95, title, 57, weight=700, anchor='middle')
    text(800, 132, subtitle, 23, MUTED, anchor='middle')

    ping = single_rates[0]
    go_ratio = ping[0] / ping[1]
    go_text = f'{go_ratio:.2f}x' if go_ratio >= 2.0 else f'+{(go_ratio - 1) * 100:.1f}%'
    rust_text = f'+{(ping[0] / ping[2] - 1) * 100:.1f}%'
    hero = (
        (f'{ping[0]:,.0f}', 'REQUESTS / SEC', hero_sub[0], COLORS[0]),
        (go_text, 'VS LARAVEL GO', hero_sub[1], GREEN),
        (rust_text, 'VS LARAVEL RUST', hero_sub[2], GREEN),
    )
    for i, (number, label, detail, color) in enumerate(hero):
        x = 50 + i * 508
        rect(x, 158, 484, 134, 'url(#hero)' if not i else 'url(#card)', '#4b466d' if not i else '#34435a', 15)
        text(x + 24, 187, label, 15, MUTED, 700, spacing=1.7)
        text(x + 24, 242, number, 55, color, 700)
        text(x + 24, 274, detail, 18, MUTED)

    panel(50, 'Single worker', single_rates, '#9b87ff')
    panel(812, '8 workers', multi_rates, '#42b9dd')

    rect(50, 750, 1500, 100, 'url(#card)', '#3b4660', 14)
    text(76, 785, f'{wins(single_rates) + wins(multi_rates)}/12 throughput wins', 25, GREEN, 700)
    text(76, 817, f'{len(all_runs)}/{len(all_runs)} runs: 100% HTTP 200 · 0 errors', 19, WHITE)
    line(76, 834, 1524)
    text(700, 781, 'Post-test RSS (MB) · 1 worker / 8 workers', 17, MUTED, 700)
    for i, (framework, label) in enumerate(zip(FRAMEWORKS, ('OmniPHP', 'Go', 'Rust'))):
        rss = [json.loads((root / folder / f'{framework}_meta.json').read_text())['rss_after_mb'] for folder in (single_dir, multi_dir)]
        text(700 + i * 285, 815, f'{label}  {rss[0]:.1f} / {rss[1]:.1f}', 19, COLORS[i], 700)
    text(800, 878, footer_note, 16, MUTED, anchor='middle')
    svg.append('</g></svg>')
    (root / out_name).write_text('\n'.join(svg), encoding='utf-8')


render(
    BASE / '2026-12-10',
    'results_1c',
    'results',
    'benchmark-comparison.svg',
    'FIBER + JIT  /  FRAMEWORK PERFORMANCE',
    'OmniPHP v0.7.6 Benchmark',
    'vs Laravel Go v0.3.0 & Laravel Rust v0.3.0  ·  Apple M5  ·  PostgreSQL 18.7',
    ('Single-worker HTTP routing', 'Single-worker HTTP throughput', 'Single-worker HTTP throughput'),
    'PHP 8.6 JIT · Go 1.27 · Rust 1.100 · HTTP/1.1 keep-alive · 64 PG connections total · 10k rows · 6s/run · c=64 unless noted · 2026-12-10',
)

render(
    BASE / '2026-12-10-http2',
    'workers-1',
    'workers-8',
    'benchmark-comparison-http2.svg',
    'NATIVE HTTP/2  /  FIBER + JIT PERFORMANCE',
    'OmniPHP v0.8.0 HTTP/2 Benchmark',
    'vs Laravel Go v0.3.0 & Laravel Rust v0.3.0  ·  Apple M5  ·  PostgreSQL 18.7',
    ('Single-worker HTTP/2 routing', 'Single-worker HTTP/2 throughput', 'Single-worker HTTP/2 throughput'),
    'PHP 8.6 JIT · Go 1.27 · Rust 1.100 · Native HTTP/2 (h2c, 4×16 / 8×8 streams) · 64 PG conns · 10k rows · 6s/run · 2026-12-10',
)
