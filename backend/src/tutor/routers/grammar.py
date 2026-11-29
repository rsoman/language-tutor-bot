"""The grammar topics endpoint (spec 006, API contract).

Claude-generated boilerplate: the endpoint validates its input (schemas/grammar.py) and answers
501. The owner replaces the 501 with the topics, progress tracking and the pass mark.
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
from tutor.schemas.grammar import GrammarTopicOut, GrammarTopicsQuery

router = APIRouter(prefix="/grammar", tags=["grammar"])

NOT_WRITTEN_YET = "Grammar topics are not written yet"


@router.get("/topics")
def list_topics(
    params: Annotated[GrammarTopicsQuery, Query()],
    registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
) -> list[GrammarTopicOut]:
    """The grammar topics of one level, in teaching order."""
    try:
        check_language_choice(registry, params.language, params.level)
    except LanguageChoiceError as error:
        # Same 422 shape as Pydantic's own errors, pointing at the query parameter that is wrong.
        raise RequestValidationError(
            [{"type": "value_error", "loc": ("query", error.field), "msg": str(error)}]
        ) from error
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
