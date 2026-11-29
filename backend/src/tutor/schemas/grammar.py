"""Request and response models for the grammar topics API (spec 006, API contract).

Claude-generated boilerplate: plain data models. Which topics exist, progress tracking and the
pass mark are hand-written by the owner, together with the endpoint's logic.
"""

from pydantic import BaseModel, Field


class GrammarTopicsQuery(BaseModel):
    """The learner's language and level."""

    # Plain data: the router checks the pair against the injected language registry
    # (tutor.languages.check_language_choice), so tests can use a made-up one.

    language: str = Field(max_length=16, description="Language code from GET /languages, e.g. 'xx'")
    level: str = Field(max_length=16, description="One of that language's levels")


class ScoreOut(BaseModel):
    """A test result, e.g. 8 of 10 correct."""

    correct: int = Field(ge=0)
    total: int = Field(ge=1)


class GrammarTopicOut(BaseModel):
    """One grammar topic and the learner's progress on it."""

    id: str
    title: str = Field(description="Topic name in the learner's own language")
    example: str = Field(description="A short example in the target language")
    times_learned: int = Field(ge=0, description="How often the learner took the lesson")
    best_score: ScoreOut | None = Field(
        default=None, description="Best test result; null until the first test"
    )
    passed: bool = Field(description="Whether the best score reaches the pass mark")
