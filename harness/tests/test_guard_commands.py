"""Unit tests for the shell-command side of the guard (spec 014 AC29)."""

from pathlib import Path

import pytest

from harness.guard import decide
from harness.project import load_project


@pytest.mark.parametrize(
    "command",
    [
        "uv run harness-ledger add 7",
        "git status",
        "cd backend && uv run pytest",
        "grep -rn TODO .claude/agents",
        "ls harness/src",
    ],
)
def test_everyday_commands_are_allowed(example_repo: Path, command: str) -> None:
    decision = decide("engineer", "Bash", {"command": command}, load_project(example_repo))
    assert decision.allowed, decision.reason


@pytest.mark.parametrize(
    "command",
    [
        "git checkout -- harness/src/harness/guard.py",
        "cat x > CLAUDE.md",
        "cp evil.toml .harness/project.toml",
        "sed -i s/a/b/ .github/workflows/ci.yml",
    ],
)
def test_writes_into_protected_paths_are_blocked(example_repo: Path, command: str) -> None:
    decision = decide("engineer", "Bash", {"command": command}, load_project(example_repo))
    assert not decision.allowed
