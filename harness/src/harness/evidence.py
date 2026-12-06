"""Evidence check (plan "Keeping the loop deterministic", spec 014 AC16, AC19)."""

from harness.ledger import Finding


def admit(finding: Finding, *, round_number: int, changed: dict[str, list[tuple[int, int]]]) -> Finding:
    raise NotImplementedError
