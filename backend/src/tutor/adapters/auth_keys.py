"""Neon Auth's public keys (JWKS), fetched over HTTP and kept in memory (spec 011)."""

import logging
import threading
from collections.abc import Callable
from typing import Any, Protocol, cast

import httpx2
import jwt

logger = logging.getLogger(__name__)

MAX_AGE_SECONDS = 60 * 60  # refresh after 1 hour
REFETCH_LIMIT_SECONDS = 60  # a fetch is attempted at most this often (unknown kid or outage)
FIRST_FETCH_RETRY_SECONDS = 10  # with nothing cached yet, retry sooner: sign-in is down until then


class KeySourceError(Exception):
    """Raised when the JWKS endpoint cannot be reached or returns invalid data."""


class KeysUnavailable(Exception):
    """Raised when the JWKS endpoint cannot be reached and no keys are cached: the answer is 503."""


class KeySource(Protocol):
    """A source of public keys, e.g. Neon Auth's JWKS endpoint."""

    # Any: a JWKS is free-form JSON. KeySetCache reads only the "keys" list from it.
    def fetch(self) -> dict[str, Any]: ...


class HttpKeySource:
    """Fetches the JWKS from Neon Auth's JWKS endpoint over HTTP."""

    def __init__(self, neon_auth_url: str) -> None:
        self._url = f"{neon_auth_url.rstrip('/')}/.well-known/jwks.json"

    def fetch(self) -> dict[str, Any]:
        """GET the JWKS. Any network, HTTP or JSON problem becomes KeySourceError."""
        try:
            response = httpx2.get(self._url, timeout=5)
            response.raise_for_status()
            data: Any = response.json()  # Any: unchecked JSON until the test below
        except (httpx2.HTTPError, ValueError) as error:
            raise KeySourceError(f"Failed to fetch JWKS from {self._url}: {error}") from error
        if not isinstance(data, dict):
            raise KeySourceError(f"JWKS endpoint {self._url} did not return a JSON object")
        # cast: isinstance made it a dict, but cannot know its key and value types.
        jwks = cast(dict[str, Any], data)
        if not isinstance(jwks.get("keys"), list):
            raise KeySourceError(f"JWKS endpoint {self._url} returned no list of keys")
        return jwks


class KeySetCache:
    """Caches the JWKS in memory, refreshing it from the source at most once per hour.

    Why not PyJWT's PyJWKClient: spec 011 wants stale keys kept during an outage, a 503 only
    when nothing was ever fetched, and at most one refetch a minute for unknown kids.
    """

    def __init__(self, source: KeySource, clock: Callable[[], float]) -> None:
        self._source = source
        self._clock = clock
        self._keys: dict[str, jwt.PyJWK] | None = None  # None = nothing fetched yet
        self._fetched_at: float = 0.0  # time of the last successful fetch
        self._attempted_at: float = 0.0  # time of the last fetch attempt, successful or not
        self._lock = threading.Lock()  # FastAPI runs sync dependencies in a thread pool

    def key_for(self, kid: str | None) -> jwt.PyJWK | None:
        """The key for this kid, or None if unknown. Raises KeysUnavailable if none are cached."""
        with self._lock:
            # Rule 1: nothing cached yet. Without any key we cannot judge a token: 503. After a
            # failed try, wait a little before the next, so requests get the 503 at once instead
            # of queuing on the lock behind fetches that time out (spec 011).
            if self._keys is None and not self._try_first_fetch():
                raise KeysUnavailable
            # Rule 2: older than an hour. On failure _refresh keeps the old keys, so a Neon
            # outage does not sign everyone out (spec 011).
            if self._is_stale() and self._may_attempt(REFETCH_LIMIT_SECONDS):
                self._refresh()
            # Rule 3: known kid.
            key = self._lookup(kid)
            if key is not None:
                return key
            # Rule 4: unknown kid, maybe a key Neon just published. Throttled, so a stream of
            # made-up kids cannot make us hammer Neon (spec 011 edge case).
            if self._may_attempt(REFETCH_LIMIT_SECONDS) and self._refresh():
                return self._lookup(kid)
            # Rule 5: still unknown.
            return None

    def _lookup(self, kid: str | None) -> jwt.PyJWK | None:
        """The cached key for kid, or None. A token without a kid never matches."""
        if self._keys is None or kid is None:
            return None
        return self._keys.get(kid)

    def _try_first_fetch(self) -> bool:
        """Fetch if the last failed try was long enough ago. True if keys are now cached."""
        return self._may_attempt(FIRST_FETCH_RETRY_SECONDS) and self._refresh()

    def _is_stale(self) -> bool:
        return self._clock() - self._fetched_at > MAX_AGE_SECONDS

    def _may_attempt(self, limit_seconds: float) -> bool:
        return self._clock() - self._attempted_at > limit_seconds

    def _refresh(self) -> bool:
        """Fetch the set once. True if it worked; on failure keep the old keys and log."""
        self._attempted_at = self._clock()
        try:
            data = self._source.fetch()
        except KeySourceError as error:
            logger.warning("Could not refresh the JWKS, keeping the cached keys: %s", error)
            return False
        keys: dict[str, jwt.PyJWK] = {}
        for entry in data.get("keys", []):
            if not isinstance(entry, dict):
                # PyJWK.from_dict fails with AttributeError, not PyJWTError, on a non-object.
                logger.warning("Skipping a JWKS entry that is not a JSON object")
                continue
            try:
                key = jwt.PyJWK.from_dict(cast(dict[str, Any], entry))
            except jwt.PyJWTError as error:
                # One key PyJWT cannot read must not throw away the others.
                logger.warning("Skipping a JWKS entry PyJWT cannot read: %s", error)
                continue
            if key.key_id is not None:
                keys[key.key_id] = key
        self._keys = keys
        self._fetched_at = self._clock()
        return True
