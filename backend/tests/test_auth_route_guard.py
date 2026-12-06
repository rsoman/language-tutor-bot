"""Spec 011: every route is protected unless it is on the public list.

Replaces the ADR 0005 guard (tests/test_public_stubs.py). Walks every route the app publishes in
its OpenAPI schema, so a route added later is checked without anyone remembering to add it here.
"""

import re
from typing import Any

import pytest
from auth_fakes import ORIGIN, FakeClock, FakeKeySource, KeyRing
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tutor.adapters.auth_keys import KeySetCache
from tutor.adapters.auth_tokens import NeonTokenVerifier
from tutor.main import create_app
from tutor.routers.auth import PUBLIC_ROUTES, get_token_verifier

EXPECTED_PUBLIC_ROUTES = {("GET", "/health"), ("GET", "/languages")}


def _app() -> FastAPI:
    clock = FakeClock()
    source = FakeKeySource(ring=KeyRing(), published=["key-1"])
    verifier = NeonTokenVerifier(
        keys=KeySetCache(source=source, clock=clock), origin=ORIGIN, clock=clock
    )
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: verifier
    return app


def _routes(app: FastAPI) -> list[tuple[str, str]]:
    """Every API route as (method, path), read from the OpenAPI schema the app publishes."""
    paths: dict[str, dict[str, Any]] = app.openapi()["paths"]
    return sorted(
        (method.upper(), path) for path, operations in paths.items() for method in operations
    )


def _url(path: str) -> str:
    """The path with every {parameter} filled in, e.g. a UUID for a conversation id."""
    return re.sub(r"\{[^}]+\}", "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90", path)


def test_the_public_list_holds_only_health_and_languages() -> None:
    assert set(PUBLIC_ROUTES) == EXPECTED_PUBLIC_ROUTES


def test_every_public_route_exists_in_the_app() -> None:
    assert set(_routes(_app())) >= EXPECTED_PUBLIC_ROUTES


@pytest.mark.parametrize(
    "route",
    [route for route in _routes(create_app()) if route not in EXPECTED_PUBLIC_ROUTES],
    ids=lambda route: f"{route[0]} {route[1]}",
)
def test_every_other_route_answers_401_without_a_token(route: tuple[str, str]) -> None:
    method, path = route
    response = TestClient(_app()).request(method, _url(path))
    assert response.status_code == 401, f"{method} {path} is not protected (spec 011)"


@pytest.mark.parametrize("route", sorted(EXPECTED_PUBLIC_ROUTES), ids=" ".join)
def test_public_routes_answer_without_a_token(route: tuple[str, str]) -> None:
    method, path = route
    response = TestClient(_app()).request(method, path)
    assert response.status_code == 200


def test_openapi_declares_the_bearer_scheme() -> None:
    # So the generated frontend types and the API docs show how to send the token (spec 011).
    schemes: dict[str, dict[str, Any]] = _app().openapi()["components"]["securitySchemes"]
    assert any(
        scheme.get("type") == "http" and scheme.get("scheme", "").lower() == "bearer"
        for scheme in schemes.values()
    )


def test_openapi_lists_get_me() -> None:
    assert "get" in _app().openapi()["paths"]["/me"]


def _operation(app: FastAPI, route: tuple[str, str]) -> dict[str, Any]:
    method, path = route
    operation: dict[str, Any] = app.openapi()["paths"][path][method.lower()]
    return operation


@pytest.mark.parametrize("route", sorted(EXPECTED_PUBLIC_ROUTES), ids=" ".join)
def test_openapi_shows_public_routes_without_a_token(route: tuple[str, str]) -> None:
    # The schema must match the behaviour: these routes answer without a token.
    assert "security" not in _operation(_app(), route)


@pytest.mark.parametrize(
    "route",
    [route for route in _routes(create_app()) if route not in EXPECTED_PUBLIC_ROUTES],
    ids=lambda route: f"{route[0]} {route[1]}",
)
def test_openapi_shows_every_other_route_needs_a_token(route: tuple[str, str]) -> None:
    assert _operation(_app(), route).get("security") == [{"HTTPBearer": []}]
