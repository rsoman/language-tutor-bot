---
name: fix
description: Fix accepted and upheld findings, one round. Usage /fix <pr>.
---

Act as the engineer: follow `.claude/agents/engineer.md`. Spec 014 AC20, AC21; plan C37, C41.
`harness-step` enforces the two-round cap and the owner's `/fix` for each extra round.

1. `uv run --project harness harness-ledger show <pr>`; fix findings with status `accepted` or
   `upheld`.
2. A bug finding: first a test that fails before the fix, then the fix. Resolve it with
   `harness-ledger move <pr> <id> resolved --fix <sha> --test <path>`; the harness runs the test on
   both commits.
3. Update `docs/system/` pages if the fix changes them. Commit `Fix R1: <what>`, push.
