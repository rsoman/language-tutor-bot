"""Run records (plan "Run records and token usage", spec 014 AC31).

One marker per step run, posted by harness-step (or the workflow), never by an agent:
<!-- harness-run v1 project=<id> role=<role> step=<step> round=<n> harness=<hash> head=<sha>
     turns=<n> duration_s=<n> in=<n> out=<n> cache_read=<n> cache_write=<n> est_usd=<x>
     outcome=ok|stuck|error [freeze=<sha>] -->
Tokens come from the result message's modelUsage, which also counts subagents.
"""

import hashlib
from dataclasses import dataclass
from typing import Any, cast

from harness.github import Comment
from harness.markers import Marker, read_markers
from harness.project import Project

# Files whose content defines "which harness version ran" (plan: harness hash).
HASHED = (".claude/agents", ".claude/skills", ".claude/settings.json", ".harness/project.toml")


@dataclass(frozen=True)
class Usage:
    turns: int
    duration_s: int
    input: int
    output: int
    cache_read: int
    cache_write: int
    est_usd: float

    @staticmethod
    def from_result(result: dict[str, Any]) -> "Usage":
        totals = {
            "inputTokens": 0,
            "outputTokens": 0,
            "cacheReadInputTokens": 0,
            "cacheCreationInputTokens": 0,
        }
        models = cast(dict[str, dict[str, Any]], result.get("modelUsage") or {})
        for model in models.values():
            for key in totals:
                totals[key] += int(model.get(key, 0))
        return Usage(
            turns=int(result.get("num_turns", 0)),
            duration_s=round(int(result.get("duration_ms", 0)) / 1000),
            input=totals["inputTokens"],
            output=totals["outputTokens"],
            cache_read=totals["cacheReadInputTokens"],
            cache_write=totals["cacheCreationInputTokens"],
            est_usd=float(result.get("total_cost_usd") or 0.0),
        )


def outcome_of(result: dict[str, Any]) -> str:
    subtype = result.get("subtype")
    if subtype == "success":
        return "ok"
    if subtype == "error_max_turns":
        return "stuck"
    return "error"


def format_record(
    project: Project,
    *,
    role: str,
    step: str,
    round_number: int,
    harness: str,
    head: str,
    usage: Usage,
    outcome: str,
    freeze: str | None = None,
) -> str:
    parts = [
        f"project={project.id}",
        f"role={role}",
        f"step={step}",
        f"round={round_number}",
        f"harness={harness}",
        f"head={head or 'none'}",
        f"turns={usage.turns}",
        f"duration_s={usage.duration_s}",
        f"in={usage.input}",
        f"out={usage.output}",
        f"cache_read={usage.cache_read}",
        f"cache_write={usage.cache_write}",
        f"est_usd={usage.est_usd:.4f}",
        f"outcome={outcome}",
    ]
    if freeze:
        parts.append(f"freeze={freeze}")
    summary = f"Run record: `{step}` round {round_number} by {role}, {outcome}."
    return f"{summary}\n<!-- harness-run v1 {' '.join(parts)} -->"


def read_run_records(
    comments: list[Comment], *, project: str, trusted: frozenset[str]
) -> list[Marker]:
    """Run records in comment order, only from trusted accounts (bots and the owner)."""
    records: list[Marker] = []
    for comment in comments:
        if comment.author in trusted:
            records.extend(read_markers(comment.body, kind="run", project=project))
    return records


def harness_hash(project: Project, *, step: str) -> str:
    """Short hash of the agent, skill and settings files, plus the model and the step's cap."""
    digest = hashlib.sha256()
    for name in HASHED:
        path = project.root / name
        files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        for file in files:
            if file.is_file():
                digest.update(file.relative_to(project.root).as_posix().encode())
                digest.update(file.read_bytes())
    digest.update(f"{project.model}:{project.caps.get(step, 0)}".encode())
    return digest.hexdigest()[:12]
