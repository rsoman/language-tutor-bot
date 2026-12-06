"""Test doubles for spec 011 (backend auth): a fake Neon Auth key set, a fake clock, and tokens.

No test touches the network or the real clock (spec 011). The fake key source stands in for
Neon's `/.well-known/jwks.json`; the fake clock is what the key cache and the token verifier
read instead of `time.time`.

The code under test is reached through three seams (backend plan, step 0):
- `KeySetCache(source, clock)` in `tutor.adapters.auth_keys`, where `source.fetch()` returns the
  JWKS as a dict or raises `KeySourceError` when the auth service cannot be reached.
- `NeonTokenVerifier(keys, origin, clock)` in `tutor.adapters.auth_tokens`.
- The `get_token_verifier` dependency in `tutor.routers.auth`, which tests override.
"""

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass, field
from typing import Any

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jwt.algorithms import OKPAlgorithm

from tutor.adapters.auth_keys import KeySourceError

# Issuer and audience of every valid token: the origin of the (made-up) Neon Auth URL.
AUTH_URL = "https://auth.example.test/neondb/auth"
ORIGIN = "https://auth.example.test"
OTHER_ORIGIN = "https://other-auth.example.test"

USER_ID = "user-1"
EMAIL = "learner@example.com"

# The fixed time the fake clock starts at (2026-12-01 00:00:00 UTC).
START_TIME = 1_796_083_200.0

# A valid token expires 10 minutes after it is issued (spec 011, Test scenarios).
VALID_FOR_SECONDS = 600


@dataclass
class FakeClock:
    """Seconds since the epoch, moved only by the test."""

    now: float = START_TIME

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class KeyRing:
    """Ed25519 key pairs by key id. Making a key does not publish it."""

    def __init__(self) -> None:
        self._private: dict[str, Ed25519PrivateKey] = {}

    def private_key(self, kid: str) -> Ed25519PrivateKey:
        if kid not in self._private:
            self._private[kid] = Ed25519PrivateKey.generate()
        return self._private[kid]

    def public_jwk(self, kid: str) -> dict[str, Any]:
        """The public key as Neon would publish it in its JWKS."""
        jwk: dict[str, Any] = OKPAlgorithm.to_jwk(self.private_key(kid).public_key(), as_dict=True)
        jwk.update({"kid": kid, "alg": "EdDSA", "use": "sig"})
        return jwk

    def public_pem(self, kid: str) -> bytes:
        return (
            self.private_key(kid)
            .public_key()
            .public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )


@dataclass
class FakeKeySource:
    """Stands in for Neon's JWKS endpoint: publishes some keys, counts fetches, can go down."""

    ring: KeyRing
    published: list[str] = field(default_factory=list)
    reachable: bool = True
    fetch_count: int = 0

    def fetch(self) -> dict[str, Any]:
        self.fetch_count += 1
        if not self.reachable:
            raise KeySourceError("auth service cannot be reached (fake)")
        return {"keys": [self.ring.public_jwk(kid) for kid in self.published]}


def valid_claims(clock: FakeClock, **changes: Any) -> dict[str, Any]:
    """The claims of a valid token at the clock's time. A change set to None drops the claim."""
    now = int(clock.now)
    claims: dict[str, Any] = {
        "iss": ORIGIN,
        "aud": ORIGIN,
        "sub": USER_ID,
        "email": EMAIL,
        "iat": now,
        "exp": now + VALID_FOR_SECONDS,
    }
    for name, value in changes.items():
        if value is None:
            claims.pop(name, None)
        else:
            claims[name] = value
    return claims


def sign(ring: KeyRing, kid: str, claims: dict[str, Any]) -> str:
    """An EdDSA token signed with the key `kid`, as Neon Auth would issue it."""
    return jwt.encode(claims, ring.private_key(kid), algorithm="EdDSA", headers={"kid": kid})


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _segment(value: dict[str, Any]) -> str:
    return _b64(json.dumps(value, separators=(",", ":")).encode())


def unsigned_token(kid: str, claims: dict[str, Any]) -> str:
    """A token with algorithm "none" and an empty signature."""
    return f"{_segment({'alg': 'none', 'typ': 'JWT', 'kid': kid})}.{_segment(claims)}."


def hs256_token_with_public_key(ring: KeyRing, kid: str, claims: dict[str, Any]) -> str:
    """The classic key-confusion attack: HMAC-signed, using the published public key as secret.

    Built by hand because PyJWT refuses to use a public key as an HMAC secret.
    """
    signing_input = f"{_segment({'alg': 'HS256', 'typ': 'JWT', 'kid': kid})}.{_segment(claims)}"
    mac = hmac.new(ring.public_pem(kid), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64(mac)}"


def with_changed_payload(token: str, **changes: Any) -> str:
    """The same header and signature, with a payload changed after signing."""
    header, payload, signature = token.split(".")
    padded = payload + "=" * (-len(payload) % 4)
    claims = json.loads(base64.urlsafe_b64decode(padded))
    claims.update(changes)
    return f"{header}.{_segment(claims)}.{signature}"
