"""The conversation endpoints (spec 003, API contract).

Claude-generated boilerplate: endpoints that validate their input and then answer 501. The
owner replaces the 501s with the conversation logic and writes the response models
(see tutor.schemas.conversations).
"""

from typing import NoReturn

from fastapi import APIRouter, HTTPException, status

from tutor.schemas.conversations import ConversationIn, TurnIn

router = APIRouter(prefix="/conversations", tags=["conversations"])

NOT_WRITTEN_YET = "Conversation logic is not written yet"


# response_model=None: the response models are the owner's to write (root CLAUDE.md).
@router.post("", status_code=status.HTTP_201_CREATED, response_model=None)
def start_conversation(body: ConversationIn) -> NoReturn:
    """Starts a conversation and returns the tutor's opening message."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)


@router.post("/{conversation_id}/turns", response_model=None)
def take_turn(conversation_id: str, body: TurnIn) -> NoReturn:
    """Sends the learner's message; returns feedback on it and the tutor's reply."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
