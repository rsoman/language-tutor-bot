"""Small GitHub REST client (plan "Metrics script"): only what the harness needs.

Every list is read page by page (100 per page) until a short page, because GitHub's `--paginate`
style helpers can stop early. Errors are turned into one GitHubError with a plain message.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol, cast

import httpx

PAGE_SIZE = 100


class GitHubError(Exception):
    """GitHub refused or failed a request."""


@dataclass(frozen=True)
class Comment:
    id: int
    body: str
    author: str
    created_at: str = ""


@dataclass(frozen=True)
class PullRequest:
    number: int
    head_sha: str
    labels: tuple[str, ...]


class GitHub(Protocol):
    """What the harness needs from GitHub. GitHubClient in real use, a fake in tests."""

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
        self._repo = repository
        self._http = httpx.Client(
            base_url="https://api.github.com",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            transport=transport,
            timeout=30.0,
        )

    def comments(self, pr: int) -> list[Comment]:
        items = self._pages(f"/repos/{self._repo}/issues/{pr}/comments")
        return [
            Comment(id=int(item["id"]), body=str(item.get("body") or ""), author=_login(item))
            for item in items
        ]

    def list_comments(self, pr: int) -> list[tuple[int, str]]:
        return [(comment.id, comment.body) for comment in self.comments(pr)]

    def create_comment(self, pr: int, body: str) -> int:
        data = self._send("POST", f"/repos/{self._repo}/issues/{pr}/comments", {"body": body})
        return int(data["id"])

    def update_comment(self, comment_id: int, body: str) -> None:
        self._send("PATCH", f"/repos/{self._repo}/issues/comments/{comment_id}", {"body": body})

    def add_labels(self, pr: int, labels: list[str]) -> None:
        self._send("POST", f"/repos/{self._repo}/issues/{pr}/labels", {"labels": labels})

    def pull_request(self, pr: int) -> PullRequest:
        data = self._send("GET", f"/repos/{self._repo}/pulls/{pr}", None)
        labels = cast(list[dict[str, Any]], data.get("labels", []))
        return PullRequest(
            number=pr,
            head_sha=str(data["head"]["sha"]),
            labels=tuple(str(label["name"]) for label in labels),
        )

    def _pages(self, path: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            response = self._http.get(path, params={"per_page": PAGE_SIZE, "page": page})
            _raise_for(response)
            batch = cast(list[dict[str, Any]], response.json())
            items.extend(batch)
            if len(batch) < PAGE_SIZE:
                return items
            page += 1

    def _send(self, method: str, path: str, payload: dict[str, Any] | None) -> dict[str, Any]:
        response = self._http.request(method, path, json=payload)
        _raise_for(response)
        body: Any = response.json() if response.content else {}
        return cast(dict[str, Any], body) if isinstance(body, dict) else {}


def _login(item: dict[str, Any]) -> str:
    user = cast(dict[str, Any], item.get("user") or {})
    return str(user.get("login", ""))


def _raise_for(response: httpx.Response) -> None:
    if response.status_code < 400:
        return
    if response.status_code == 401:
        raise GitHubError("GitHub refused the token (401). Check GITHUB_TOKEN.")
    limited = response.status_code == 429 or (
        response.status_code == 403 and response.headers.get("x-ratelimit-remaining") == "0"
    )
    if limited:
        reset = response.headers.get("x-ratelimit-reset")
        when = (
            datetime.fromtimestamp(int(reset), tz=UTC).strftime("%Y-%m-%d %H:%M UTC")
            if reset and reset.isdigit()
            else "an unknown time"
        )
        raise GitHubError(f"GitHub rate limit reached; it resets at {when}.")
    raise GitHubError(f"GitHub answered {response.status_code} for {response.request.url.path}")
