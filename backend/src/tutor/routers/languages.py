"""The languages endpoint (spec 002)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from tutor.languages import LanguageProfile, get_language_registry
from tutor.schemas.languages import LanguageOut, LevelOut

router = APIRouter()


@router.get("/languages")
def languages(
    registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
) -> list[LanguageOut]:
    """List each language with its levels and their difficulty ranks, easiest first."""
    return [
        LanguageOut(
            code=profile.code,
            name=profile.name,
            native_name=profile.native_name,
            level_system=profile.level_system.name,
            levels=[
                LevelOut(code=level, rank=profile.level_system.rank(level))
                for level in profile.levels
            ],
        )
        for profile in registry.values()
    ]
