"""CI test guard (plan "Guardrails", spec 014 AC12).

After the freeze point (the commit the test review passed), a frozen test file may not be changed
or deleted unless the owner allowed it. New test files are fine, and so are new lines appended at
the end of a frozen file (new tests), as long as the frozen content above them is untouched.
An AI PR with implementation commits but no freeze point fails: its tests were never reviewed.
"""

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from harness.github import Comment, GitHub
from harness.owner import is_owner_comment
from harness.paths import matches
from harness.project import Project, ProjectConfigError, load_project
from harness.runrecord import read_run_records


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
        if status == "M" and _only_appended(repo, freeze, head, path):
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


def _only_appended(repo: Path, freeze: str, head: str, path: str) -> bool:
    """True if the frozen content is an exact prefix of the new file: only new lines at the end.

    Lines inserted anywhere else, even without deleting any (a skip marker, an early return),
    change a frozen test and fail the guard.
    """
    before = _git(repo, "show", f"{freeze}:{path}")
    after = _git(repo, "show", f"{head}:{path}")
    # A frozen file without a final newline would let text be added to its last line.
    whole_lines = before == "" or before.endswith("\n")
    return whole_lines and len(after) > len(before) and after.startswith(before)


def check_pr(
    repo: Path,
    project: Project,
    github: GitHub,
    *,
    pr: int,
    base: str,
    owner: str,
    trusted: frozenset[str],
) -> GuardResult:
    """Guard an AI-built PR: freeze point from a trusted run record, permission from the owner."""
    pull = github.pull_request(pr)
    if "owner:ai" not in pull.labels:
        return GuardResult(True, "Not an AI-built PR (no owner:ai label); not guarded.")
    comments = github.comments(pr)
    protected = _protected_changes(repo, project, base, pull.head_sha)
    if protected and not _owner_said(comments, owner, "/allow-protected-change"):
        return GuardResult(
            False,
            "AI-built PR changes protected paths: "
            + ", ".join(protected)
            + ". The owner can allow it with /allow-protected-change.",
        )
    records = read_run_records(comments, project=project.id, trusted=trusted)
    freezes = [str(r.fields["freeze"]) for r in records if "freeze" in r.fields]
    allowed = _owner_said(comments, owner, "/allow-test-change")
    if not freezes:
        if not _implementation_commits(repo, base, pull.head_sha):
            return GuardResult(True, "No implementation commits yet; nothing to guard.")
        return check_tests(repo, project, freeze=None, head=pull.head_sha, allowed=allowed)
    return check_tests(repo, project, freeze=freezes[-1], head=pull.head_sha, allowed=allowed)


def _owner_said(comments: list[Comment], owner: str, command: str) -> bool:
    """The owner, not Claude under the owner's login, posted the command (AC12)."""
    return any(is_owner_comment(c, owner) and c.body.strip().startswith(command) for c in comments)


def _protected_changes(repo: Path, project: Project, base: str, head: str) -> list[str]:
    changed = _git(repo, "diff", "--name-only", "--no-renames", f"{base}..{head}").splitlines()
    return [path for path in changed if matches(path, project.forbidden)]


def _implementation_commits(repo: Path, base: str, head: str) -> bool:
    """True if any commit other than a merge, a `Scenarios:` or a `Red:` commit is on the PR."""
    subjects = _git(repo, "log", "--no-merges", "--format=%s", f"{base}..{head}").splitlines()
    return any(not s.startswith(("Scenarios:", "Red:")) for s in subjects)


def main() -> None:
    from harness.step import client_for, trusted_accounts

    parser = argparse.ArgumentParser(description="Fail if frozen tests changed (spec 014 AC12).")
    parser.add_argument("--pr", type=int, help="guard this PR: freeze point and permission from it")
    parser.add_argument("--base", help="with --pr: the PR's base commit")
    parser.add_argument("--freeze", help="without --pr: commit SHA of the freeze point")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--allow", action="store_true", help="the owner allowed test changes")
    args = parser.parse_args()
    root = Path.cwd()
    try:
        project = load_project(root)
    except ProjectConfigError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
    if args.pr is not None:
        if not args.base:
            parser.error("--pr needs --base")
        owner = os.environ.get(project.owner_variable, "")
        result = check_pr(
            root,
            project,
            client_for(project),
            pr=args.pr,
            base=args.base,
            owner=owner,
            trusted=trusted_accounts(project),
        )
    else:
        result = check_tests(root, project, freeze=args.freeze, head=args.head, allowed=args.allow)
    print(result.message)
    sys.exit(0 if result.passed else 1)
