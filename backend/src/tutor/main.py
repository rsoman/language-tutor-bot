"""FastAPI entry point: builds the app from the routers (architecture.md, folder layout).

Run locally:  uv run uvicorn tutor.main:app --reload
"""

from fastapi import FastAPI

from tutor.routers import conversations, grammar, health, languages, scenarios, words


def create_app() -> FastAPI:
    """Build the app with every router included."""
    app = FastAPI(title="Language Tutor Bot", version="0.1.0")
    app.include_router(health.router)
    app.include_router(languages.router)
    app.include_router(conversations.router)
    app.include_router(words.router)
    app.include_router(scenarios.router)
    app.include_router(grammar.router)

    # Spec 001 (echo endpoint) is yours to hand-write. See specs/001-echo-endpoint.md.

    return app


app = create_app()
