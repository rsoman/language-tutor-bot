"""Machine-readable markers in PR comments: <!-- harness-<kind> v1 project=<id> k=v ... -->."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Marker:
    kind: str
    project: str
    fields: dict[str, int | float | str]


def read_markers(text: str, *, kind: str, project: str) -> list[Marker]:
    raise NotImplementedError
