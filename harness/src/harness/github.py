"""Small GitHub REST client (plan "Metrics script"): only what the harness needs."""

from dataclasses import dataclass
from typing import Protocol

import httpx


class GitHubError(Exception):
    """GitHub refused or failed a request."""


@dataclass(frozen=True)
class Comment:
    id: int
    body: str
    author: str


@dataclass(frozen=True)
class PullRequest:
    number: int
    head_sha: str
    labels: tuple[str, ...]


class GitHub(Protocol):
    def comments(self, pr: int) -> list[Comment]: ...
    def list_comments(self, pr: int) -> list[tuple[int, str]]: ...
    def create_comment(self, pr: int, body: str) -> int: ...
    def update_comment(self, comment_id: int, body: str) -> None: ...
    def add_labels(self, pr: int, labels: list[str]) -> None: ...
    def pull_request(self, pr: int) -> PullRequest: ...


class GitHubClient:
    def __init__(
        self, *, token: str, repository: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        raise NotImplementedError

    def comments(self, pr: int) -> list[Comment]:
        raise NotImplementedError

    def list_comments(self, pr: int) -> list[tuple[int, str]]:
        raise NotImplementedError

    def create_comment(self, pr: int, body: str) -> int:
        raise NotImplementedError

    def update_comment(self, comment_id: int, body: str) -> None:
        raise NotImplementedError

    def add_labels(self, pr: int, labels: list[str]) -> None:
        raise NotImplementedError

    def pull_request(self, pr: int) -> PullRequest:
        raise NotImplementedError
