"""Response model for the health check."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Whether the app is up, and which environment it runs in."""

    status: str
    environment: str
