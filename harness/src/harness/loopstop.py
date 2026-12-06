"""Loop stops: regression proof for bug fixes, reverted fixes, recurring findings (AC20, AC21)."""

from dataclasses import dataclass
from pathlib import Path

from harness.ledger import Finding, Ledger
from harness.project import Project


@dataclass(frozen=True)
class CheckResult:
    passed: bool
    message: str


def check_regression(repo: Path, project: Project, *, fix_sha: str, test_path: str) -> CheckResult:
    raise NotImplementedError


def find_reverts(repo: Path, fix_shas: list[str]) -> str | None:
    raise NotImplementedError


def matches_resolved(ledger: Ledger, finding: Finding) -> str | None:
    raise NotImplementedError
