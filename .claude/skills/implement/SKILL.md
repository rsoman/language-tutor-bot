---
name: implement
description: Make the frozen failing tests pass, test by test, in commits that name their ACs. Usage /implement <pr>.
---

Act as the engineer: follow `.claude/agents/engineer.md`. Spec 014 AC12, AC13; plan C18 to C20, C24.
`harness-step` has already checked that no blocking `T` finding is open.

1. Read the spec, the plan and the frozen tests. Run the failing tests.
2. Make one pass with the smallest change; add unit tests for internal logic as you go (new tests
   are fine; frozen ones may not change); refactor while green. Repeat.
3. Commit per AC or small group: `Implement AC4-AC6: <what>`.
4. A frozen test looks wrong? Post a test dispute (which test, why, the proposed change), stop.
5. Update the `docs/system/` pages the plan names (v1.1). Run the pre-push checks and 80% changed-
   lines coverage. Fill in the PR template.
6. Over about 400 changed lines with no reason given: post a proposed stacked split, do not mark
   ready. Otherwise push and mark the PR ready.
