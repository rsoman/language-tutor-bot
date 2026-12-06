"""harness-ledger: the only way agents change the finding ledger (spec 014 AC19 to AC22)."""

from harness.github import GitHub
from harness.project import Project


def add_findings(
    github: GitHub,
    project: Project,
    *,
    pr: int,
    findings_json: str,
    trusted: frozenset[str],
    changed: dict[str, list[tuple[int, int]]],
) -> int:
    raise NotImplementedError


def move_finding(
    github: GitHub, project: Project, *, pr: int, finding_id: str, status: str, reply: str
) -> int:
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
