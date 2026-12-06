"""Step definitions for features/red_check.feature (spec 014 AC10). Runs real pytest."""

import json
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from harness.project import load_project
from harness.redcheck import red_check
from harness.step import run_step
from tests.conftest import git
from tests.fakes import BOT, FakeGitHub

scenarios("red_check.feature")

TRUSTED = frozenset({BOT, "the-owner"})
RUNNER = f"""
[[runners]]
prefix = "tests/"
cwd = "."
command = [{json.dumps(sys.executable)}, "-m", "pytest", "-q", "-p", "no:cacheprovider", "{{path}}"]
junit = ["--junitxml", "{{junit}}"]
"""
BODIES = {
    "fails an assertion": "def test_it():\n    assert 1 == 2\n",
    "hits a stub that raises NotImplementedError": (
        "def stub():\n    raise NotImplementedError\n\n\ndef test_it():\n    stub()\n"
    ),
    "already passes": "def test_it():\n    assert True\n",
    "fails on a missing import": "import not_a_module_xyz\n\n\ndef test_it():\n    assert False\n",
    "uses a fixture that does not exist": "def test_it(no_such_fixture):\n    assert False\n",
    "fails with a TypeError": "def test_it():\n    len(5)\n",
    "is skipped": "import pytest\n\n\n@pytest.mark.skip\ndef test_it():\n    assert False\n",
}


@pytest.fixture
def state(git_repo: Path) -> dict[str, object]:
    settings = git_repo / ".harness" / "project.toml"
    settings.write_text(settings.read_text(encoding="utf-8") + RUNNER, encoding="utf-8")
    git(git_repo, "add", "-A")
    git(git_repo, "commit", "-q", "-m", "base")
    return {"repo": git_repo, "base": git(git_repo, "rev-parse", "HEAD")}


def _repo(state: dict[str, object]) -> Path:
    repo = state["repo"]
    assert isinstance(repo, Path)
    return repo


def _write(repo: Path, path: str, body: str, message: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@given(parsers.parse('a test file "{path}" that already passes, committed before the PR'))
def old_test(state: dict[str, object], path: str) -> None:
    _write(_repo(state), path, BODIES["already passes"], "old test")
    state["base"] = git(_repo(state), "rev-parse", "HEAD")


@given(parsers.parse('a new test file "{path}" whose test {behaviour}'))
def new_test(state: dict[str, object], path: str, behaviour: str) -> None:
    _write(_repo(state), path, BODIES[behaviour], f"Red: {behaviour}")


@given(parsers.parse('the PR adds a test "{name}" that {behaviour} to "{path}"'))
def extend_test(state: dict[str, object], name: str, behaviour: str, path: str) -> None:
    repo = _repo(state)
    assertion = "assert 1 == 2" if behaviour == "fails an assertion" else "assert True"
    body = (repo / path).read_text(encoding="utf-8") + f"\n\ndef {name}():\n    {assertion}\n"
    _write(repo, path, body, f"Red: {name}")


@then(parsers.parse('the red check does not name "{text}"'))
def red_does_not_name(state: dict[str, object], text: str) -> None:
    problems = "\n".join(getattr(state["result"], "problems", []))
    assert f".{text}:" not in problems and f"::{text}:" not in problems, problems


@given(
    parsers.parse(
        'a test file "{path}" with class "{cls}" whose "{name}" passes, committed before the PR'
    )
)
def old_class(state: dict[str, object], path: str, cls: str, name: str) -> None:
    _write(_repo(state), path, f"class {cls}:\n    def {name}(self):\n        assert True\n", "old")
    state["base"] = git(_repo(state), "rev-parse", "HEAD")


@given(parsers.parse('the PR adds class "{cls}" whose "{name}" already passes to "{path}"'))
def new_class(state: dict[str, object], cls: str, name: str, path: str) -> None:
    repo = _repo(state)
    body = (repo / path).read_text(encoding="utf-8")
    body += f"\n\nclass {cls}:\n    def {name}(self):\n        assert True\n"
    _write(repo, path, body, f"Red: {cls}")


@when("the red check runs on the PR's new tests")
def run_red_check(state: dict[str, object]) -> None:
    repo = _repo(state)
    state["result"] = red_check(repo, load_project(repo), base=str(state["base"]))


@then("the red check passes")
def red_passes(state: dict[str, object]) -> None:
    result = state["result"]
    assert getattr(result, "passed", None) is True, getattr(result, "problems", None)


@then(parsers.parse('the red check fails, naming "{first}" and "{second}"'))
def red_fails_naming_two(state: dict[str, object], first: str, second: str) -> None:
    result = state["result"]
    assert getattr(result, "passed", None) is False
    text = "\n".join(getattr(result, "problems", []))
    assert first in text and second in text, text


@then(parsers.re(r'the red check fails, naming "(?P<text>[^"]+)"$'))
def red_fails_naming(state: dict[str, object], text: str) -> None:
    result = state["result"]
    assert getattr(result, "passed", None) is False
    assert text in "\n".join(getattr(result, "problems", []))


class FakeClaude:
    def __call__(self, command: list[str], env: dict[str, str]) -> str:
        return json.dumps({"type": "result", "subtype": "success", "num_turns": 3})


@given("Claude finishes the tests step with the owner's approval", target_fixture="github")
def approved(state: dict[str, object]) -> FakeGitHub:
    github = FakeGitHub(head_sha=git(_repo(state), "rev-parse", "HEAD"))
    github.base_sha = str(state["base"])
    github.post_as("the-owner", "/approve-spec")
    return github


@when(parsers.parse('the owner runs "harness-step tests {pr:d}" in the repository'))
def step_in_repo(
    github: FakeGitHub, state: dict[str, object], capsys: pytest.CaptureFixture[str], pr: int
) -> None:
    repo = _repo(state)
    state["exit"] = run_step(
        "tests",
        pr,
        project=load_project(repo),
        github=github,
        claude=FakeClaude(),
        trusted=TRUSTED,
        repo=repo,
    )
    state["stderr"] = capsys.readouterr().err


@then(parsers.parse('the step fails, naming "{text}"'))
def step_fails(state: dict[str, object], text: str) -> None:
    assert state["exit"] != 0
    assert text in str(state["stderr"])


@then(parsers.parse('PR {pr:d} has a comment mentioning "{text}"'))
def comment_mentions(github: FakeGitHub, text: str) -> None:
    assert any(text in comment.body for comment in github.stored)
