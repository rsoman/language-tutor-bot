"""App settings, read from environment variables (prefix TUTOR_) or a .env file."""

from functools import lru_cache
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every field is read from an env var named TUTOR_<FIELD>, e.g. TUTOR_ENVIRONMENT.

    There is deliberately no default target language or level here. Those come from the
    learner (later, the logged-in user's saved choice), not from app config.
    environment falls back to "local" because a wrong value there is harmless.
    """

    model_config = SettingsConfigDict(env_prefix="TUTOR_", env_file=".env", extra="ignore")

    environment: Literal["local", "test", "prod"] = "local"

    neon_auth_url: str | None = None  # TUTOR_NEON_AUTH_URL

    @model_validator(mode="after")
    def require_neon_auth_url(self) -> Self:
        """Runs after the fields are read. Raising here stops the app from starting."""
        if self.environment != "test" and not self.neon_auth_url:
            raise ValueError("TUTOR_NEON_AUTH_URL is required")
        if self.neon_auth_url and not is_usable_auth_url(self.neon_auth_url):
            raise ValueError("TUTOR_NEON_AUTH_URL must be an https URL with a host")
        return self

    @property
    def neon_auth_origin(self) -> str:
        """Scheme, host and port of the Neon Auth URL: the tokens' issuer and audience."""
        url_parts = urlsplit(self.neon_auth_url or "")
        return f"{url_parts.scheme}://{url_parts.netloc}"


# Plain http only for local tools: anywhere else the public keys could be swapped in transit.
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})


def is_usable_auth_url(url: str) -> bool:
    """True for https with a host, or plain http to a local host (spec 011, Configuration)."""
    url_parts = urlsplit(url)
    if not url_parts.hostname:
        return False
    if url_parts.scheme == "https":
        return True
    return url_parts.scheme == "http" and url_parts.hostname in LOCAL_HOSTS


@lru_cache
def get_settings() -> Settings:
    return Settings()
