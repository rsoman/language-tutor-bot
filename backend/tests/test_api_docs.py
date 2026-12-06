"""Spec 011, Protected by default: FastAPI's API docs exist only in local and test."""

import pytest
from fastapi.testclient import TestClient

from tutor.config import Settings
from tutor.main import create_app

DOCS_PATHS = ["/docs", "/redoc", "/openapi.json"]
URL = "https://auth.example.test/neondb/auth"


@pytest.mark.parametrize("path", DOCS_PATHS)
def test_api_docs_are_not_served_in_prod(path: str) -> None:
    app = create_app(Settings(environment="prod", neon_auth_url=URL))

    assert TestClient(app).get(path).status_code == 404


@pytest.mark.parametrize("path", DOCS_PATHS)
def test_api_docs_are_served_locally(path: str) -> None:
    app = create_app(Settings(environment="local", neon_auth_url=URL))

    assert TestClient(app).get(path).status_code == 200


def test_the_schema_can_still_be_built_in_prod() -> None:
    # The frontend's types are generated from app.openapi() (ADR 0004), not from the URL.
    app = create_app(Settings(environment="prod", neon_auth_url=URL))

    assert "/me" in app.openapi()["paths"]
