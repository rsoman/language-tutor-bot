"""Shared test fixtures: a made-up language, so tests name no real one (root CLAUDE.md rule 7).

Every test runs in the `test` environment with a made-up Neon Auth URL (spec 011). Nothing
fetches from that URL: tests that check tokens use the fakes in tests/auth_fakes.py.
"""

import os

# Before any app code reads settings (get_settings() is cached).
os.environ.setdefault("TUTOR_ENVIRONMENT", "test")
os.environ.setdefault("TUTOR_NEON_AUTH_URL", "https://auth.example.test/neondb/auth")

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tutor.languages import LanguageProfile, LevelSystem, get_language_registry
from tutor.main import create_app

SCALE = LevelSystem(name="TestScale", levels=("L1", "L2", "L3"))
# Offers L1 and L3 only, so L2 is a level of the system that this language does not have.
EXAMPLISH = LanguageProfile(
    code="xx", name="Examplish", native_name="Exemplar", level_system=SCALE, levels=("L1", "L3")
)

# The token the signed-in test client sends. The fake verifier below accepts only this one.
TEST_TOKEN = "test-token"  # noqa: S105 (not a secret: a placeholder the fake verifier knows)


def sign_in_for_tests(app: FastAPI) -> dict[str, str]:
    """Make `app` accept TEST_TOKEN as learner@example.com; return the header to send.

    For tests of other features, which need a signed-in learner but are not about tokens.
    Spec 011's own tests use the real verifier with fake keys instead (tests/auth_fakes.py).

    Until the auth module exists (backend plan, steps 3 to 6), this does nothing and the routes
    are still public. Remove the ImportError fallback once step 8 is done.
    """
    try:
        from tutor.adapters.auth_tokens import InvalidToken
        from tutor.routers.auth import get_token_verifier
        from tutor.schemas.auth import User
    except ImportError:
        return {}

    class TestTokenVerifier:
        def verify(self, token: str) -> User:
            if token != TEST_TOKEN:
                raise InvalidToken
            return User(id="user-1", email="learner@example.com")

    app.dependency_overrides[get_token_verifier] = TestTokenVerifier
    return {"Authorization": f"Bearer {TEST_TOKEN}"}


@pytest.fixture
def fake_registry_client() -> TestClient:
    """A signed-in client whose app offers only the made-up EXAMPLISH."""
    app = create_app()
    app.dependency_overrides[get_language_registry] = lambda: {"xx": EXAMPLISH}
    headers = sign_in_for_tests(app)
    return TestClient(app, headers=headers)
