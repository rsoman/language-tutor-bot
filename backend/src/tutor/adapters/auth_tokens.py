"""Checks a Neon Auth token and turns it into a User (spec 011, Token check)."""

import logging
from collections.abc import Callable
from typing import Any, Protocol

import jwt

from tutor.adapters.auth_keys import KeySetCache
from tutor.schemas.auth import User

logger = logging.getLogger(__name__)

ALGORITHM = "EdDSA"  # Neon Auth signs with Ed25519 (spec 011, Decisions)
CLOCK_SKEW_SECONDS = 30


class InvalidToken(Exception):
    """Any reason a token is refused. The client only ever sees 'Not signed in'."""


class TokenVerifier(Protocol):
    """Turns a Bearer token into a User. Raises InvalidToken or KeysUnavailable."""

    def verify(self, token: str) -> User: ...


class NeonTokenVerifier:
    """Checks Neon Auth's EdDSA tokens against the cached key set."""

    def __init__(self, keys: KeySetCache, origin: str, clock: Callable[[], float]) -> None:
        self._keys = keys
        self._origin = origin  # Neon Auth's origin is both the issuer and the audience
        self._clock = clock

    def verify(self, token: str) -> User:
        """The User in a valid token. Raises InvalidToken, or KeysUnavailable from the cache."""
        try:
            claims = self._decode(token)
        except jwt.InvalidTokenError as error:
            # The reason goes to the debug log, never the token itself (security.md, Secrets).
            logger.debug("Token refused: %s", type(error).__name__)
            raise InvalidToken from error
        self._check_times(claims)
        return self._user_from(claims)

    # Any: JWT claims are free-form JSON. _check_times and _user_from check each one we use.
    def _decode(self, token: str) -> dict[str, Any]:
        """Check algorithm, key, signature, issuer and audience. Raises InvalidToken or PyJWT."""
        header = jwt.get_unverified_header(token)
        # Refuse any other algorithm before touching a key. This is what stops the "none" and
        # HS256 key-confusion attacks (spec 011 negative scenarios).
        if header.get("alg") != ALGORITHM:
            raise InvalidToken
        kid = header.get("kid")
        key = self._keys.key_for(kid if isinstance(kid, str) else None)
        if key is None:
            raise InvalidToken
        return jwt.decode(
            token,
            key.key,
            algorithms=[ALGORITHM],
            audience=self._origin,
            issuer=self._origin,
            # PyJWT checks exp and nbf against the real clock; we check them in _check_times
            # with the injected clock, so tests never touch the real one (testing.md).
            options={"verify_exp": False, "verify_nbf": False, "require": ["exp", "sub"]},
        )

    def _check_times(self, claims: dict[str, Any]) -> None:
        """Expired more than 30 s ago, or valid only more than 30 s from now: refused."""
        now = self._clock()
        expires_at = claims["exp"]
        not_before = claims.get("nbf")
        if not is_timestamp(expires_at):
            raise InvalidToken
        if now > expires_at + CLOCK_SKEW_SECONDS:
            raise InvalidToken
        if not_before is None:
            return
        if not is_timestamp(not_before):
            raise InvalidToken
        if now < not_before - CLOCK_SKEW_SECONDS:
            raise InvalidToken

    def _user_from(self, claims: dict[str, Any]) -> User:
        """Subject must be a non-empty string; email is a string or missing."""
        subject = claims["sub"]
        email = claims.get("email")
        if not isinstance(subject, str) or subject == "":
            raise InvalidToken
        if email is not None and not isinstance(email, str):
            raise InvalidToken
        return User(id=subject, email=email)


def is_timestamp(value: object) -> bool:
    """A JWT time is a number of seconds. bool is an int in Python, so it is excluded by name."""
    return isinstance(value, int | float) and not isinstance(value, bool)
