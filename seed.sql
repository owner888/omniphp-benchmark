-- Run only in a dedicated benchmark database. No existing rows are deleted.
BEGIN;
CREATE TABLE IF NOT EXISTS bench_users (
    id bigint PRIMARY KEY,
    name varchar(100) NOT NULL,
    email varchar(160) NOT NULL UNIQUE,
    score integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at timestamptz DEFAULT NULL
);
INSERT INTO bench_users (id, name, email, score)
SELECT n, 'User #' || n, 'user' || n || '@bench.local', (n * 37) % 10000
FROM generate_series(1, 10000) AS n
ON CONFLICT (id) DO NOTHING;
DO $$
BEGIN
    IF (SELECT count(*) FROM bench_users) <> 10000 OR EXISTS (
        SELECT 1 FROM bench_users WHERE id NOT BETWEEN 1 AND 10000
          OR name <> 'User #' || id OR email <> 'user' || id || '@bench.local'
          OR score <> (id * 37) % 10000
    ) THEN
        RAISE EXCEPTION 'Unexpected benchmark fixture; use a fresh dedicated database';
    END IF;
END $$;
COMMIT;
ANALYZE bench_users;
