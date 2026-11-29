"""Target languages the tutor supports.

Nothing outside this module should hard-code a language. Prompts, corpora and evals
are looked up by `LanguageProfile.code`, so adding a language means adding a profile
here plus its data, not changing orchestration code.

Proficiency levels are also per language: European languages usually use CEFR
(A1 to C2), while others have their own scales (for example JLPT for Japanese or
HSK for Chinese). Each profile names its level system, so no code assumes CEFR.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LevelSystem:
    name: str  # e.g. "CEFR"
    levels: tuple[str, ...]  # all levels, easiest first

    def rank(self, level: str) -> int:
        """The level's difficulty rank: its position in this system, 1 for the easiest."""
        return self.levels.index(level) + 1


CEFR = LevelSystem(name="CEFR", levels=("A1", "A2", "B1", "B2", "C1", "C2"))


@dataclass(frozen=True)
class LanguageProfile:
    code: str  # ISO 639-1, e.g. "de"
    name: str  # English name, e.g. "German"
    native_name: str  # e.g. "Deutsch"
    level_system: LevelSystem
    levels: tuple[str, ...]  # the levels we have content for, a subset of level_system.levels

    def __post_init__(self) -> None:
        unknown = [lvl for lvl in self.levels if lvl not in self.level_system.levels]
        if unknown:
            raise ValueError(
                f"Levels {unknown} are not part of {self.level_system.name} for {self.code!r}"
            )
        if not self.levels:
            raise ValueError(f"{self.code!r} needs at least one level")
        ranks = [self.level_system.rank(level) for level in self.levels]
        # Strictly rising: out of order or repeated levels would break unique ranks (spec 002).
        if ranks != sorted(set(ranks)):
            raise ValueError(
                f"Levels for {self.code!r} must follow {self.level_system.name}, easiest first"
            )


LANGUAGES: dict[str, LanguageProfile] = {
    "de": LanguageProfile(
        code="de", name="German", native_name="Deutsch", level_system=CEFR, levels=("A1",)
    ),
}


def get_language_registry() -> dict[str, LanguageProfile]:
    """The languages the app offers, by code.

    A FastAPI dependency, so tests can swap in a made-up registry with
    `app.dependency_overrides` (architecture.md: wiring through create_app and dependencies).
    It lives here, next to the registry, so every router can use it without importing another
    router.
    """
    return LANGUAGES


def get_language(code: str) -> LanguageProfile:
    try:
        return LANGUAGES[code]
    except KeyError:
        supported = ", ".join(sorted(LANGUAGES))
        raise ValueError(f"Unsupported language {code!r}. Supported: {supported}") from None


class LanguageChoiceError(ValueError):
    """A language or level the registry does not offer. `field` names which one."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


def check_language_choice(registry: dict[str, LanguageProfile], language: str, level: str) -> None:
    """Raise LanguageChoiceError unless the registry offers this language at this level.

    Takes the registry as an argument (not the LANGUAGES global), so a router can pass the one
    from get_language_registry and tests can swap in a made-up registry.
    """
    profile = registry.get(language)
    if profile is None:
        raise LanguageChoiceError("language", f"Unsupported language {language!r}")
    if level not in profile.levels:
        raise LanguageChoiceError("level", f"Level {level!r} is not offered for {language!r}")
