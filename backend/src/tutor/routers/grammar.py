"""The grammar topics endpoint (spec 006, API contract).

Claude-generated boilerplate: the endpoint validates its input (schemas/grammar.py) and answers
501. The owner replaces the 501 with the topics, progress tracking and the pass mark.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from tutor.schemas.grammar import GrammarTopicOut, GrammarTopicsQuery

router = APIRouter(prefix="/grammar", tags=["grammar"])

NOT_WRITTEN_YET = "Grammar topics are not written yet"


@router.get("/topics")
def list_topics(params: Annotated[GrammarTopicsQuery, Query()]) -> list[GrammarTopicOut]:
    """The grammar topics of one level, in teaching order."""
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_WRITTEN_YET)
