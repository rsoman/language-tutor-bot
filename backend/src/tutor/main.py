"""FastAPI entry point.

Run locally:  uv run uvicorn tutor.main:app --reload
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from tutor.config import get_settings
from tutor.languages import LANGUAGES, LanguageProfile


class HealthResponse(BaseModel):
    status: str
    environment: str


class LevelOut(BaseModel):
    code: str
    rank: int  # 1 for the easiest level of the language's level system


class LanguageOut(BaseModel):
    code: str
    name: str
    native_name: str
    level_system: str
    levels: list[LevelOut]  # easiest first


def get_language_registry() -> dict[str, LanguageProfile]:
    """The languages the app offers, by code.

    A FastAPI dependency, so tests can swap in a made-up registry with
    `app.dependency_overrides` (architecture.md: wiring through create_app and dependencies).
    """
    return LANGUAGES


def create_app() -> FastAPI:
    app = FastAPI(title="Language Tutor Bot", version="0.1.0")

    @app.get("/health")
    def health() -> HealthResponse:  # pyright: ignore[reportUnusedFunction]
        return HealthResponse(status="ok", environment=get_settings().environment)

    @app.get("/languages")
    def languages(  # pyright: ignore[reportUnusedFunction]
        registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
    ) -> list[LanguageOut]:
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

    # Spec 001 (echo endpoint) is yours to hand-write. See specs/001-echo-endpoint.md.

    return app


app = create_app()
