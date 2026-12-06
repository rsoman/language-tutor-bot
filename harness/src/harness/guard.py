"""Decides whether a role may make a tool call (plan "Guardrails")."""

from dataclasses import dataclass
from typing import Any

from harness.project import Project


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""


def decide(role: str | None, tool_name: str, tool_input: dict[str, Any], project: Project) -> Decision:
    raise NotImplementedError
