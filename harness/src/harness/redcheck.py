"""Mechanical red check (spec 014 AC10). Stub for the red commit."""

from dataclasses import dataclass
from pathlib import Path

from harness.project import Project


@dataclass(frozen=True)
class RedResult:
    passed: bool
    problems: tuple[str, ...]


def red_check(repo: Path, project: Project, *, base: str) -> RedResult:
    raise NotImplementedError
