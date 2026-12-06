"""Step definitions for features/004-word-help.feature (the word lookup API contract).

The endpoint is a stub, so a valid request answers 501 until the owner writes the lookup.
The steps run against the made-up registry in tests/conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

import httpx2
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when

scenarios("004-word-help.feature")

# A code that is not in the registry. Not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"

LANGUAGES = {
    "a supported language": "xx",
    "an unsupported language": UNSUPPORTED_LANGUAGE,
    "a 17-character language": "x" * 17,
}
LEVELS = {
    "one of its levels": "L1",
    # Part of the made-up level system, but not offered by the made-up language.
    "a level it does not have": "L2",
    "any level (ignored)": "L1",
    "a 17-character level": "L" * 17,
}
# None means the request leaves the query parameter out.
QUERIES: dict[str, str | None] = {
    'the word "coffee"': "coffee",
    # The first outline's 501 row reads the same as this step, so its query lands here too.
    '"coffee"': "coffee",
    "an empty query": "",
    "only spaces": "     ",
    "60 characters": "a" * 60,
    "61 characters": "a" * 61,
    "60 characters with spaces around them": "  " + "a" * 60 + "  ",
    "no query at all": None,
}


def _look_up(client: TestClient, language: str, level: str, query: str | None) -> httpx2.Response:
    params = {"language": language, "level": level}
    if query is not None:
        params["query"] = query
    return client.get("/words/lookup", params=params)


@when(
    parsers.parse('a client looks up "coffee" in {language} at {level}'),
    target_fixture="response",
)
def look_up_in(fake_registry_client: TestClient, language: str, level: str) -> httpx2.Response:
    return _look_up(fake_registry_client, LANGUAGES[language], LEVELS[level], "coffee")


@when(
    parsers.parse("a client looks up {query} in a supported language at one of its levels"),
    target_fixture="response",
)
def look_up_query(fake_registry_client: TestClient, query: str) -> httpx2.Response:
    return _look_up(fake_registry_client, "xx", "L1", QUERIES[query])


@then(parsers.parse("the API answers {status:d}"))
def check_status(response: httpx2.Response, status: int) -> None:
    assert response.status_code == status
