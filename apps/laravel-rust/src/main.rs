use std::net::SocketAddr;
use std::process::ExitCode;

// mimalloc handles a server's many small, short-lived allocations across threads faster than the system allocator...
#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

fn main() -> ExitCode {
    if std::env::var("BENCH_HTTP2").as_deref() != Ok("1") {
        return app::configure().run();
    }

    // Laravel Rust's built-in CLI listener serves HTTP/1.1 only; expose the same
    // booted router via Axum/Hyper's native HTTP/1.1 + HTTP/2 server when BENCH_HTTP2=1.
    let mut rt = tokio::runtime::Builder::new_multi_thread();
    rt.enable_all();
    if let Ok(raw) = std::env::var("TOKIO_WORKER_THREADS")
        && let Ok(n) = raw.parse::<usize>()
        && n > 0
    {
        rt.worker_threads(n);
    }

    let runtime = match rt.build() {
        Ok(r) => r,
        Err(e) => {
            eprintln!("Failed to build Tokio runtime: {e}");
            return ExitCode::FAILURE;
        }
    };

    match runtime.block_on(serve_http2()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("HTTP/2 server error: {e}");
            ExitCode::FAILURE
        }
    }
}

async fn serve_http2() -> Result<(), Box<dyn std::error::Error>> {
    let app = app::configure().create();
    app.boot().await.map_err(std::io::Error::other)?;
    let port = std::env::var("BENCH_PORT").unwrap_or_else(|_| "18083".to_string());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;
    axum::serve(
        listener,
        app.into_router()
            .into_make_service_with_connect_info::<SocketAddr>(),
    )
    .await?;
    Ok(())
}
