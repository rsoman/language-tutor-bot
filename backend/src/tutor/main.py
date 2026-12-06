"""FastAPI entry point: builds the app from the routers (architecture.md, folder layout).

Run locally:  uv run uvicorn tutor.main:app --reload
"""

from fastapi import Depends, FastAPI

from tutor.config import Settings, get_settings
from tutor.routers import auth, conversations, grammar, health, languages, scenarios, words

DOCS_ENVIRONMENTS = frozenset({"local", "test"})


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app with every router included. Every route needs a signed-in learner."""
    if settings is None:
        settings = get_settings()
    # FastAPI's API docs sit outside the sign-in check, and a browser cannot send a token when it
    # opens /docs, so outside local and test they are switched off (spec 011).
    show_docs = settings.environment in DOCS_ENVIRONMENTS
    # App-level dependency: a route added later is protected without anyone remembering to,
    # and routes on PUBLIC_ROUTES are let through by the check itself (spec 011).
    app = FastAPI(
        title="Language Tutor Bot",
        version="0.1.0",
        dependencies=[Depends(auth.require_signed_in)],
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.include_router(auth.router)
    app.include_router(health.router)
    app.include_router(languages.router)
    app.include_router(conversations.router)
    app.include_router(words.router)
    app.include_router(scenarios.router)
    app.include_router(grammar.router)
    auth.document_public_routes(app)

    # Spec 001 (echo endpoint) is yours to hand-write. See specs/001-echo-endpoint.md.

    return app


app = create_app()
