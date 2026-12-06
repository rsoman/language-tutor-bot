"""Checks on the team's own files: agents, command skills, issue forms (spec 014 AC2, AC24, AC36).

These read the real repository files, not the example project, because the files themselves are
what the ACs are about. Plan checks C6, C112 and C113.
"""

import re
from pathlib import Path

import pytest

from harness.guard import decide
from harness.project import load_project

ROOT = Path(__file__).resolve().parents[2]
ROLES = ("product-owner", "designer", "engineer", "lead-engineer", "qa")
COMMANDS = (
    "issue", "spec", "tests", "review-tests", "implement", "review", "qa", "triage", "fix", "bug",
    "walkthrough", "run",
)  # fmt: skip
MERGE = re.compile(r"gh pr merge|/merge\b|merge_method|auto_?merge|mergePullRequest", re.IGNORECASE)


@pytest.mark.parametrize("role", ROLES)
def test_each_role_has_an_agent_file_with_its_writing_rules(role: str) -> None:
    text = (ROOT / ".claude" / "agents" / f"{role}.md").read_text(encoding="utf-8")
    assert f"name: {role}" in text
    assert "## How I write" in text  # C112


@pytest.mark.parametrize("command", COMMANDS)
def test_each_command_has_a_skill(command: str) -> None:
    text = (ROOT / ".claude" / "skills" / command / "SKILL.md").read_text(encoding="utf-8")
    assert f"name: {command}" in text


def test_no_agent_skill_or_workflow_can_merge() -> None:
    """C113: nothing the team runs grants or calls a merge."""
    files = [
        *(ROOT / ".claude").rglob("*.md"),
        *(ROOT / ".github" / "workflows").glob("*.yml"),
    ]
    offenders = [str(f.relative_to(ROOT)) for f in files if MERGE.search(f.read_text("utf-8"))]
    assert offenders == []


@pytest.mark.parametrize(
    "command",
    [
        "gh pr merge 7 --squash",
        "gh api -X PUT repos/acme/example/pulls/7/merge",
        "git push origin HEAD:main",
        "git push origin main",
        "gh -R acme/example pr merge 7",
        "gh api graphql -f query='mutation{mergePullRequest(input:{}){id}}'",
        "gh api graphql -f query='mutation{enablePullRequestAutoMerge(input:{}){id}}'",
        "git push origin HEAD:refs/heads/main",
        "git push origin +main",
        "git push origin 'main'",
        'git push origin "HEAD:main"',
        "git push origin main;",
        "git -C . push origin main",
        "git -c user.name=x push origin main",
        "cd backend && git push origin HEAD:main",
        "git push --all origin",
        "git push --mirror origin",
        "git push origin heads/main",
    ],
)
def test_the_guard_blocks_merging_for_every_role(example_repo: Path, command: str) -> None:
    project = load_project(example_repo)
    for role in ("engineer", "lead-engineer", "qa", "product-owner"):
        assert not decide(role, "Bash", {"command": command}, project).allowed, (role, command)


@pytest.mark.parametrize(
    ("form", "required"),
    [
        ("feature.yml", ("who", "must_haves")),
        ("bug.yml", ("steps", "expected", "actual")),
    ],
)
def test_issue_forms_require_the_essential_fields(form: str, required: tuple[str, ...]) -> None:
    """C6: each essential field's block says `required: true` (read as text: no YAML library)."""
    text = (ROOT / ".github" / "ISSUE_TEMPLATE" / form).read_text(encoding="utf-8")
    blocks = re.split(r"\n  - type: ", text)
    for field in required:
        block = next((b for b in blocks if re.search(rf"\n    id: {field}\n", b)), "")
        assert "required: true" in block, f"{form}: {field} is not required"


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin feature/main-menu",
        "git push origin main2",
        "git push origin feature/merge-fix",
        "gh pr create --title 'merge main into branch'",
    ],
)
def test_the_guard_allows_branch_names_that_contain_main_or_merge(
    example_repo: Path, command: str
) -> None:
    assert decide("engineer", "Bash", {"command": command}, load_project(example_repo)).allowed


@pytest.mark.parametrize(
    "command",
    ["echo hi > ${PWD}/harness/x", "echo hi > $HOME/../x", "echo hi >h*/x"],
)
def test_redirect_targets_with_expansion_are_blocked(example_repo: Path, command: str) -> None:
    """Promised on #60: the guard cannot expand variables or globs, so it blocks them."""
    assert not decide("engineer", "Bash", {"command": command}, load_project(example_repo)).allowed
