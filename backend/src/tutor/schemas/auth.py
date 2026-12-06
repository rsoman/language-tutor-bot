"""who is signed in"""

from pydantic import BaseModel


class User(BaseModel):
    """A user of the app, as returned by Neon Auth."""

    id: str  # the user's unique ID
    email: str | None  # the user's email address, if available


class meOut(BaseModel):
    """The response from GET /me, which is the same as the User model."""

    id: str  # the user's unique ID
    email: str | None  # the user's email address, if available
