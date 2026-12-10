#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
for tool in php composer go cargo rustc python3 psql oha curl; do
    command -v "$tool" >/dev/null || { echo "Missing dependency: $tool" >&2; exit 1; }
done
source "$ROOT/env.sh"
psql -X -v ON_ERROR_STOP=1 -f seed.sql
(cd apps/omniphp && composer install --no-dev --prefer-dist --no-interaction --optimize-autoloader)
(cd apps/laravel-go && go build -mod=readonly -o app .)
(cd apps/laravel-rust && cargo build --locked --release)
# Copy the executable to a predictable location even if CARGO_TARGET_DIR is customized.
rust_target=$(cd apps/laravel-rust && cargo metadata --no-deps --format-version 1 | python3 -c 'import json,sys; print(json.load(sys.stdin)["target_directory"])')
mkdir -p apps/laravel-rust/target/release
if [[ "$rust_target/release/laravel-rust" != "$ROOT/apps/laravel-rust/target/release/laravel-rust" ]]; then
    cp "$rust_target/release/laravel-rust" apps/laravel-rust/target/release/laravel-rust
fi
