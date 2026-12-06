"""Spec 011: every failed token check gets the same 401, which never repeats the token.

The feature file checks the status for each reason. These tests check the whole answer (body and
headers), so a caller cannot tell which check failed, and the token never comes back.
"""

import pytest
from auth_fakes import (
    ORIGIN,
    OTHER_ORIGIN,
    FakeClock,
    FakeKeySource,
    KeyRing,
    hs256_token_with_public_key,
    sign,
    unsigned_token,
    valid_claims,
)
from fastapi.testclient import TestClient

from tutor.adapters.auth_keys import KeySetCache
from tutor.adapters.auth_tokens import NeonTokenVerifier
from tutor.main import create_app
from tutor.routers.auth import get_token_verifier


def _client(source: FakeKeySource, clock: FakeClock) -> TestClient:
    verifier = NeonTokenVerifier(
        keys=KeySetCache(source=source, clock=clock), origin=ORIGIN, clock=clock
    )
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: verifier
    return TestClient(app)


def _bad_tokens(ring: KeyRing, clock: FakeClock) -> dict[str, str]:
    now = int(clock.now)
    claims = valid_claims(clock)
    return {
        "expired": sign(ring, "key-1", valid_claims(clock, iat=now - 660, exp=now - 60)),
        "other issuer": sign(ring, "key-1", valid_claims(clock, iss=OTHER_ORIGIN)),
        "other audience": sign(ring, "key-1", valid_claims(clock, aud=OTHER_ORIGIN)),
        "unknown key": sign(ring, "key-unknown", claims),
        "alg none": unsigned_token("key-1", claims),
        "alg HS256": hs256_token_with_public_key(ring, "key-1", claims),
        "no subject": sign(ring, "key-1", valid_claims(clock, sub=None)),
        "not a JWT": "not-a-jwt",
        # bool is an int in Python, so a bare isinstance(x, int) check would let these through.
        "expiry is true": sign(ring, "key-1", valid_claims(clock, exp=True)),
        "not-before is true": sign(ring, "key-1", valid_claims(clock, nbf=True)),
    }


REASONS = [
    "expired",
    "other issuer",
    "other audience",
    "unknown key",
    "alg none",
    "alg HS256",
    "no subject",
    "not a JWT",
    "expiry is true",
    "not-before is true",
]


@pytest.mark.parametrize("reason", REASONS)
def test_a_bad_token_gets_the_same_401_without_the_token(reason: str) -> None:
    clock = FakeClock()
    ring = KeyRing()
    client = _client(FakeKeySource(ring=ring, published=["key-1"]), clock)
    token = _bad_tokens(ring, clock)[reason]

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Not signed in"}
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert token not in response.text
    assert all(token not in value for value in response.headers.values())


def test_no_token_gets_the_same_401() -> None:
    clock = FakeClock()
    client = _client(FakeKeySource(ring=KeyRing(), published=["key-1"]), clock)

    response = client.get("/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not signed in"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_keys_unavailable_gets_503_without_the_token() -> None:
    clock = FakeClock()
    ring = KeyRing()
    client = _client(FakeKeySource(ring=ring, published=["key-1"], reachable=False), clock)
    token = sign(ring, "key-1", valid_claims(clock))

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Sign-in check unavailable"}
    assert token not in response.text


def test_the_token_check_never_reads_the_real_clock() -> None:
    # A token valid at the fake clock's time but long expired by the real clock still passes,
    # so the verifier takes the time from the clock it is given (spec 011: no real clock).
    clock = FakeClock()
    ring = KeyRing()
    client = _client(FakeKeySource(ring=ring, published=["key-1"]), clock)
    token = sign(ring, "key-1", valid_claims(clock))

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
