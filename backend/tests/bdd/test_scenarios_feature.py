"""Step definitions for features/005-scenario-picker.feature (the scenarios API contract).

The endpoints are stubs, so a valid request answers 501 until the owner writes the logic.
The steps run against the made-up registry in tests/conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

import httpx2
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when

scenarios("005-scenario-picker.feature")

# A code that is not in the registry. Not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"


def _language(phrase: str) -> str:
    languages = {"a supported language": "xx", "an unsupported language": UNSUPPORTED_LANGUAGE}
    return languages[phrase]


def _level(phrase: str) -> str | None:
    levels: dict[str, str | None] = {
        "one of its levels": "L1",
        # Part of the made-up level system, but not offered by the made-up language.
        "a level it does not have": "L2",
        "any level (ignored)": "L1",
        "no level at all": None,
    }
    return levels[phrase]


@when(
    parsers.parse("a client lists scenarios in {language} at {level}"),
    target_fixture="response",
)
def list_scenarios(fake_registry_client: TestClient, language: str, level: str) -> httpx2.Response:
    params = {"language": _language(language)}
    chosen_level = _level(level)
    if chosen_level is not None:
        params["level"] = chosen_level
    return fake_registry_client.get("/scenarios", params=params)


@when(
    parsers.parse(
        "a client starts a conversation in a supported language at one of its levels "
        'with scenario "{scenario_id}"'
    ),
    target_fixture="response",
)
def start_in_scenario(fake_registry_client: TestClient, scenario_id: str) -> httpx2.Response:
    body = {"language": "xx", "level": "L1", "scenario_id": scenario_id}
    return fake_registry_client.post("/conversations", json=body)


@when(
    parsers.parse(
        "a client starts a conversation in a supported language at one of its levels "
        "with a scenario id of {length:d} characters"
    ),
    target_fixture="response",
)
def start_with_id_length(fake_registry_client: TestClient, length: int) -> httpx2.Response:
    body = {"language": "xx", "level": "L1", "scenario_id": "s" * length}
    return fake_registry_client.post("/conversations", json=body)


@then(parsers.parse("the API answers {status:d}"))
def check_status(response: httpx2.Response, status: int) -> None:
    assert response.status_code == status
