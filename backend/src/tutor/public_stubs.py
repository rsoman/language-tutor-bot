"""The public allowlist of 501 stub endpoints (ADR 0005).

Every endpoint will require auth (security.md). Until the auth spec lands, an endpoint may be
public only while it answers 501, so the frontend can be built against its contract. Each entry
names the spec whose logic will replace the 501. tests/test_public_stubs.py calls every entry
with valid input and fails if one answers anything but 501: giving a stub real logic means
taking it off this list and adding auth, 401 and 403 tests.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PublicStub:
    """One public stub route: its method, its path as FastAPI declares it, and its spec."""

    method: str
    path: str
    spec: str


PUBLIC_STUBS: tuple[PublicStub, ...] = (
    PublicStub("POST", "/conversations", spec="specs/003-conversation-chat.md"),
    PublicStub(
        "POST", "/conversations/{conversation_id}/turns", spec="specs/003-conversation-chat.md"
    ),
    PublicStub("GET", "/words/lookup", spec="specs/004-word-help.md"),
    PublicStub("GET", "/scenarios", spec="specs/005-scenario-picker.md"),
    PublicStub("GET", "/grammar/topics", spec="specs/006-grammar-topics.md"),
)
