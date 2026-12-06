"""harness-step: run one step with its role and post a run record (spec 014 AC31, C42)."""

from collections.abc import Callable

from harness.github import GitHub
from harness.project import Project

Claude = Callable[[list[str], dict[str, str]], str]


def run_step(
    step: str, pr: int, *, project: Project, github: GitHub, claude: Claude, trusted: frozenset[str]
) -> int:
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
