"""Response models for the languages the app offers (spec 002, API contract)."""

from pydantic import BaseModel


class LevelOut(BaseModel):
    """One level of a language, with its difficulty rank."""

    code: str
    rank: int  # 1 for the easiest level of the language's level system


class LanguageOut(BaseModel):
    """A language the learner can practise, with its levels easiest first."""

    code: str
    name: str
    native_name: str
    level_system: str
    levels: list[LevelOut]  # easiest first
