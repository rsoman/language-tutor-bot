"""Neon Auth's public keys (JWKS), fetched over HTTP and kept in memory (spec 011)."""

import logging
import threading
from typing import Any, Protocol

import httpx
import jwt

logger = logging.getLogger(__name__)

MAX_AGE_SECONDS = 60 * 60  # refresh after 1 hour
REFETCH_LIMIT_SECONDS = 60  # an unknown kid may trigger a fetch at most this often


class KeySourceError(Exception):
    """Raised when the JWKS endpoint cannot be reached or returns invalid data."""


class KeysUnavailableError(Exception):
    """Raised when the JWKS endpoint cannot be reached and no keys are cached."""


class KeySource(Protocol):
    """A source of public keys, e.g. Neon Auth's JWKS endpoint."""

    def fetch(self) -> dict[str, Any]: ...


class HttpKeySource:
    """Fetches the JWKS from Neon Auth's JWKS endpoint over HTTP."""

    def __init__(self, neon_auth_url: str) -> None:
        self._url = f"{neon_auth_url.rstrip('/')}/.well-known/jwks.json"

    def fetch(self) -> dict[str, Any]:
        # TODO 1: GET self._url with httpx (timeout=5), raise_for_status(), return .json().
        # TODO 2: turn httpx.HTTPError and ValueError (bad JSON) into KeySourceError.
        try:
            response = httpx.get(self._url, timeout=5)
            response.raise_for_status()
            data = response.json()
            if "keys" not in data or not isinstance(data["keys"], list):
                raise KeySourceError(f"JWKS endpoint returned invalid data: {data}")
            return data
        except (httpx.RequestError, httpx.HTTPStatusError, ValueError) as e:
            raise KeySourceError(f"Failed to fetch JWKS from {self._url}: {e}") from e


class KeySetCache:
    """Caches the JWKS in memory, refreshing it from the source at most once per hour."""

    def __init__(self, source: KeySource, clock: Any) -> None:
        self._source = source
        self._clock = clock
        self._keys: dict[str, jwt.PyJWK] | None = None
        self._fetched_at: float = 0.0  # time of the last successful fetch
        self._attempted_at: float = 0.0  # time of the last fetch attempt, successful or not
        self._lock = threading.Lock()  # to make fetches thread-safe

    def key_for(self, kid: str | None) -> jwt.PyJWK | None:
        """The key for this kid, or None if unknown. Raises KeysUnavailable (see the plan)."""
        with self._lock:
            if self._keys is None:
                self._refresh()
            # Cache older than MAX_AGE_SECONDS: _refresh(). If it fails, keep the old keys
            if self._keys is not None and self._clock() - self._fetched_at > MAX_AGE_SECONDS:
                self._refresh()
        # kid in the cache: return that key.
        if self._keys is not None and kid in self._keys:
            return self._keys[kid]
        # kid unknown, and the last attempt was more than REFETCH_LIMIT_SECONDS ago: _refresh()
        # and look again.
        if self._keys is not None and self._clock() - self._attempted_at > REFETCH_LIMIT_SECONDS:
            self._refresh()
            if self._keys is not None and kid in self._keys:
                return self._keys[kid]
        # Still unknown: return None.
        return None

    def _refresh(self) -> bool:
        """Fetch the set once. True if it worked; on failure keep the old keys and log."""
        # TODO: set self._attempted_at; call self._source.fetch(); build {kid: jwt.PyJWK(entry)};
        # skip entries PyJWT cannot read; set self._keys and self._fetched_at.
        self._attempted_at = self._clock()
        try:
            data = self._source.fetch()
            keys = {}
            for entry in data.get("keys", []):
                try:
                    key = jwt.PyJWK.from_dict(entry)
                    keys[key.key_id] = key
                except Exception as e:
                    logger.warning(f"Skipping invalid JWK entry: {entry} ({e})")
            self._keys = keys
            self._fetched_at = self._clock()
        except Exception as e:
            logger.error(f"Failed to refresh JWKS: {e}")
        return True
