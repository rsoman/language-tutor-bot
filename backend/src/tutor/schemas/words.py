"""Request model for the word lookup API (spec 004, API contract).

Claude-generated boilerplate. The response model (the word, its features and an example) is the
owner's to write, here, together with the lookup itself. Its contract is described in
specs/004-word-help.md.
"""

from pydantic import Field

from tutor.schemas.language_level import LanguageLevelIn


class WordLookupIn(LanguageLevelIn):
    """Query parameters for a lookup: a word in the learner's own language."""

    query: str = Field(min_length=1, max_length=60)
