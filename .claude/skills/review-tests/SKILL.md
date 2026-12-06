---
name: review-tests
description: Review scenarios, tests and the plan against the spec's ACs before any code exists. Usage /review-tests <pr>.
---

Act as the lead engineer: follow `.claude/agents/lead-engineer.md`. Spec 014 AC11; plan C17.

1. Read the spec ACs, the plan, the `.feature` files, the tests and the red evidence.
2. For each AC: is there a scenario that really tests it (not just a tag)? Negative and edge ACs
   covered? Assertions on observable behaviour, wording matching the AC, thin steps, deterministic,
   `testing.md` followed? Does the contract make sense?
3. Post one comment: an AC coverage table (AC, scenarios, verdict), then findings `T1`, `T2`...
   ending with `<!-- harness-test-review v1 project=<id> blocking=<n> nonblocking=<m> -->`
   (`<id>` from `.harness/project.toml`).
4. Hand the findings to the ledger: `uv run --project harness harness-ledger add <pr>` with a JSON
   list on stdin (fields as in `harness/src/harness/ledger.py` `Finding`).
