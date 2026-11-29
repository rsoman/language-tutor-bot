"""The health check endpoint."""

from fastapi import APIRouter

from tutor.config import get_settings
from tutor.schemas.health import HealthResponse

router = APIRouter()


@router.get("/health")
def health() -> HealthResponse:
    """Report that the app is up, and its environment."""
    return HealthResponse(status="ok", environment=get_settings().environment)
