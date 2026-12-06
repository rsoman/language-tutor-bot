"""Step definitions for features/003-conversation-chat.feature (the conversation API contract).

The endpoints are stubs, so a valid request answers 501 until the owner writes the logic.
The steps run against the made-up registry in tests/conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

import httpx2
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when

scenarios("003-conversation-chat.feature")

# A code that is not in the registry. Not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"
# Conversation ids are UUIDs (spec 003).
CONVERSATION_ID = "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90"


def _language(phrase: str) -> str:
    if phrase == "a supported language":
        return "xx"
    if phrase == "an unsupported language":
        return UNSUPPORTED_LANGUAGE
    if phrase == "a 17-character language":
        return "x" * 17
    raise ValueError(f"Unknown language phrase {phrase!r}")


def _level(phrase: str) -> str:
    if phrase == "one of its levels":
        return "L1"
    if phrase == "a level it does not have":
        # Part of the made-up level system, but not offered by the made-up language.
        return "L2"
    if phrase == "a 17-character level":
        return "L" * 17
    if phrase == "any level (ignored)":
        return "L1"
    raise ValueError(f"Unknown level phrase {phrase!r}")


def _message(phrase: str) -> str:
    messages = {
        'the text "Hello"': "Hello",
        "an empty message": "",
        "only spaces": "     ",
        "500 characters": "a" * 500,
        "501 characters": "a" * 501,
        "500 characters with spaces around them": "  " + "a" * 500 + "  ",
    }
    return messages[phrase]


@when(
    parsers.parse("a client starts a conversation in {language} at {level}"),
    target_fixture="response",
)
def start_conversation(
    fake_registry_client: TestClient, language: str, level: str
) -> httpx2.Response:
    body = {"language": _language(language), "level": _level(level)}
    return fake_registry_client.post("/conversations", json=body)


@when(parsers.parse("a client sends a turn with {message}"), target_fixture="response")
def send_turn(fake_registry_client: TestClient, message: str) -> httpx2.Response:
    body = {"message": _message(message)}
    return fake_registry_client.post(f"/conversations/{CONVERSATION_ID}/turns", json=body)


@when(
    parsers.parse('a client sends the text "Hello" to the conversation {conversation_id}'),
    target_fixture="response",
)
def send_turn_to(fake_registry_client: TestClient, conversation_id: str) -> httpx2.Response:
    ids = {"a UUID": CONVERSATION_ID, '"c-1"': "c-1"}
    url = f"/conversations/{ids[conversation_id]}/turns"
    return fake_registry_client.post(url, json={"message": "Hello"})


@then(parsers.parse("the API answers {status:d}"))
def check_status(response: httpx2.Response, status: int) -> None:
    assert response.status_code == status
