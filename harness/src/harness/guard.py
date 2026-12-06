"""Decides whether a role may make a tool call (plan "Guardrails", spec 014 AC29).

Rules, in order:
1. No role (the owner's own session): everything is allowed.
2. Tools that only read are always allowed.
3. An unknown role may not write at all.
4. File writes must stay inside the role's areas, never in a forbidden or owner-only path.
   Outside the repository only the system temp folder is allowed (QA's scratch scripts).
5. Shell commands are checked, best effort, for writes into forbidden paths. CI's test guard
   and the owner's review are the backstop.
"""

import re
import shlex
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from harness.paths import matches
from harness.project import Project

FILE_WRITE_TOOLS = {
    "Write": "file_path",
    "Edit": "file_path",
    "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
# Commands that only read: they may name protected paths but not redirect into them.
READ_ONLY = {
    "cat",
    "head",
    "tail",
    "less",
    "more",
    "grep",
    "rg",
    "ls",
    "wc",
    "diff",
    "file",
    "stat",
    "tree",
    "echo",
    "printf",
    "pwd",
}
# Programs that run inline code given with -c or -e.
# An agent that could change or drop this variable could leave its role (and the guard).
ROLE_VARIABLE = "HARNESS_ROLE"
INTERPRETERS = {"python", "python3", "bash", "sh", "zsh", "node", "perl", "ruby"}
# Command separators: && || ; | & and newlines, except the & and | inside >&, >| and &>.
SEGMENT = re.compile(r"&&|\|\||;|(?<![>&])\||(?<!>)&(?!>)|\n")
# Merge calls through the API, wherever they appear in a command (GraphQL or REST).
MERGE_API = re.compile(r"pulls/[^/\s]+/merge\b|auto_?merge|mergepullrequest", re.IGNORECASE)
# git push options that push every branch, main included, without naming it.
ALL_BRANCHES = {"--all", "--mirror"}
# Owner commands (gates and finding judgements). A role may not post them (AC12, AC24).
OWNER_COMMAND = re.compile(
    r"(?<![\w/.-])/(?:approve-spec|approve-design|uphold|dismiss|allow-test-change"
    r"|allow-protected-change)\b|\b(?:in)?valid\s+[RQ]\d+\b"
)
EXPANSION = re.compile(r"[$*?\[~{]")
# Command substitution runs a hidden command anywhere in a line: always blocked.
SUBSTITUTION = re.compile(r"\$\(|`")
# Redirects: >, >>, 2>, >&, >|, &>, &>>. The & and | inside them are not separators (SEGMENT).
REDIRECT = re.compile(r"(?:^|[^<0-9&>])(?:&>>?|\d*>>?[&|]?)\s*('[^']*'|\"[^\"]*\"|[^\s;&|]+)")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""


ALLOW = Decision(allowed=True)


def decide(
    role: str | None, tool_name: str, tool_input: dict[str, Any], project: Project
) -> Decision:
    if role is None:
        return ALLOW
    if tool_name in FILE_WRITE_TOOLS:
        target = tool_input.get(FILE_WRITE_TOOLS[tool_name])
        if not isinstance(target, str) or not target:
            return Decision(False, f"{tool_name} call has no file path.")
        return _check_write(role, Path(target), project)
    if tool_name == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            return Decision(False, "Bash call has no command.")
        return _check_command(role, command, project)
    return ALLOW


def _check_write(role: str, target: Path, project: Project) -> Decision:
    if role not in project.role_writes:
        return Decision(False, f"Unknown role '{role}': writes are blocked.")
    relative = _relative(target, project.root)
    if relative is None:
        if _inside(target, Path(tempfile.gettempdir())):
            return ALLOW
        return Decision(False, f"{role} may not write outside the repository: {target}")
    forbidden = matches(relative, project.forbidden)
    if forbidden:
        return Decision(False, f"No role may write {forbidden} (harness, settings or rules).")
    owner_only = matches(relative, project.owner_only)
    if owner_only:
        return Decision(False, f"{owner_only} is owner-only work; {role} may not write it.")
    if matches(relative, project.role_writes[role]) is None:
        areas = ", ".join(project.role_writes[role]) or "nothing tracked"
        return Decision(False, f"{role} may write only: {areas}. Blocked: {relative}")
    return ALLOW


def _check_command(role: str, command: str, project: Project) -> Decision:
    """Best-effort shell check; when in doubt it blocks (AC29).

    Each segment (split on ;, &&, ||, |, & and newlines) is checked from the folder the earlier
    `cd`s lead to:
    - interpreters with inline code (python -c, bash -c, node -e...) are blocked if the code
      names a protected path at all;
    - command substitution, $(...) or backticks, is always blocked;
    - read-only commands (cat, grep, ls...) and the harness's own commands may name
      protected paths, but may not redirect output into them;
    - any other command is blocked if any of its words points into a protected path;
    - no command may mention HARNESS_ROLE, so an agent cannot drop its own role;
    - no command may merge a PR or push to main (AC24);
    - no command may post an owner command such as /approve-spec (AC12).
    """
    if role not in project.role_writes:
        return Decision(False, f"Unknown role '{role}': commands are blocked.")
    if ROLE_VARIABLE in command:
        return Decision(False, f"Commands may not touch {ROLE_VARIABLE}: the role is fixed.")
    if OWNER_COMMAND.search(command):
        return Decision(False, "Owner commands are the owner's alone (AC12): blocked for roles.")
    if MERGE_API.search(command):
        return Decision(False, "Only the owner merges (AC24): merge API calls are blocked.")
    if SUBSTITUTION.search(command):
        return Decision(False, "Command substitution ($(...) or backticks) is blocked.")
    cwd = project.root
    for segment in SEGMENT.split(command):
        try:
            words = shlex.split(segment)
        except ValueError:
            return Decision(False, "Cannot parse the command; blocked to be safe.")
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            cwd = (cwd / words[1]).resolve()
            continue
        if _merges(words):
            return Decision(False, "Only the owner merges (AC24): merge and push to main blocked.")
        hit = _protected_word(words, segment, cwd, project)
        if hit:
            return Decision(False, f"Command may write a protected path: {hit}")
    return ALLOW


def _merges(words: list[str]) -> bool:
    """`gh ... pr merge` or `git ... push` to main, whatever options sit in between (AC24)."""
    program = Path(words[0]).name
    if program == "gh":
        return "pr" in words and "merge" in words[words.index("pr") + 1 :]
    if program == "git" and "push" in words:
        refs = words[words.index("push") + 1 :]
        return any(ref in ALL_BRANCHES or _names_main(ref) for ref in refs)
    return False


def _names_main(ref: str) -> bool:
    target = ref.lstrip("+").rsplit(":", 1)[-1].removeprefix("refs/").removeprefix("heads/")
    return target == "main"


def _protected_word(words: list[str], segment: str, cwd: Path, project: Project) -> str | None:
    for target in REDIRECT.findall(segment):
        clean = target.strip("'\"")
        # The guard cannot expand $VARS, ~ or globs, so a target using them is blocked.
        if EXPANSION.search(clean) or _is_protected(clean, cwd, project):
            return target
    program = Path(words[0]).name
    if program in INTERPRETERS and any(flag in words for flag in ("-c", "-e")):
        script = " ".join(words[1:])
        return next((name for name in _protected_names(project) if _mentions(script, name)), None)
    if program in READ_ONLY or _is_harness_command(words):
        return None
    return next((word for word in words[1:] if _is_protected(word, cwd, project)), None)


def _is_protected(word: str, cwd: Path, project: Project) -> bool:
    relative = _relative(Path(word) if word.startswith("/") else cwd / word, project.root)
    return relative is not None and matches(relative, project.forbidden) is not None


def _protected_names(project: Project) -> list[str]:
    """Literal stems of the forbidden patterns: 'harness/' -> 'harness', '.env*' -> '.env'."""
    return [pattern.split("*")[0].rstrip("/") for pattern in project.forbidden]


def _mentions(script: str, name: str) -> bool:
    return re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-])", script) is not None


def _is_harness_command(words: list[str]) -> bool:
    """`uv run harness-ledger ...` and friends: agents call these; they check their own input."""
    return words[0] == "uv" and any(word.startswith("harness-") for word in words)


def _relative(target: Path, root: Path) -> str | None:
    resolved = (root / target).resolve() if not target.is_absolute() else target.resolve()
    try:
        return resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def _inside(target: Path, folder: Path) -> bool:
    try:
        target.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True
