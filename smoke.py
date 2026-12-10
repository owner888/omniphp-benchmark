"""Verify the actual response values, not just HTTP status or schema."""
import json
import sys
from urllib.request import urlopen

framework, base = sys.argv[1:]


def get(path):
    with urlopen(base + path, timeout=10) as response:
        assert response.status == 200
        return json.load(response)


def user(i):
    return dict(id=i, name=f'User #{i}', email=f'user{i}@bench.local', score=i * 37 % 10000)


assert get('/api/ping') == dict(ok=True, framework=framework)
items = [dict(id=i, title=f'Benchmark Item #{i}', price=round(i*19.95, 2), active=i%2==0,
              tags=['perf', 'api', f'v{i%5}']) for i in range(1, 21)]
assert get('/api/json') == dict(framework=framework, count=20, items=items)
assert get('/api/db/users/42') == dict(framework=framework, user=user(42))
assert get('/api/db/users?limit=20') == dict(framework=framework, count=20, users=[user(i) for i in range(1, 21)])
assert get('/api/io/sleep') == dict(ok=True, framework=framework, sleep_ms=10)
print(f'  Smoke OK: all five endpoint payloads match the fixture ({framework})')
