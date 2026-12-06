"""CI test guard: frozen tests may not change after the freeze point (plan "Guardrails")."""

from dataclasses import dataclass
from pathlib import Path

from harness.project import Project


@dataclass(frozen=True)
class GuardResult:
    passed: bool
    message: str


def check_tests(
    repo: Path, project: Project, *, freeze: str | None, head: str, allowed: bool
) -> GuardResult:
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
