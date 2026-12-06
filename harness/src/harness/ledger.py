"""Finding ledger (plan "Keeping the loop deterministic", spec 014 AC20, AC22)."""

from dataclasses import dataclass
from typing import Any, Literal, Protocol

Status = Literal["open", "accepted", "deferred", "disputed", "upheld", "dismissed", "resolved"]


class LedgerError(Exception):
    """A change the ledger refuses."""


@dataclass(frozen=True)
class Finding:
    id: str
    step: str
    round: int
    blocking: bool
    confidence: Literal["high", "low"]
    rule: str | None
    file: str | None
    line_start: int | None
    line_end: int | None
    evidence: str
    bug: bool = False
    security: bool = False
    repro: str | None = None
    status: Status = "open"
    reply: str = ""
    note: str = ""


@dataclass(frozen=True)
class Ledger:
    findings: tuple[Finding, ...] = ()

    def get(self, finding_id: str) -> Finding:
        raise NotImplementedError

    def add(self, finding: Finding) -> "Ledger":
        raise NotImplementedError

    def add_dict(self, data: dict[str, Any]) -> "Ledger":
        raise NotImplementedError

    def move(
        self, finding_id: str, status: str, *, reply: str = "", regression_checked: bool = False
    ) -> "Ledger":
        raise NotImplementedError

    def to_comment(self, project: str) -> str:
        raise NotImplementedError

    @staticmethod
    def from_comment(text: str, *, project: str) -> "Ledger | None":
        raise NotImplementedError


class CommentStore(Protocol):
    def list_comments(self, pr: int) -> list[tuple[int, str]]: ...
    def create_comment(self, pr: int, body: str) -> int: ...
    def update_comment(self, comment_id: int, body: str) -> None: ...


def save_ledger(store: CommentStore, *, pr: int, ledger: Ledger, project: str) -> None:
    raise NotImplementedError
