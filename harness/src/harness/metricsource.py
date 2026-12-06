"""Reads what harness-metrics needs from GitHub. Stub for the red commit."""

from harness.github import GitHubClient
from harness.metrics import PrRecord


class GitHubMetricsSource:
    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    def metric_prs(self) -> list[PrRecord]:
        raise NotImplementedError

    def escaped_defect_bodies(self) -> list[str]:
        raise NotImplementedError
