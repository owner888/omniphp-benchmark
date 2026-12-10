mod config;
mod routes;

use laravel::foundation::ApplicationBuilder;
use laravel::Application;

pub fn configure() -> ApplicationBuilder {
    Application::configure().with_routing(|routing, _| {
        routing.api(routes::api::routes).health("/up");
    })
}
