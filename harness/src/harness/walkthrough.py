"""harness-walkthrough-check: the walkthrough gate (spec 014 AC23, plan check C22).

    uv run harness-walkthrough-check --pr <n>      (CI, on every PR)

On a PR labelled owner:ai it passes only if the bots or the owner posted a walkthrough marker for
the PR's current head commit: <!-- harness-walkthrough v1 project=<id> head=<sha> -->. Any push
after the walkthrough needs a fresh one. PRs without owner:ai pass. The result is posted as the
commit status `harness/walkthrough` on the head, so a run started by the walkthrough comment itself
can turn it green. It blocks merging only
once the owner marks that status required in branch protection.
"""

import argparse
import sys
from pathlib import Path

from harness.github import GitHub, GitHubError
from harness.markers import read_markers
from harness.project import ProjectConfigError, load_project

AI_LABEL = "owner:ai"
CONTEXT = "harness/walkthrough"


def check_walkthrough(github: GitHub, *, pr: int, project: str, trusted: frozenset[str]) -> int:
    pull = github.pull_request(pr)
    if AI_LABEL not in pull.labels:
        return _report(github, pull.head_sha, True, f"Not {AI_LABEL}: no walkthrough needed.")
    heads = {
        str(marker.fields["head"])
        for comment in github.comments(pr)
        if comment.author in trusted
        for marker in read_markers(comment.body, kind="walkthrough", project=project)
    }
    if pull.head_sha in heads:
        return _report(github, pull.head_sha, True, f"Walkthrough found for {pull.head_sha[:7]}.")
    message = f"No walkthrough for head {pull.head_sha[:7]}. Run /walkthrough {pr} after the push."
    return _report(github, pull.head_sha, False, message)


def _report(github: GitHub, sha: str, passed: bool, message: str) -> int:
    """Post the result as a commit status on the head (a comment can re-run the check)."""
    github.create_status(
        sha, state="success" if passed else "failure", context=CONTEXT, description=message
    )
    print(message, file=sys.stdout if passed else sys.stderr)
    return 0 if passed else 1


def main() -> None:
    from harness.step import client_for, trusted_accounts

    parser = argparse.ArgumentParser(prog="harness-walkthrough-check")
    parser.add_argument("--pr", type=int, required=True)
    args = parser.parse_args()
    try:
        project = load_project(Path.cwd())
        check_walkthrough(
            client_for(project),
            pr=args.pr,
            project=project.id,
            trusted=trusted_accounts(project),
        )
        # The commit status is the gate. The job itself stays green: a red job on the push would
        # stay red after the walkthrough comment turned the status green.
        code = 0
    except (ProjectConfigError, GitHubError) as error:
        print(error, file=sys.stderr)
        code = 1
    sys.exit(code)
