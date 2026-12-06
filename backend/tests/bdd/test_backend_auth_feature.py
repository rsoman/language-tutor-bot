"""Step definitions for features/011-backend-auth.feature (checking Neon Auth tokens).

The app runs with the real token verifier and key cache, on a fake key set and a fake clock
(tests/auth_fakes.py), so no step touches the network or the real clock. Requests that need
input use the made-up language from tests/conftest.py (root CLAUDE.md rule 7).
"""

from dataclasses import dataclass, field
from typing import Any

import httpx2
import jwt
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
    with_changed_payload,
)
from conftest import EXAMPLISH
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from tutor.adapters.auth_keys import KeySetCache
from tutor.adapters.auth_tokens import NeonTokenVerifier
from tutor.languages import get_language_registry
from tutor.main import create_app
from tutor.routers.auth import get_token_verifier

scenarios("011-backend-auth.feature")

CONVERSATION_ID = "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90"
# Not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"

# Valid input for each protected stub, so a signed-in call reaches the 501 and not a 422.
VALID_REQUESTS: dict[str, dict[str, Any]] = {
    "GET /me": {"method": "GET", "url": "/me"},
    "POST /conversations": {
        "method": "POST",
        "url": "/conversations",
        "json": {"language": "xx", "level": "L1"},
    },
    "POST /conversations/{conversation_id}/turns": {
        "method": "POST",
        "url": f"/conversations/{CONVERSATION_ID}/turns",
        "json": {"message": "Hello"},
    },
    "GET /words/lookup": {
        "method": "GET",
        "url": "/words/lookup",
        "params": {"language": "xx", "level": "L1", "query": "word"},
    },
    "GET /scenarios": {
        "method": "GET",
        "url": "/scenarios",
        "params": {"language": "xx", "level": "L1"},
    },
    "GET /grammar/topics": {
        "method": "GET",
        "url": "/grammar/topics",
        "params": {"language": "xx", "level": "L1"},
    },
    "GET /health": {"method": "GET", "url": "/health"},
    "GET /languages": {"method": "GET", "url": "/languages"},
}


@dataclass
class AuthWorld:
    """One scenario's fake auth service, its app, and what the learner sends."""

    clock: FakeClock
    ring: KeyRing
    source: FakeKeySource
    app: FastAPI
    client: TestClient
    headers: dict[str, str] = field(default_factory=dict)
    responses: list[httpx2.Response] = field(default_factory=list)
    fetches_before: int = 0

    @property
    def response(self) -> httpx2.Response:
        return self.responses[-1]

    def bearer(self, token: str) -> None:
        self.headers = {"Authorization": f"Bearer {token}"}

    def valid_token(self, kid: str = "key-1", **changes: Any) -> str:
        return sign(self.ring, kid, valid_claims(self.clock, **changes))

    def call(self, route: str, **extra: Any) -> httpx2.Response:
        request = {**VALID_REQUESTS[route], **extra}
        method = request.pop("method")
        response = self.client.request(method, headers=self.headers, **request)
        self.responses.append(response)
        return response

    def cache_keys(self) -> None:
        """One signed-in call, so the backend fetches and caches the key set."""
        response = self.client.get("/me", headers={"Authorization": f"Bearer {self.valid_token()}"})
        assert response.status_code == 200, "could not cache the keys"


@pytest.fixture
def world() -> AuthWorld:
    clock = FakeClock()
    ring = KeyRing()
    source = FakeKeySource(ring=ring)
    verifier = NeonTokenVerifier(
        keys=KeySetCache(source=source, clock=clock), origin=ORIGIN, clock=clock
    )
    app = create_app()
    app.dependency_overrides[get_token_verifier] = lambda: verifier
    app.dependency_overrides[get_language_registry] = lambda: {"xx": EXAMPLISH}
    return AuthWorld(clock=clock, ring=ring, source=source, app=app, client=TestClient(app))


# --- Given: the auth service -----------------------------------------------


@given(parsers.parse('the auth service publishes the key "{kid}"'))
def publishes_key(world: AuthWorld, kid: str) -> None:
    world.source.published.append(kid)


@given(
    parsers.parse(
        'the auth service also publishes the key "{kid}" after the backend cached its keys'
    )
)
def publishes_key_later(world: AuthWorld, kid: str) -> None:
    world.cache_keys()
    # Later, past the 60-second limit on refetching for an unknown key.
    world.clock.advance(120)
    world.source.published.append(kid)


@given(parsers.parse('the auth service no longer publishes the key "{kid}"'))
def stops_publishing_key(world: AuthWorld, kid: str) -> None:
    # The private key stays in the ring, so the learner's token can still be signed with it.
    world.source.published.remove(kid)


@given("the auth service cannot be reached")
def service_down(world: AuthWorld) -> None:
    world.source.reachable = False


@given("the backend has no cached keys")
def no_cached_keys(world: AuthWorld) -> None:
    assert world.source.fetch_count == 0


@given("the backend has cached its keys")
def keys_cached(world: AuthWorld) -> None:
    world.cache_keys()


@given("the backend cached its keys more than an hour ago")
def keys_cached_long_ago(world: AuthWorld) -> None:
    world.cache_keys()
    world.clock.advance(60 * 60 + 1)


@given("the app has a route that is not on the public list")
def unlisted_route(world: AuthWorld) -> None:
    @world.app.get("/test-only/unlisted")
    def unlisted() -> dict[str, str]:
        return {"reached": "yes"}


# --- Given: the learner's token --------------------------------------------


@given("the learner has no token")
def no_token(world: AuthWorld) -> None:
    world.headers = {}


@given("the learner has a valid token")
def has_valid_token(world: AuthWorld) -> None:
    world.bearer(world.valid_token())


@given("the learner has a valid token without an email")
def has_token_without_email(world: AuthWorld) -> None:
    world.bearer(world.valid_token(email=None))


@given("the learner has a valid token whose audience is a list that includes the service")
def has_token_with_audience_list(world: AuthWorld) -> None:
    world.bearer(world.valid_token(aud=[OTHER_ORIGIN, ORIGIN]))


@given(parsers.parse('the learner has a valid token signed with "{kid}"'))
def has_token_signed_with(world: AuthWorld, kid: str) -> None:
    world.bearer(world.valid_token(kid=kid))


@given("the learner has a token signed with a key the backend has not cached")
def has_token_with_uncached_key(world: AuthWorld) -> None:
    # Past the 60-second limit, so the backend tries to fetch again (and that fetch fails).
    world.clock.advance(120)
    world.bearer(world.valid_token(kid="key-new"))


@given(parsers.parse("the learner has a valid token that expired {seconds:d} seconds ago"))
def has_token_expired_seconds_ago(world: AuthWorld, seconds: int) -> None:
    now = int(world.clock.now)
    world.bearer(world.valid_token(iat=now - 600 - seconds, exp=now - seconds))


@given("the learner has a valid token that becomes valid in 5 minutes")
def has_token_not_valid_yet(world: AuthWorld) -> None:
    now = int(world.clock.now)
    world.bearer(world.valid_token(nbf=now + 300, exp=now + 900))


def _bad_token(world: AuthWorld, problem: str) -> str:
    now = int(world.clock.now)
    claims = valid_claims(world.clock)
    if problem == "expired a minute ago":
        return world.valid_token(iat=now - 660, exp=now - 60)
    if problem == "was issued by another auth service":
        return world.valid_token(iss=OTHER_ORIGIN)
    if problem == "is meant for another audience":
        return world.valid_token(aud=OTHER_ORIGIN)
    if problem == "is meant for a list of other audiences":
        return world.valid_token(aud=[OTHER_ORIGIN, "https://third.example.test"])
    if problem == "is signed with a key the service never published":
        return _sign_as_key_1_with_other_key(world)
    if problem == "has a changed payload after signing":
        return with_changed_payload(world.valid_token(), sub="user-2")
    if problem == 'uses algorithm "none"':
        return unsigned_token("key-1", claims)
    if problem == 'uses algorithm "HS256" with the public key as secret':
        return hs256_token_with_public_key(world.ring, "key-1", claims)
    if problem == "has no subject":
        return world.valid_token(sub=None)
    if problem == "is not a JWT at all":
        return "not-a-jwt"
    raise ValueError(f"Unknown token problem {problem!r}")


def _sign_as_key_1_with_other_key(world: AuthWorld) -> str:
    """Claims to be key-1, but is signed with a key the service never published."""
    forged = KeyRing()
    return jwt.encode(
        valid_claims(world.clock),
        forged.private_key("key-1"),
        algorithm="EdDSA",
        headers={"kid": "key-1"},
    )


@given(parsers.parse("the learner has a token that {problem}"))
def has_bad_token(world: AuthWorld, problem: str) -> None:
    world.bearer(_bad_token(world, problem))


@given(parsers.parse('the learner sends the Authorization header "{header}"'))
def sends_header(world: AuthWorld, header: str) -> None:
    world.headers = {"Authorization": header.replace("<valid>", world.valid_token())}


@given(parsers.parse('the learner sends a valid token with the scheme "{scheme}"'))
def sends_scheme(world: AuthWorld, scheme: str) -> None:
    world.headers = {"Authorization": f"{scheme} {world.valid_token()}"}


# --- When ------------------------------------------------------------------


# A route is a method and a path, e.g. "GET /me". The patterns end at the path, so they do not
# also match the longer steps below.
@when(parsers.re(r"the learner calls (?P<route>(?:GET|POST) \S+) with valid input$"))
def calls_route_with_valid_input(world: AuthWorld, route: str) -> None:
    world.call(route)


@when(parsers.re(r"the learner calls (?P<route>(?:GET|POST) \S+)$"))
def calls_route(world: AuthWorld, route: str) -> None:
    world.call(route)


@when("the learner calls GET /me with the token in the query string and no header")
def calls_me_with_query_token(world: AuthWorld) -> None:
    token = world.headers["Authorization"].removeprefix("Bearer ")
    world.headers = {}
    world.call("GET /me", params={"token": token, "access_token": token})


@when("the learner calls GET /me with the token in a cookie and no header")
def calls_me_with_cookie_token(world: AuthWorld) -> None:
    token = world.headers["Authorization"].removeprefix("Bearer ")
    world.headers = {
        "Cookie": (
            f"token={token}; access_token={token}; Authorization=Bearer%20{token}; "
            f"__Secure-neon-auth.session_token={token}"
        )
    }
    world.call("GET /me")


@when("the learner calls POST /conversations with an unsupported language")
def calls_with_unsupported_language(world: AuthWorld) -> None:
    world.call("POST /conversations", json={"language": UNSUPPORTED_LANGUAGE, "level": "L1"})


@when(
    "the learner calls GET /me 5 times with tokens signed by unknown keys within a minute",
)
def calls_with_unknown_keys(world: AuthWorld) -> None:
    # Past the 60-second limit first, so the first unknown key may refetch once.
    world.clock.advance(61)
    world.fetches_before = world.source.fetch_count
    for attempt in range(5):
        world.bearer(world.valid_token(kid=f"unknown-{attempt}"))
        world.call("GET /me")
        world.clock.advance(10)


@when("the learner calls GET /me 5 times within a minute")
def calls_me_five_times(world: AuthWorld) -> None:
    world.fetches_before = world.source.fetch_count
    for _ in range(5):
        world.call("GET /me")
        world.clock.advance(10)


@when("the learner calls GET /me 5 times within 5 seconds")
def calls_me_five_times_quickly(world: AuthWorld) -> None:
    world.fetches_before = world.source.fetch_count
    for _ in range(5):
        world.call("GET /me")
        world.clock.advance(1)


@when("the learner calls it without a token")
def calls_unlisted_without_token(world: AuthWorld) -> None:
    response = world.client.get("/test-only/unlisted")
    world.responses.append(response)


# --- Then ------------------------------------------------------------------


@then(parsers.parse("the response status is {status:d}"))
def response_status(world: AuthWorld, status: int) -> None:
    assert world.response.status_code == status, world.response.text


@then(parsers.parse("every response status is {status:d}"))
def every_response_status(world: AuthWorld, status: int) -> None:
    assert [response.status_code for response in world.responses] == [status] * len(world.responses)


@then(parsers.parse('the response says "{detail}"'))
def response_says(world: AuthWorld, detail: str) -> None:
    assert world.response.json() == {"detail": detail}


@then("the response asks for a Bearer token")
def asks_for_bearer(world: AuthWorld) -> None:
    assert world.response.headers.get("WWW-Authenticate") == "Bearer"


@then(parsers.parse('the response has id "{user_id}" and email "{email}"'))
def response_has_id_and_email(world: AuthWorld, user_id: str, email: str) -> None:
    assert world.response.json() == {"id": user_id, "email": email}


@then(parsers.parse('the response has id "{user_id}" and no email'))
def response_has_id_and_no_email(world: AuthWorld, user_id: str) -> None:
    assert world.response.json() == {"id": user_id, "email": None}


@then("the backend tried to fetch the keys once")
def tried_to_fetch_once(world: AuthWorld) -> None:
    assert world.source.fetch_count - world.fetches_before == 1


@then("the backend fetched the keys again at most once")
def fetched_at_most_once(world: AuthWorld) -> None:
    assert world.source.fetch_count - world.fetches_before <= 1
