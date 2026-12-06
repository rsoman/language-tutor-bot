"""harness-step: run one step with its role and post a run record (spec 014 AC31, C42).

    uv run harness-step <step> <pr>

Runs `claude -p "/<step> <pr>" --output-format json` with HARNESS_ROLE set for the step's role,
the project's model and the step's turn cap, then posts one run record built from Claude's result
message. If there is no result message, nothing is posted and the command fails.
"""

import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from harness.github import Comment, GitHub, GitHubClient, GitHubError
from harness.ledger import Ledger
from harness.owner import CLAUDE_FOOTER, is_owner_comment
from harness.project import Project, ProjectConfigError, load_project
from harness.redcheck import red_check
from harness.runrecord import Usage, format_record, harness_hash, outcome_of, read_run_records

Claude = Callable[[list[str], dict[str, str]], str]

STEP_ROLES = {
    "issue": "product-owner",
    "spec": "product-owner",
    "design": "designer",
    "tests": "engineer",
    "review-tests": "lead-engineer",
    "implement": "engineer",
    "review": "lead-engineer",
    "qa": "qa",
    "triage": "engineer",
    "fix": "engineer",
    "bug": "lead-engineer",
    "bug-check": "lead-engineer",
    "walkthrough": "engineer",
}
# Steps whose clean run sets the test freeze point (plan check C51, C62).
FREEZE_STEPS = {"review-tests", "bug-check"}
# Steps that run on an issue, not a PR.
ISSUE_STEPS = {"issue", "spec", "bug"}
BOTS = frozenset({"claude[bot]", "github-actions[bot]"})
# After this many fix rounds the loop stops; each further round needs the owner's /fix (AC21).
MAX_FIX_ROUNDS = 2


def run_step(
    step: str,
    pr: int,
    *,
    project: Project,
    github: GitHub,
    claude: Claude,
    trusted: frozenset[str],
    repo: Path | None = None,
) -> int:
    role = STEP_ROLES.get(step)
    if role is None:
        print(f"Unknown step '{step}'. Steps: {', '.join(sorted(STEP_ROLES))}", file=sys.stderr)
        return 2
    comments = github.comments(pr)
    earlier = read_run_records(comments, project=project.id, trusted=trusted)
    round_number = 1 + sum(1 for record in earlier if record.fields["step"] == step)
    head = "" if step in ISSUE_STEPS else github.pull_request(pr).head_sha
    refusal = _gate_refusal(step, github, project, pr, comments, owners=trusted - BOTS)
    if refusal:
        print(refusal, file=sys.stderr)
        return 1
    if step == "fix" and round_number > MAX_FIX_ROUNDS:
        owner_fixes = sum(
            1 for c in comments if c.author in trusted - BOTS and c.body.strip() == "/fix"
        )
        if round_number - MAX_FIX_ROUNDS > owner_fixes:
            github.add_labels(pr, ["ai:stuck"])
            github.create_comment(
                pr,
                f"Loop stopped after {MAX_FIX_ROUNDS} fix rounds. Owner: `/fix` for one more "
                "round, take the PR over, or close it.",
            )
            print("Fix round cap reached; waiting for the owner's /fix.", file=sys.stderr)
            return 1

    command = ["claude", "-p", f"/{step} {pr}", "--output-format", "json", "--model", project.model]
    if step in project.caps:
        command += ["--max-turns", str(project.caps[step])]
    result = _result(claude(command, {"HARNESS_ROLE": role}))
    if result is None:
        print("Claude produced no result message; no run record posted.", file=sys.stderr)
        return 1

    freeze = None
    if step in FREEZE_STEPS and outcome_of(result) == "ok":
        freeze = None if _open_blocking_tests(github, project, pr) else head
    record = format_record(
        project,
        role=role,
        step=step,
        round_number=round_number,
        harness=harness_hash(project, step=step),
        head=head,
        usage=Usage.from_result(result),
        outcome=outcome_of(result),
        freeze=freeze,
    )
    github.create_comment(pr, record)
    if outcome_of(result) != "ok":
        return 1
    if step == "tests" and repo is not None:
        return _red_check(github, project, pr, repo)
    return 0


def _red_check(github: GitHub, project: Project, pr: int, repo: Path) -> int:
    """Fail the step when a new test fails for the wrong reason (AC10), before test review."""
    result = red_check(repo, project, base=github.pull_request(pr).base_sha)
    if result.passed:
        return 0
    lines = "\n".join(f"- {problem}" for problem in result.problems)
    github.create_comment(pr, f"Red check failed. Fix these before `/review-tests`:\n\n{lines}")
    print(f"Red check failed:\n{lines}", file=sys.stderr)
    return 1


def _gate_refusal(
    step: str,
    github: GitHub,
    project: Project,
    pr: int,
    comments: list[Comment],
    *,
    owners: frozenset[str],
) -> str | None:
    """Why the step may not start yet, or None (AC8, AC12, AC24). Checked before Claude runs."""
    if step == "tests":
        approvals = [c for c in comments if _is_command(c.body, "/approve-spec")]
        if not any(is_owner_comment(c, owner) for c in approvals for owner in owners):
            ignored = "".join(
                f" (ignored /approve-spec from {c.author}: {_not_owner_reason(c)})"
                for c in approvals
            )
            return f"Waiting for the owner's /approve-spec on PR {pr}.{ignored}"
    if step == "implement":
        open_ids = _open_blocking_tests(github, project, pr)
        if open_ids:
            return f"Blocking test findings still open: {', '.join(open_ids)}. Triage them first."
    return None


def _not_owner_reason(comment: Comment) -> str:
    return "posted by Claude" if CLAUDE_FOOTER.search(comment.body) else "not the owner"


def _is_command(body: str, command: str) -> bool:
    lines = body.strip().splitlines()
    return bool(lines) and lines[0].strip() == command


def _result(stdout: str) -> dict[str, Any] | None:
    try:
        data: Any = json.loads(stdout)
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and cast(dict[str, Any], data).get("type") == "result":
        return cast(dict[str, Any], data)
    return None


def _open_blocking_tests(github: GitHub, project: Project, pr: int) -> list[str]:
    """Ids of blocking test-review findings that are not closed yet."""
    for _, body in github.list_comments(pr):
        ledger = Ledger.from_comment(body, project=project.id)
        if ledger is not None:
            return [
                f.id
                for f in ledger.findings
                if f.id.startswith("T")
                and f.blocking
                and f.status not in ("resolved", "dismissed", "deferred")
            ]
    return []


def _run_claude(command: list[str], env: dict[str, str]) -> str:
    completed = subprocess.run(  # noqa: S603 (fixed command, no shell)
        command, env={**os.environ, **env}, capture_output=True, text=True, check=False
    )
    return completed.stdout


def trusted_accounts(project: Project) -> frozenset[str]:
    """Bots plus the owner, whose login is in the environment variable the settings name."""
    owner = os.environ.get(project.owner_variable, "")
    return BOTS | frozenset([owner] if owner else [])


def client_for(project: Project) -> GitHubClient:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Set GITHUB_TOKEN (for example GITHUB_TOKEN=$(gh auth token)).", file=sys.stderr)
        sys.exit(2)
    return GitHubClient(token=token, repository=project.repository)


def main() -> None:
    if len(sys.argv) != 3 or not sys.argv[2].isdigit():
        print("Usage: harness-step <step> <pr>", file=sys.stderr)
        sys.exit(2)
    try:
        project = load_project(Path.cwd())
        github = client_for(project)
        code = run_step(
            sys.argv[1],
            int(sys.argv[2]),
            project=project,
            github=github,
            claude=_run_claude,
            trusted=trusted_accounts(project),
            repo=Path.cwd(),
        )
    except (ProjectConfigError, GitHubError) as error:
        print(error, file=sys.stderr)
        code = 1
    sys.exit(code)
