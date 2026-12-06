"""Sign-in check for every route, and GET /me (spec 011)."""

import time
from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from tutor.adapters.auth_keys import HttpKeySource, KeySetCache, KeysUnavailable
from tutor.adapters.auth_tokens import InvalidToken, NeonTokenVerifier, TokenVerifier
from tutor.config import get_settings
from tutor.schemas.auth import MeOut, User

router = APIRouter()

# The only routes that need no token (architecture.md#Auth). Adding one needs a reason in its spec.
PUBLIC_ROUTES: frozenset[tuple[str, str]] = frozenset({("GET", "/health"), ("GET", "/languages")})

# Reads "Authorization: Bearer <token>" only: no query string, no cookie (spec 011).
# auto_error=False: a missing header gives None, so we answer with our own 401 body.
bearer_scheme = HTTPBearer(auto_error=False)


def document_public_routes(app: FastAPI) -> None:
    """Make the OpenAPI schema show that PUBLIC_ROUTES need no token.

    The sign-in check is an app-level dependency, so FastAPI marks every route as needing the
    Bearer token in the schema. This takes the mark off the public ones, so the docs match the
    behaviour.
    """
    build_schema = app.openapi

    # Any: the OpenAPI schema is free-form JSON; only "paths" -> path -> method is read.
    def openapi() -> dict[str, Any]:
        schema = build_schema()
        for method, path in PUBLIC_ROUTES:
            operation = schema["paths"].get(path, {}).get(method.lower(), {})
            operation.pop("security", None)
        return schema

    app.openapi = openapi


def not_signed_in() -> HTTPException:
    """The one 401 answer, whatever went wrong, so it tells an attacker nothing."""
    return HTTPException(
        status_code=401, detail="Not signed in", headers={"WWW-Authenticate": "Bearer"}
    )


@lru_cache
def get_token_verifier() -> TokenVerifier:
    """Built once, on first use, so the key cache lives as long as the app. Tests override it."""
    settings = get_settings()
    if settings.neon_auth_url is None:
        # Settings refuse to start without the URL outside test, so this means a test forgot
        # to override this dependency.
        raise RuntimeError("TUTOR_NEON_AUTH_URL is not set")
    keys = KeySetCache(source=HttpKeySource(settings.neon_auth_url), clock=time.time)
    return NeonTokenVerifier(keys=keys, origin=settings.neon_auth_origin, clock=time.time)


def is_public(request: Request) -> bool:
    """True if the matched route is on PUBLIC_ROUTES."""
    route = request.scope.get("route")
    if not isinstance(route, APIRoute):
        return False
    return (request.method, route.path) in PUBLIC_ROUTES


def require_signed_in(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
) -> None:
    """Runs before every route (main.py). Stores the signed-in User in request.state.user."""
    if is_public(request):
        return
    if credentials is None:
        raise not_signed_in()
    try:
        request.state.user = verifier.verify(credentials.credentials)
    except InvalidToken:
        # from None: drop the cause, so nothing about the token can leak into a traceback.
        raise not_signed_in() from None
    except KeysUnavailable:
        raise HTTPException(status_code=503, detail="Sign-in check unavailable") from None


def get_current_user(request: Request) -> User:
    """What a router asks for when it needs the signed-in learner. Never the token."""
    user: User = request.state.user
    return user


@router.get("/me")
def me(user: Annotated[User, Depends(get_current_user)]) -> MeOut:
    """Who is signed in."""
    return MeOut(id=user.id, email=user.email)
