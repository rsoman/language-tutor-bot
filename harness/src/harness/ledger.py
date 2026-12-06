"""Finding ledger (plan "Keeping the loop deterministic", spec 014 AC20, AC22).

One record per finding, kept as a JSON block in a single PR comment that only the harness edits.
Agents change it only through these functions, which check the schema and the allowed status
moves. A Ledger is immutable: every change returns a new Ledger, so a refused change leaves the
old one exactly as it was.
"""

import json
import re
from dataclasses import MISSING, asdict, dataclass, fields, replace
from typing import Any, Literal, Protocol, cast

from harness.markers import read_ledger

Status = Literal["open", "accepted", "deferred", "disputed", "upheld", "dismissed", "resolved"]

# Allowed status moves. Statuses missing on the left are final.
MOVES: dict[str, frozenset[str]] = {
    "open": frozenset({"accepted", "deferred", "disputed"}),
    "disputed": frozenset({"upheld", "dismissed"}),
    "accepted": frozenset({"resolved"}),
    "upheld": frozenset({"resolved"}),
}
JSON_BLOCK = re.compile(r"```json\n(.*?)\n```", re.DOTALL)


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
    # Earlier statuses, oldest first, so metrics can tell an upheld-then-resolved finding apart.
    history: tuple[str, ...] = ()

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Finding":
        """Build a finding from JSON, refusing missing fields, unknown fields and wrong types."""
        known = {item.name: item for item in fields(Finding)}
        unknown = set(data) - set(known)
        if unknown:
            raise LedgerError(f"Unknown finding fields: {', '.join(sorted(unknown))}")
        required = [
            name
            for name, item in known.items()
            if item.default is MISSING and item.default_factory is MISSING
        ]
        missing = [name for name in required if name not in data]
        if missing:
            raise LedgerError(f"Finding is missing: {', '.join(missing)}")
        if isinstance(data.get("history"), list):
            data = {**data, "history": tuple(cast(list[Any], data["history"]))}
        finding = Finding(**data)
        _check_types(finding)
        return finding


# Expected types per field. bool is checked before int because True is also an int in Python.
FIELD_TYPES: dict[str, tuple[type, ...]] = {
    "id": (str,),
    "step": (str,),
    "round": (int,),
    "blocking": (bool,),
    "confidence": (str,),
    "rule": (str, type(None)),
    "file": (str, type(None)),
    "line_start": (int, type(None)),
    "line_end": (int, type(None)),
    "evidence": (str,),
    "bug": (bool,),
    "security": (bool,),
    "repro": (str, type(None)),
    "status": (str,),
    "reply": (str,),
    "note": (str,),
    "history": (tuple,),
}


def _check_types(finding: Finding) -> None:
    for name, allowed in FIELD_TYPES.items():
        value: object = getattr(finding, name)
        wrong_bool = isinstance(value, bool) and bool not in allowed
        if wrong_bool or not isinstance(value, allowed):
            raise LedgerError(f"Finding field {name} has the wrong type: {value!r}")
    if not re.fullmatch(r"[RTQ]\d+", finding.id):
        raise LedgerError(f"Finding id must look like R1, T1 or Q1, got {finding.id!r}")
    if finding.confidence not in ("high", "low"):
        raise LedgerError(f"{finding.id}: confidence must be high or low")
    if finding.status not in (*MOVES, "deferred", "dismissed", "resolved"):
        raise LedgerError(f"{finding.id}: unknown status {finding.status!r}")
    history = cast(tuple[object, ...], finding.history)
    if any(not isinstance(item, str) for item in history):
        raise LedgerError(f"{finding.id}: history must list statuses as text")
    if finding.round < 1:
        raise LedgerError(f"{finding.id}: round must be a whole number from 1")


@dataclass(frozen=True)
class Ledger:
    findings: tuple[Finding, ...] = ()

    def get(self, finding_id: str) -> Finding:
        for finding in self.findings:
            if finding.id == finding_id:
                return finding
        known = ", ".join(finding.id for finding in self.findings) or "none"
        raise LedgerError(f"No finding {finding_id}. Open ids: {known}")

    def add(self, finding: Finding) -> "Ledger":
        _check_types(finding)
        if any(existing.id == finding.id for existing in self.findings):
            raise LedgerError(f"Finding {finding.id} already exists")
        return Ledger((*self.findings, finding))

    def add_dict(self, data: dict[str, Any]) -> "Ledger":
        return self.add(Finding.from_dict(data))

    def move(
        self, finding_id: str, status: str, *, reply: str = "", regression_checked: bool = False
    ) -> "Ledger":
        finding = self.get(finding_id)
        if status not in MOVES.get(finding.status, frozenset()):
            raise LedgerError(f"{finding_id} cannot move from {finding.status} to {status}")
        if status == "deferred" and finding.blocking:
            raise LedgerError(f"Only non-blocking findings can be deferred; {finding_id} blocks")
        if status == "resolved" and finding.bug and not regression_checked:
            raise LedgerError(
                f"{finding_id} is a bug: it is resolved only when a regression test failed "
                "before the fix and passes after it"
            )
        moved = replace(
            finding,
            status=cast(Status, status),
            reply=reply or finding.reply,
            history=(*finding.history, finding.status),
        )
        return Ledger(tuple(moved if item.id == finding_id else item for item in self.findings))

    def to_comment(self, project: str) -> str:
        data = [asdict(finding) for finding in self.findings]
        return (
            f"<!-- harness-ledger v1 project={project} -->\n"
            "**Finding ledger** (kept by the harness; do not edit by hand)\n\n"
            f"```json\n{json.dumps(data, indent=1)}\n```"
        )

    @staticmethod
    def from_comment(text: str, *, project: str) -> "Ledger | None":
        if read_ledger(text, project=project) is None:
            return None
        block = JSON_BLOCK.search(text)
        if block is None:
            raise LedgerError("Ledger comment has no JSON block")
        try:
            items: Any = json.loads(block.group(1))
        except json.JSONDecodeError as error:
            raise LedgerError(f"Ledger JSON is broken: {error}") from error
        if not isinstance(items, list):
            raise LedgerError("Ledger JSON must be a list of findings")
        ledger = Ledger()
        for item in cast(list[Any], items):
            if not isinstance(item, dict):
                raise LedgerError("Each ledger entry must be an object")
            ledger = ledger.add(Finding.from_dict(cast(dict[str, Any], item)))
        return ledger


class CommentStore(Protocol):
    """Reads and writes a PR's comments (GitHub in real use, a fake in tests)."""

    def list_comments(self, pr: int) -> list[tuple[int, str]]: ...
    def create_comment(self, pr: int, body: str) -> int: ...
    def update_comment(self, comment_id: int, body: str) -> None: ...


def save_ledger(store: CommentStore, *, pr: int, ledger: Ledger, project: str) -> None:
    """Update the PR's ledger comment for this project, or create it once if there is none."""
    body = ledger.to_comment(project)
    for comment_id, text in store.list_comments(pr):
        if read_ledger(text, project=project) is not None:
            store.update_comment(comment_id, body)
            return
    store.create_comment(pr, body)
