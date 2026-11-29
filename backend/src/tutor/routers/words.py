"""Word lookup endpoint (spec 004, API contract).

Claude-generated boilerplate: the endpoint validates its input (schemas/words.py) and answers 501.
The owner replaces the 501 with the lookup itself (word data, retrieval).
"""

from typing import Annotated, NoReturn

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError

from tutor.languages import (
    LanguageChoiceError,
    LanguageProfile,
    check_language_choice,
    get_language_registry,
)
from tutor.schemas.words import WordLookupIn

router = APIRouter(prefix="/words", tags=["words"])

NOT_WRITTEN_YET = "Word lookup is not written yet"


# response_model=None: the response model is the owner's to write (root CLAUDE.md).
@router.get("/lookup", response_model=None)
def lookup_word(
    params: Annotated[WordLookupIn, Query()],
    registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
) -> NoReturn:
    """Looks up one word. 404 when nothing matches (once the logic exists)."""
    try:
        check_language_choice(registry, params.language, params.level)
    except LanguageChoiceError as error:
        # Same 422 shape as Pydantic's own errors, pointing at the query parameter that is wrong.
        raise RequestValidationError(
            [{"type": "value_error", "loc": ("query", error.field), "msg": str(error)}]
        ) from error
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
