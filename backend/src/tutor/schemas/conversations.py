"""Request models for the conversation API (spec 003, API contract).

Claude-generated boilerplate. The response models are the tutor's LLM output (the opening and
reply messages and the feedback cards), so the owner writes them, here, together with the
conversation logic. Their contract is described in specs/003-conversation-chat.md.
"""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class ConversationIn(BaseModel):
    """Starts a conversation in one language at one of its levels."""

    # Plain data: the router checks the pair against the injected language registry
    # (tutor.languages.check_language_choice), so tests can use a made-up one.

    # 16 characters fit codes from any level system, not only CEFR's two (spec 003, security.md).
    language: str = Field(max_length=16, description="Language code from GET /languages, e.g. 'xx'")
    level: str = Field(max_length=16, description="One of that language's levels")
    # 1 to 64 characters when given (spec 005); None is a free conversation.
    scenario_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="A scenario id from GET /scenarios; none for free conversation",
    )


class TurnIn(BaseModel):
    """The learner's message in one turn of a conversation."""

    # Surrounding spaces are stripped before the length check, so a message of only
    # spaces is empty (422) and 500 characters with spaces around them still fit (spec 003).
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
