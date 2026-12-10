<?php

declare(strict_types=1);

require __DIR__ . '/vendor/autoload.php';

use OmniPHP\Database\DB;
use OmniPHP\Http\Context;
use OmniPHP\Http\FiberServer;
use OmniPHP\Http\Middleware;
use OmniPHP\Http\RequestLogger;
use OmniPHP\Http\Router;
use Owner888\Server\Process\SupervisorConfig;
use Owner888\Server\ServerConfig;

// Production benchmark config (matches Laravel Go / Rust production mode)
RequestLogger::disable();
Context::setStripNulls(false);

$port = (int) (getenv('BENCH_PORT') ?: 18081);
$workers = (int) (getenv('BENCH_WORKERS') ?: 8);
$dbHost = (string) (getenv('DB_HOST') ?: '127.0.0.1');
$dbPort = (int) (getenv('DB_PORT') ?: 5432);
$dbName = (string) (getenv('DB_NAME') ?: 'perf_bench_test');
$dbUser = (string) (getenv('DB_USER') ?: throw new RuntimeException('Set DB_USER before starting the benchmark'));
$dbPass = (string) (getenv('DB_PASS') ?: '');
$poolSize = (int) (getenv('DB_POOL_SIZE') ?: 8);

$initDb = static function () use ($dbHost, $dbPort, $dbName, $dbUser, $dbPass, $poolSize): void {
    DB::init([
        'driver' => 'pgsql',
        'host' => $dbHost,
        'port' => $dbPort,
        'database' => $dbName,
        'username' => $dbUser,
        'password' => $dbPass,
        'pool_size' => $poolSize,
        'timeout' => 10.0,
    ]);
};

// Static 20-item payload generator (identical shape across all 3 frameworks)
$buildItems = static function (): array {
    $items = [];
    for ($i = 1; $i <= 20; $i++) {
        $items[] = [
            'id' => $i,
            'title' => "Benchmark Item #{$i}",
            'price' => round($i * 19.95, 2),
            'active' => ($i % 2) === 0,
            'tags' => ['perf', 'api', 'v' . ($i % 5)],
        ];
    }
    return $items;
};

// Optional header & middleware parity mode (matches Laravel Go / Rust default API response headers)
if (getenv('BENCH_PARITY') === '1') {
    Router::middleware(new class implements Middleware {
        private int $dateSec = -1;
        private string $dateHeader = '';

        public function handle(Context $ctx, callable $next): mixed
        {
            $now = time();
            if ($now !== $this->dateSec) {
                $this->dateSec = $now;
                $this->dateHeader = gmdate('D, d M Y H:i:s', $now) . ' GMT';
            }
            $reqId = $ctx->header('x-request-id');
            if (!is_string($reqId) || $reqId === '') {
                $reqId = bin2hex(random_bytes(16));
            }
            $ctx->writer()->withHeaders([
                'Date' => $this->dateHeader,
                'X-Request-Id' => $reqId,
                'X-Content-Type-Options' => 'nosniff',
                'X-Frame-Options' => 'SAMEORIGIN',
                'Vary' => 'Origin',
                'Access-Control-Allow-Origin' => '*',
            ]);
            return $next($ctx);
        }
    });
}

Router::get('/api/ping', static function (Context $ctx): void {
    $ctx->json(['ok' => true, 'framework' => 'omniphp']);
});

Router::get('/api/json', static function (Context $ctx) use ($buildItems): void {
    $ctx->json([
        'framework' => 'omniphp',
        'count' => 20,
        'items' => $buildItems(),
    ]);
});

Router::get('/api/db/users/{id}', static function (Context $ctx): void {
    $id = (int) $ctx->param('id', 1);
    $row = DB::table('bench_users')
        ->select('id', 'name', 'email', 'score')
        ->where('id', $id)
        ->first();
    if ($row === null) {
        $ctx->json(['error' => 'not found'], 404);
        return;
    }
    $ctx->json([
        'framework' => 'omniphp',
        'user' => $row,
    ]);
});

Router::get('/api/db/users', static function (Context $ctx): void {
    $limit = max(1, min(100, (int) $ctx->query('limit', 20)));
    $rows = DB::table('bench_users')
        ->select('id', 'name', 'email', 'score')
        ->orderBy('id', 'asc')
        ->limit($limit)
        ->get();
    $ctx->json([
        'framework' => 'omniphp',
        'count' => count($rows),
        'users' => $rows,
    ]);
});

Router::get('/api/io/sleep', static function (Context $ctx): void {
    DB::scalar('SELECT pg_sleep(0.01)');
    $ctx->json(['ok' => true, 'framework' => 'omniphp', 'sleep_ms' => 10]);
});

$http2 = getenv('BENCH_HTTP2') === '1';
$streamFiberPool = $http2
    ? (int) (getenv('BENCH_STREAM_FIBER_POOL') !== false ? getenv('BENCH_STREAM_FIBER_POOL') : 16)
    : 0;

$serverConfig = new ServerConfig(
    host: '127.0.0.1',
    port: $port,
    maxConnections: 4096,
    reusePort: true,
    http2: $http2,
    streamFiberPoolSize: $streamFiberPool,
);

if ($workers <= 1) {
    $initDb();
    FiberServer::serve($serverConfig);
    exit(0);
}

$supervisor = new SupervisorConfig(
    workers: $workers,
    server: $serverConfig,
    pidFile: __DIR__ . "/runtime/bench_{$port}.pid",
    logFile: '/dev/null',
);

if (!is_dir(__DIR__ . '/runtime')) {
    mkdir(__DIR__ . '/runtime', 0755, true);
}

exit(FiberServer::cli(
    argv: $argv,
    config: $supervisor,
    onWorkerStart: static function () use ($initDb): void {
        $initDb();
    },
    serviceName: 'OmniPHP-Bench',
));
