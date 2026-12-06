"""Mechanical red check (spec 014 AC10, plan checks C15 and C16).

After `/tests`, every test file the PR changed is run once, with a JUnit XML report. Each test
must fail for the right reason before the lead engineer reviews it:
- good red: an assertion failure (a wrong status such as 501 shows up as one) or
  NotImplementedError from a stub;
- bad red: an error outside the test body (import, collection, fixture), any other exception, a
  skip, or a test that already passes.
In a test file the PR only extends, tests that existed at the base commit are not judged (they are
listed by running the file once in a temporary checkout of base). The commands come from the
project's [[runners]] (owner's settings), never from an agent.
"""

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from harness.project import Project, Runner

GOOD_FAILURES = ("AssertionError", "NotImplementedError")
# pytest reports a bare assert as "assert 1 == 2"; vitest as "expected ... to ...".
ASSERTION_TEXT = re.compile(r"^(assert |expected )", re.IGNORECASE)
TEST_FILE = re.compile(r"(^|/)(test_[^/]*\.py|[^/]*\.test\.tsx?)$")


@dataclass(frozen=True)
class RedResult:
    passed: bool
    problems: tuple[str, ...]


def red_check(repo: Path, project: Project, *, base: str) -> RedResult:
    files = changed_test_files(repo, base)
    if not files:
        return RedResult(False, ("The PR has no new tests to check (no new tests).",))
    problems: list[str] = []
    for path, status in files:
        runner = next((r for r in project.runners if path.startswith(r.prefix)), None)
        if runner is None or not runner.junit:
            problems.append(f"{path}: no runner with a JUnit report in the project settings")
            continue
        # In a file the PR only extends, tests that already existed at base are not judged.
        existing: set[str] = _tests_at(repo, runner, path, base) if status == "M" else set()
        report = _report(repo, runner, path)
        if report is None:
            problems.append(f"{path}: the runner wrote no test report (error before any test ran)")
            continue
        problems += [
            f"{path}::{name}: {reason}" for name, reason in classify(report) if name not in existing
        ]
    return RedResult(not problems, tuple(problems))


def changed_test_files(repo: Path, base: str) -> list[tuple[str, str]]:
    """(path, A or M) for test files added or changed since base; deleted ones left out."""
    lines = _git(repo, "diff", "--name-status", "--diff-filter=AM", f"{base}..HEAD").splitlines()
    pairs = [(line.split("\t")[1], line.split("\t")[0]) for line in lines if "\t" in line]
    return sorted((path, status) for path, status in pairs if TEST_FILE.search(path))


def _tests_at(repo: Path, runner: Runner, path: str, base: str) -> set[str]:
    """Names of the tests in this file at base, from a run in a temporary checkout."""
    with tempfile.TemporaryDirectory() as folder:
        checkout = Path(folder) / "base"
        _git(repo, "worktree", "add", "--detach", "-q", str(checkout), base)
        try:
            report = _report(checkout, runner, path)
        finally:
            _git(repo, "worktree", "remove", "--force", str(checkout))
    if report is None:
        return set()
    root = ElementTree.fromstring(report)  # noqa: S314 (report written by our own test run)
    return {_test_id(case) for case in root.iter("testcase")}


def _report(checkout: Path, runner: Runner, path: str) -> str | None:
    """Run one test file with a JUnit report and return the report, or None if none was written."""
    cwd = checkout / runner.cwd
    relative = (checkout / path).relative_to(cwd).as_posix()
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.xml"
        command = [part.replace("{path}", relative) for part in runner.command]
        command += [part.replace("{junit}", str(report)) for part in runner.junit]
        subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
        return report.read_text(encoding="utf-8") if report.exists() else None


def classify(xml: str) -> list[tuple[str, str]]:
    """(test name, reason) for every test in a JUnit report that is not a good red."""
    root = ElementTree.fromstring(xml)  # noqa: S314 (report written by our own test run)
    bad: list[tuple[str, str]] = []
    for case in root.iter("testcase"):
        name = _test_id(case)
        reason = _bad_reason(case)
        if reason:
            bad.append((name, reason))
    return bad


def _test_id(case: ElementTree.Element) -> str:
    """Class and name, so test_it in two classes (or parametrised cases) stay apart."""
    classname, name = case.get("classname", ""), case.get("name", "?")
    return f"{classname}.{name}" if classname else name


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 (fixed git arguments, no shell)
        ["git", "-C", str(repo), *args],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _bad_reason(case: ElementTree.Element) -> str | None:
    error = case.find("error")
    if error is not None:
        return f"error outside the test body ({_summary(error)})"
    if case.find("skipped") is not None:
        return "skipped; a new test must run and fail"
    failure = case.find("failure")
    if failure is None:
        return "already passes; a new test must fail before the code exists"
    kind = failure.get("type", "")
    message = failure.get("message", "")
    if any(good in kind or message.startswith(good) for good in GOOD_FAILURES):
        return None
    if ASSERTION_TEXT.match(message):
        return None
    return f"fails for the wrong reason ({_summary(failure)})"


def _summary(element: ElementTree.Element) -> str:
    """The failure's message, or else the last line of its traceback, shortened."""
    lines = (element.text or "").strip().splitlines()
    text = element.get("message") or (lines[-1] if lines else "")
    return text.splitlines()[0][:200] if text else ""
