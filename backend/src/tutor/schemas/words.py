"""Request model for the word lookup API (spec 004, API contract).

Claude-generated boilerplate. The response model (the word, its features and an example) is the
owner's to write, here, together with the lookup itself. Its contract is described in
specs/004-word-help.md.
"""

from pydantic import BaseModel, Field


class WordLookupIn(BaseModel):
    """Query parameters for a lookup: a word in the learner's own language."""

    # Plain data: the router checks language and level against the injected language registry
    # (tutor.languages.check_language_choice), so tests can use a made-up one.

    language: str = Field(description="Language code from GET /languages, e.g. 'xx'")
    level: str = Field(description="One of that language's levels")
    query: str = Field(min_length=1, max_length=60)
