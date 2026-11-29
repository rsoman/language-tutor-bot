"""The scenarios endpoint (spec 005, API contract).

Claude-generated boilerplate: the endpoint validates its input (schemas/scenarios.py) and answers
501. The owner replaces the 501 with scenario content, recommendations and progress.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from tutor.schemas.scenarios import ScenarioOut, ScenariosQuery

router = APIRouter(prefix="/scenarios", tags=["scenarios"])

NOT_WRITTEN_YET = "Scenarios are not written yet"


@router.get("")
def list_scenarios(params: Annotated[ScenariosQuery, Query()]) -> list[ScenarioOut]:
    """Scenarios at the learner's level, plus stretch scenarios at another level."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
