"""HTTP process of the application."""

from fastapi import FastAPI

from learniverse.transports.http import health


def create_app() -> FastAPI:
    # The schema is generated into contracts/, never served by the running process.
    app = FastAPI(title="Learniverse API", openapi_url=None)
    app.include_router(health.router)
    return app
