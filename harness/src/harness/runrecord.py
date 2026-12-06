"""Run records (plan "Run records and token usage", spec 014 AC31)."""

from harness.github import Comment
from harness.markers import Marker
from harness.project import Project


def read_run_records(comments: list[Comment], *, project: str, trusted: frozenset[str]) -> list[Marker]:
    raise NotImplementedError


def harness_hash(project: Project, *, step: str) -> str:
    raise NotImplementedError
