"""Request models for the conversation API (spec 003, API contract).

Claude-generated boilerplate. The response models are the tutor's LLM output (the opening and
reply messages and the feedback cards), so the owner writes them, here, together with the
conversation logic. Their contract is described in specs/003-conversation-chat.md.
"""

from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from tutor.languages import LANGUAGES


class ConversationIn(BaseModel):
    """Starts a conversation in one language at one of its levels."""

    language: str = Field(description="Language code from GET /languages, e.g. 'xx'")
    level: str = Field(description="One of that language's levels")

    @model_validator(mode="after")
    def check_language_and_level(self) -> Self:
        profile = LANGUAGES.get(self.language)
        if profile is None:
            raise ValueError(f"Unsupported language {self.language!r}")
        if self.level not in profile.levels:
            raise ValueError(f"Level {self.level!r} is not offered for {self.language!r}")
        return self


class TurnIn(BaseModel):
    """The learner's message in one turn of a conversation."""

    # Surrounding spaces are stripped before the length check, so a message of only
    # spaces is empty (422) and 500 characters with spaces around them still fit (spec 003).
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
