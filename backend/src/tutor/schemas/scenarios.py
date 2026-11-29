"""Request and response models for the scenarios API (spec 005, API contract).

Claude-generated boilerplate: plain data models. Scenario content, recommendations and progress
are hand-written by the owner, together with the endpoint's logic.
"""

from pydantic import BaseModel, Field

from tutor.schemas.language_level import LanguageLevelIn


class ScenariosQuery(LanguageLevelIn):
    """The learner's language and level. The answer also holds stretch scenarios."""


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
