"""harness-metrics: the weekly metrics file (spec 014 AC32 to AC35). Stub for the red commit."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from harness.github import Comment
from harness.project import Project


@dataclass(frozen=True)
class PrRecord:
    number: int
    title: str
    state: str
    labels: tuple[str, ...]
    created_at: str
    merged_at: str | None
    additions: int
    deletions: int
    comments: tuple[Comment, ...]
    commit_dates: tuple[str, ...]
    first_commit_checks: tuple[str | None, ...]
    spec_text: str | None


class MetricsSource(Protocol):
    def metric_prs(self) -> list[PrRecord]: ...
    def escaped_defect_bodies(self) -> list[str]: ...


def run_metrics(source: MetricsSource, *, project: Project, owner: str, out: Path) -> int:
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
