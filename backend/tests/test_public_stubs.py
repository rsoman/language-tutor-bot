"""ADR 0005 guard: public endpoints are either a known non-stub or a 501 stub on the allowlist.

A stub that gets real logic answers something other than 501, which fails here until it leaves
the allowlist and gets auth (security.md). Runs against the made-up registry in conftest.py.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tutor.main import create_app
from tutor.public_stubs import PUBLIC_STUBS, PublicStub

# Public routes that are not stubs. ADR 0005 leaves them to the auth spec.
NOT_STUBS = {("GET", "/health"), ("GET", "/languages")}

# Valid input for each stub, so the guard reaches the 501 and not a 422.
# A new stub needs an entry here too; the guard fails without one.
VALID_REQUESTS: dict[tuple[str, str], dict[str, Any]] = {
    ("POST", "/conversations"): {
        "url": "/conversations",
        "json": {"language": "xx", "level": "L1"},
    },
    ("POST", "/conversations/{conversation_id}/turns"): {
        "url": "/conversations/3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90/turns",
        "json": {"message": "Hello"},
    },
    ("GET", "/words/lookup"): {
        "url": "/words/lookup",
        "params": {"language": "xx", "level": "L1", "query": "word"},
    },
    ("GET", "/scenarios"): {
        "url": "/scenarios",
        "params": {"language": "xx", "level": "L1"},
    },
    ("GET", "/grammar/topics"): {
        "url": "/grammar/topics",
        "params": {"language": "xx", "level": "L1"},
    },
}


def _app_routes() -> set[tuple[str, str]]:
    """Every API route as (method, path), read from the OpenAPI schema the app publishes."""
    routes: set[tuple[str, str]] = set()
    paths: dict[str, dict[str, Any]] = create_app().openapi()["paths"]
    for path, operations in paths.items():
        for method in operations:
            routes.add((method.upper(), path))
    return routes


def test_every_route_is_a_known_public_route_or_a_listed_stub() -> None:
    listed = {(stub.method, stub.path) for stub in PUBLIC_STUBS}
    unlisted = _app_routes() - listed - NOT_STUBS
    assert unlisted == set(), "Add these to PUBLIC_STUBS (ADR 0005) or give them auth"


def test_every_listed_stub_exists_in_the_app() -> None:
    listed = {(stub.method, stub.path) for stub in PUBLIC_STUBS}
    assert listed - _app_routes() == set()


@pytest.mark.parametrize("stub", PUBLIC_STUBS, ids=lambda stub: f"{stub.method} {stub.path}")
def test_every_listed_stub_answers_501_to_valid_input(
    fake_registry_client: TestClient, stub: PublicStub
) -> None:
    request = VALID_REQUESTS[(stub.method, stub.path)]
    response = fake_registry_client.request(
        stub.method, request["url"], params=request.get("params"), json=request.get("json")
    )
    assert response.status_code == 501, f"{stub.spec}: real logic needs auth first (ADR 0005)"
