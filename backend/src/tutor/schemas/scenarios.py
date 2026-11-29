"""Request and response models for the scenarios API (spec 005, API contract).

Claude-generated boilerplate: plain data models. Scenario content, recommendations and progress
are hand-written by the owner, together with the endpoint's logic.
"""

from pydantic import BaseModel, Field


class ScenariosQuery(BaseModel):
    """The learner's language and level. The answer also holds stretch scenarios."""

    # Plain data: the router checks the pair against the injected language registry
    # (tutor.languages.check_language_choice), so tests can use a made-up one.

    language: str = Field(max_length=16, description="Language code from GET /languages, e.g. 'xx'")
    level: str = Field(max_length=16, description="One of that language's levels")


class ScenarioOut(BaseModel):
    """One scenario. The client groups the flat list into sections."""

    id: str
    title: str = Field(description="Title in the learner's own language")
    native_title: str = Field(description="Title in the target language")
    topics: str = Field(description="What the scenario practises, one short line")
    level: str = Field(description="One of the language's levels")
    recommended: bool
    done: bool
    last_result: str | None = Field(default=None, description="e.g. 'Last time: 2 corrections'")
