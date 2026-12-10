# Common settings for the local benchmark database. No credentials are committed.
export DB_HOST="${DB_HOST:-127.0.0.1}"
export DB_PORT="${DB_PORT:-5432}"
export DB_NAME="${DB_NAME:-perf_bench_test}"
export DB_USER="${DB_USER:-$(id -un)}"
export DB_PASS="${DB_PASS:-}"
export PGHOST="$DB_HOST" PGPORT="$DB_PORT" PGDATABASE="$DB_NAME" PGUSER="$DB_USER" PGPASSWORD="$DB_PASS"
# Use the same PostgreSQL connection details for all implementations.
export DATABASE_URL="$(python3 - <<'PY'
import os
from urllib.parse import quote
q = lambda key: quote(os.environ[key], safe='')
host = os.environ['DB_HOST']
if ':' in host:
    host = '[' + host + ']'
print(f"postgresql://{q('DB_USER')}:{q('DB_PASS')}@{host}:{q('DB_PORT')}/{q('DB_NAME')}")
PY
)"
export APP_ENV=production APP_DEBUG=false LOG_CHANNEL=stderr LOG_LEVEL=error
export SESSION_DRIVER=database CACHE_STORE=database QUEUE_CONNECTION=database INERTIA_SSR=false
export DB_MAX_CONNECTIONS=64
