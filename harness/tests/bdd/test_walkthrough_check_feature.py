"""Step definitions for features/walkthrough_check.feature (spec 014 AC23)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from harness.walkthrough import check_walkthrough
from tests.fakes import BOT, FakeGitHub

scenarios("walkthrough_check.feature")

TRUSTED = frozenset({BOT, "the-owner"})


@pytest.fixture
def state() -> dict[str, object]:
    return {}


@given(parsers.parse('PR {pr:d} with head "{head}" labelled "{label}"'), target_fixture="github")
def pr_with_label(pr: int, head: str, label: str) -> FakeGitHub:
    return FakeGitHub(head_sha=head, labels=[] if label == "none" else [label])


@given("no walkthrough comment")
def no_walkthrough(github: FakeGitHub) -> None:
    github.post_as(BOT, "Looks good.")


@given(parsers.parse('a walkthrough comment by "{author}" for head "{head}"'))
@when(parsers.parse('a walkthrough comment by "{author}" for head "{head}" is added'))
def walkthrough_by(github: FakeGitHub, author: str, head: str) -> None:
    github.post_as(
        author, f"Walkthrough\n<!-- harness-walkthrough v1 project=example head={head} -->"
    )


@given(parsers.parse('a walkthrough comment of project "{other}" for head "{head}"'))
def walkthrough_other(github: FakeGitHub, other: str, head: str) -> None:
    github.post_as(BOT, f"<!-- harness-walkthrough v1 project={other} head={head} -->")


@when(parsers.parse("the walkthrough check runs on PR {pr:d}"))
def run_check(github: FakeGitHub, state: dict[str, object], pr: int) -> None:
    state["exit"] = check_walkthrough(github, pr=pr, project="example", trusted=TRUSTED)


@then("the check fails")
def check_fails(state: dict[str, object]) -> None:
    assert state["exit"] == 1


@then("the check passes")
def check_passes(state: dict[str, object]) -> None:
    assert state["exit"] == 0


@then(parsers.parse('commit "{sha}" has status "{context}" set to "{value}"'))
def has_status(github: FakeGitHub, sha: str, context: str, value: str) -> None:
    assert github.statuses[-1][:3] == (sha, value, context)
