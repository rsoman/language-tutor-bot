"""CI test guard (plan "Guardrails", spec 014 AC12).

After the freeze point (the commit the test review passed), a frozen test file may not be changed
or deleted unless the owner allowed it. New test files are fine, and so are changes that only add
lines to a frozen file (new tests appended). An AI PR with implementation commits but no freeze
point fails, because its tests were never reviewed.
"""

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from harness.github import GitHub
from harness.paths import matches
from harness.project import Project, ProjectConfigError, load_project


@dataclass(frozen=True)
class GuardResult:
    passed: bool
    message: str


def check_tests(
    repo: Path, project: Project, *, freeze: str | None, head: str, allowed: bool
) -> GuardResult:
    if freeze is None:
        return GuardResult(False, "Implementation commits but no freeze point: tests not reviewed.")
    if allowed:
        return GuardResult(True, "The owner allowed test changes (/allow-test-change).")
    broken: list[str] = []
    for status, path in _changes(repo, freeze, head):
        if not matches(path, project.tests) or status == "A":
            continue
        if status == "M" and _only_additions(repo, freeze, head, path):
            continue
        broken.append(path)
    if broken:
        return GuardResult(False, "Frozen tests changed or deleted: " + ", ".join(broken))
    return GuardResult(True, "No frozen test changed.")


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(  # noqa: S603 (fixed git arguments, no shell)
        ["git", "-C", str(repo), *args],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _changes(repo: Path, freeze: str, head: str) -> list[tuple[str, str]]:
    """(status, path) per file changed since the freeze point. Renames count as delete + add."""
    out = _git(repo, "diff", "--name-status", "--no-renames", f"{freeze}..{head}")
    changes: list[tuple[str, str]] = []
    for line in out.splitlines():
        status, _, path = line.partition("\t")
        changes.append((status[:1], path))
    return changes


def _only_additions(repo: Path, freeze: str, head: str, path: str) -> bool:
    out = _git(repo, "diff", "--numstat", f"{freeze}..{head}", "--", path)
    added, deleted, _ = out.split("\t", 2)
    return deleted == "0" and added != "0"


def check_pr(
    repo: Path,
    project: Project,
    github: "GitHub",
    *,
    pr: int,
    base: str,
    owner: str,
    trusted: frozenset[str],
) -> GuardResult:
    raise NotImplementedError


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail if frozen tests changed (spec 014 AC12).")
    parser.add_argument("--freeze", help="commit SHA of the freeze point; omit if none recorded")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument(
        "--allow", action="store_true", help="the owner commented /allow-test-change"
    )
    args = parser.parse_args()
    root = Path.cwd()
    try:
        project = load_project(root)
    except ProjectConfigError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
    result = check_tests(root, project, freeze=args.freeze, head=args.head, allowed=args.allow)
    print(result.message)
    sys.exit(0 if result.passed else 1)
