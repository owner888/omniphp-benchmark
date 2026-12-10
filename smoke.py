"""Verify actual response payloads (and optional parity headers) for all five endpoints."""
import json
import re
import subprocess
import sys
from urllib.request import urlopen

framework, base = sys.argv[1], sys.argv[2]
flags = set(sys.argv[3:])
http2 = '--http2' in flags
parity = '--parity' in flags


def get_with_headers(path):
    if http2:
        raw = subprocess.check_output(
            ['curl', '--http2-prior-knowledge', '-fsS', '-D', '-', '--max-time', '10', '-w', '\n%{http_version}', base + path],
            text=True,
        )
        raw, version = raw.rsplit('\n', 1)
        assert version == '2', f'Expected HTTP/2, got HTTP/{version}'
        head, body = re.split(r'\r?\n\r?\n', raw, maxsplit=1)
        headers = {}
        for line in head.splitlines()[1:]:
            if ':' in line:
                k, v = line.split(':', 1)
                headers[k.strip().lower()] = v.strip()
        return json.loads(body), headers
    with urlopen(base + path, timeout=10) as response:
        assert response.status == 200
        headers = {k.lower(): v for k, v in response.headers.items()}
        return json.load(response), headers


def get(path):
    body, _ = get_with_headers(path)
    return body


def user(i):
    return dict(id=i, name=f'User #{i}', email=f'user{i}@bench.local', score=i * 37 % 10000)


ping_body, ping_headers = get_with_headers('/api/ping')
assert ping_body == dict(ok=True, framework=framework)
if parity:
    for required in ('date', 'x-request-id', 'x-content-type-options', 'x-frame-options'):
        assert ping_headers.get(required), f'Missing parity header {required} on {framework}: {ping_headers}'
    _, ping_headers2 = get_with_headers('/api/ping')
    assert ping_headers['x-request-id'] != ping_headers2['x-request-id'], f'X-Request-Id did not change per request on {framework}'

items = [dict(id=i, title=f'Benchmark Item #{i}', price=round(i * 19.95, 2), active=i % 2 == 0,
              tags=['perf', 'api', f'v{i%5}']) for i in range(1, 21)]
assert get('/api/json') == dict(framework=framework, count=20, items=items)
assert get('/api/db/users/42') == dict(framework=framework, user=user(42))
assert get('/api/db/users?limit=20') == dict(framework=framework, count=20, users=[user(i) for i in range(1, 21)])
assert get('/api/io/sleep') == dict(ok=True, framework=framework, sleep_ms=10)
proto = 'HTTP/2' if http2 else 'HTTP/1.1'
extra = ' + parity headers' if parity else ''
print(f'  Smoke OK: all five {proto} endpoint payloads{extra} match ({framework})')
