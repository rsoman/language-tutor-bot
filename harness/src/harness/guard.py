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
# Shell words that write to the paths they name.
SHELL_WRITERS = {
    "mv",
    "cp",
    "rm",
    "tee",
    "touch",
    "mkdir",
    "rmdir",
    "ln",
    "chmod",
    "truncate",
    "install",
    "dd",
}
REDIRECT = re.compile(r"(?:^|[^<0-9&])\d*>>?\s*([^\s;&|]+)")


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
    if role not in project.role_writes:
        return Decision(False, f"Unknown role '{role}': commands are blocked.")
    targets = [match.group(1) for match in REDIRECT.finditer(command)]
    try:
        words = shlex.split(command)
    except ValueError:
        return Decision(False, "Cannot parse the command; blocked to be safe.")
    if any(word in SHELL_WRITERS for word in words) or _edits_in_place(words, command):
        targets.extend(words)
    for word in targets:
        relative = _relative(project.root / word, project.root)
        if relative and matches(relative, project.forbidden):
            return Decision(False, f"Command writes into a protected path: {word}")
    return ALLOW


def _edits_in_place(words: list[str], command: str) -> bool:
    sed_in_place = "sed" in words and any(word.startswith("-i") for word in words)
    return sed_in_place or "git checkout --" in command or "git restore" in command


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
