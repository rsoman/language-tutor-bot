"""Project settings, read from .harness/project.toml (plan "Project data")."""

from dataclasses import dataclass
from pathlib import Path


class ProjectConfigError(Exception):
    """The project's settings are missing or invalid."""


@dataclass(frozen=True)
class Project:
    root: Path
    id: str
    repository: str
    owner_variable: str
    model: str
    forbidden: tuple[str, ...]
    owner_only: tuple[str, ...]
    tests: tuple[str, ...]
    role_writes: dict[str, tuple[str, ...]]
    caps: dict[str, int]


def load_project(root: Path) -> Project:
    raise NotImplementedError
