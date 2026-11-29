"""The scenarios endpoint (spec 005, API contract).

Claude-generated boilerplate: the endpoint validates its input (schemas/scenarios.py) and answers
501. The owner replaces the 501 with scenario content, recommendations and progress.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError

from tutor.languages import (
    LanguageChoiceError,
    LanguageProfile,
    check_language_choice,
    get_language_registry,
)
from tutor.schemas.scenarios import ScenarioOut, ScenariosQuery

router = APIRouter(prefix="/scenarios", tags=["scenarios"])

NOT_WRITTEN_YET = "Scenarios are not written yet"


@router.get("")
def list_scenarios(
    params: Annotated[ScenariosQuery, Query()],
    registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
) -> list[ScenarioOut]:
    """Scenarios at the learner's level, plus stretch scenarios at another level."""
    try:
        check_language_choice(registry, params.language, params.level)
    except LanguageChoiceError as error:
        # Same 422 shape as Pydantic's own errors, pointing at the query parameter that is wrong.
        raise RequestValidationError(
            [{"type": "value_error", "loc": ("query", error.field), "msg": str(error)}]
        ) from error
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
