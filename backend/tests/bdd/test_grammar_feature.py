"""Step definitions for features/006-grammar-topics.feature (the grammar topics API contract).

The endpoint is a stub, so a valid request answers 501 until the owner writes the logic.
The steps run against the made-up registry in tests/conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

import re

import httpx2
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when

scenarios("006-grammar-topics.feature")

# A code that is not in the registry. Not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"

# None means the parameter is left out of the request.
LANGUAGES: dict[str, str | None] = {
    "a supported language": "xx",
    "an unsupported language": UNSUPPORTED_LANGUAGE,
    "a 17-character language": "x" * 17,
    "no language at all": None,
}

LEVELS: dict[str, str | None] = {
    "one of its levels": "L1",
    # Part of the made-up level system, but not offered by the made-up language.
    "a level it does not have": "L2",
    "a 17-character level": "L" * 17,
    "any level (ignored)": "L1",
    "no level at all": None,
}


# Both phrase sets contain " at ", so the step names the phrases it accepts instead of
# splitting on the first " at ".
LIST_TOPICS_STEP = (
    "a client lists grammar topics in "
    f"(?P<language>{'|'.join(map(re.escape, LANGUAGES))}) "
    f"at (?P<level>{'|'.join(map(re.escape, LEVELS))})"
)


@when(
    parsers.re(LIST_TOPICS_STEP),
    target_fixture="response",
)
def list_topics(fake_registry_client: TestClient, language: str, level: str) -> httpx2.Response:
    params = {"language": LANGUAGES[language], "level": LEVELS[level]}
    sent = {name: value for name, value in params.items() if value is not None}
    return fake_registry_client.get("/grammar/topics", params=sent)


@then(parsers.parse("the API answers {status:d}"))
def check_status(response: httpx2.Response, status: int) -> None:
    assert response.status_code == status
