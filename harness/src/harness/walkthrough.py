"""harness-walkthrough-check: the walkthrough gate (spec 014 AC23, plan check C22).

    uv run harness-walkthrough-check --pr <n>      (CI, on every PR)

On a PR labelled owner:ai it passes only if the bots or the owner posted a walkthrough marker for
the PR's current head commit: <!-- harness-walkthrough v1 project=<id> head=<sha> -->. Any push
after the walkthrough needs a fresh one. PRs without owner:ai pass. The check blocks merging only
once the owner marks it required in branch protection.
"""

import argparse
import sys
from pathlib import Path

from harness.github import GitHub, GitHubError
from harness.markers import read_markers
from harness.project import ProjectConfigError, load_project

AI_LABEL = "owner:ai"


def check_walkthrough(github: GitHub, *, pr: int, project: str, trusted: frozenset[str]) -> int:
    pull = github.pull_request(pr)
    if AI_LABEL not in pull.labels:
        print(f"PR {pr} is not labelled {AI_LABEL}: no walkthrough needed.")
        return 0
    heads = {
        str(marker.fields["head"])
        for comment in github.comments(pr)
        if comment.author in trusted
        for marker in read_markers(comment.body, kind="walkthrough", project=project)
    }
    if pull.head_sha in heads:
        print(f"Walkthrough found for head {pull.head_sha[:7]}.")
        return 0
    print(
        f"No walkthrough for the current head {pull.head_sha[:7]}. Run /walkthrough {pr} "
        "after the last push.",
        file=sys.stderr,
    )
    return 1


def main() -> None:
    from harness.step import client_for, trusted_accounts

    parser = argparse.ArgumentParser(prog="harness-walkthrough-check")
    parser.add_argument("--pr", type=int, required=True)
    args = parser.parse_args()
    try:
        project = load_project(Path.cwd())
        code = check_walkthrough(
            client_for(project),
            pr=args.pr,
            project=project.id,
            trusted=trusted_accounts(project),
        )
    except (ProjectConfigError, GitHubError) as error:
        print(error, file=sys.stderr)
        code = 1
    sys.exit(code)
