"""The conversation endpoints (spec 003, API contract).

Claude-generated boilerplate: endpoints that validate their input and then answer 501. The
owner replaces the 501s with the conversation logic and writes the response models
(see tutor.schemas.conversations).
"""

from typing import Annotated, NoReturn
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError

from tutor.languages import (
    LanguageChoiceError,
    LanguageProfile,
    check_language_choice,
    get_language_registry,
)
from tutor.schemas.conversations import ConversationIn, TurnIn

router = APIRouter(prefix="/conversations", tags=["conversations"])

NOT_WRITTEN_YET = "Conversation logic is not written yet"


# response_model=None: the response models are the owner's to write (root CLAUDE.md).
@router.post("", status_code=status.HTTP_201_CREATED, response_model=None)
def start_conversation(
    body: ConversationIn,
    registry: Annotated[dict[str, LanguageProfile], Depends(get_language_registry)],
) -> NoReturn:
    """Starts a conversation and returns the tutor's opening message."""
    try:
        check_language_choice(registry, body.language, body.level)
    except LanguageChoiceError as error:
        # Same 422 shape as Pydantic's own errors, pointing at the field that is wrong.
        raise RequestValidationError(
            [{"type": "value_error", "loc": ("body", error.field), "msg": str(error)}]
        ) from error
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)


@router.post("/{conversation_id}/turns", response_model=None)
def take_turn(conversation_id: UUID, body: TurnIn) -> NoReturn:
    """Sends the learner's message; returns feedback on it and the tutor's reply."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
