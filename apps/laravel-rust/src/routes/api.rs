use laravel::db;
use laravel::prelude::*;
use serde::Serialize;
use serde_json::json;

#[derive(Serialize)]
struct BenchItem {
    id: usize,
    title: String,
    price: f64,
    active: bool,
    tags: Vec<String>,
}

#[derive(db::FromRow, Serialize)]
struct BenchUser {
    id: i64,
    name: String,
    email: String,
    score: i32,
}

#[laravel::query]
struct ListQuery {
    #[default = 20]
    limit: i64,
}

pub fn routes(route: &mut Router) {
    route.get("/ping", ping);
    route.get("/json", json_payload);
    route.get("/db/users/{id}", db_user_show);
    route.get("/db/users", db_user_list);
    route.get("/io/sleep", io_sleep);
}

async fn ping() -> Json<serde_json::Value> {
    Json(json!({
        "ok": true,
        "framework": "laravel-rust",
    }))
}

async fn json_payload() -> Json<serde_json::Value> {
    let mut items = Vec::with_capacity(20);
    for i in 1..=20 {
        items.push(BenchItem {
            id: i,
            title: format!("Benchmark Item #{i}"),
            price: ((i as f64) * 19.95 * 100.0).round() / 100.0,
            active: i % 2 == 0,
            tags: vec!["perf".to_string(), "api".to_string(), format!("v{}", i % 5)],
        });
    }
    Json(json!({
        "framework": "laravel-rust",
        "count": items.len(),
        "items": items,
    }))
}

async fn db_user_show(Params(id): Params<i64>) -> laravel::Result<Json<serde_json::Value>> {
    let user: BenchUser = db::table("bench_users")
        .select(["id", "name", "email", "score"])
        .find(id)
        .await?
        .or_abort(404)?;

    Ok(Json(json!({
        "framework": "laravel-rust",
        "user": user,
    })))
}

async fn db_user_list(Query(query): Query<ListQuery>) -> laravel::Result<Json<serde_json::Value>> {
    let limit = query.limit.clamp(1, 100) as u64;
    let users: Vec<BenchUser> = db::table("bench_users")
        .select(["id", "name", "email", "score"])
        .order_by("id")
        .limit(limit)
        .get()
        .await?;

    Ok(Json(json!({
        "framework": "laravel-rust",
        "count": users.len(),
        "users": users,
    })))
}

async fn io_sleep() -> laravel::Result<Json<serde_json::Value>> {
    db::query!("SELECT pg_sleep(0.01)").statement().await?;

    Ok(Json(json!({
        "ok": true,
        "framework": "laravel-rust",
        "sleep_ms": 10,
    })))
}
