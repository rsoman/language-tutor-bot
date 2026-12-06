from pathlib import Path

import pytest
from pydantic import ValidationError

from tutor.config import Settings


@pytest.fixture(autouse=True)
def no_dotenv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # Run from an empty folder so a developer's local backend/.env can't affect these tests.
    monkeypatch.chdir(tmp_path)


def test_settings_read_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "prod")
    assert Settings().environment == "prod"


def test_environment_falls_back_to_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUTOR_ENVIRONMENT", raising=False)
    assert Settings().environment == "local"


def test_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "staging")
    with pytest.raises(ValidationError):
        Settings()


def test_settings_have_no_default_language_or_level() -> None:
    # The target language and level come from the learner (later: their saved choice),
    # never from app config. See docs/adr/0001-language-agnostic-core.md.
    fields = Settings.model_fields
    assert "default_language" not in fields
    assert "default_level" not in fields


# --- Spec 011: the Neon Auth URL ---------------------------------------------


@pytest.mark.parametrize("environment", ["local", "prod"])
def test_settings_refuse_to_start_without_the_neon_auth_url(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", environment)
    monkeypatch.delenv("TUTOR_NEON_AUTH_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings()


def test_the_test_environment_needs_no_neon_auth_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "test")
    monkeypatch.delenv("TUTOR_NEON_AUTH_URL", raising=False)
    assert Settings().neon_auth_url is None


@pytest.mark.parametrize(
    ("url", "origin"),
    [
        (
            "https://ep-example.neonauth.c-5.ap-southeast-1.aws.neon.tech/neondb/auth",
            "https://ep-example.neonauth.c-5.ap-southeast-1.aws.neon.tech",
        ),
        ("https://auth.example.test/neondb/auth/", "https://auth.example.test"),
        ("http://localhost:3000/auth", "http://localhost:3000"),
    ],
)
def test_issuer_and_audience_are_the_origin_of_the_neon_auth_url(
    monkeypatch: pytest.MonkeyPatch, url: str, origin: str
) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "prod")
    monkeypatch.setenv("TUTOR_NEON_AUTH_URL", url)
    assert Settings().neon_auth_origin == origin


@pytest.mark.parametrize(
    "url",
    [
        "not a url",
        "auth.example.test/neondb/auth",
        "ftp://auth.example.test/neondb/auth",
        "https://",
        "http://auth.example.test/neondb/auth",
    ],
)
def test_settings_refuse_to_start_with_an_unusable_neon_auth_url(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    # Spec 011, Configuration: https with a host; plain http only for local tools.
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "prod")
    monkeypatch.setenv("TUTOR_NEON_AUTH_URL", url)
    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize("url", ["http://localhost:3000/auth", "http://127.0.0.1:3000/auth"])
def test_plain_http_is_accepted_for_local_tools(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    monkeypatch.setenv("TUTOR_ENVIRONMENT", "local")
    monkeypatch.setenv("TUTOR_NEON_AUTH_URL", url)
    assert Settings().neon_auth_url == url
