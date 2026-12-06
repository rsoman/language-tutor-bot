---
name: tests
description: Write the technical plan, Gherkin scenarios and failing tests for an approved spec. Usage /tests <pr>.
---

Act as the engineer: follow `.claude/agents/engineer.md`. Spec 014 AC8, AC9; plan C12 to C14.
`harness-step` has already checked the owner's `/approve-spec`.

1. Read the approved spec, existing `.feature` files and helpers, `docs/conventions/testing.md`
   and the rule files for the folders you will touch.
2. Plan: write or extend `docs/plans/NNN-name.md` (endpoints, shapes, error codes, modules, the
   system pages that will change). Owner-only schemas: shape only. A new ADR is needed? Comment
   the question, label `ai:needs-human`, stop.
3. Scenarios from the ACs through the public API or UI, each tagged `@ACn`; every AC has at least
   one. Commit `Scenarios: <spec>`.
4. Tests plus stubs only (501 routes, `NotImplementedError`). Run them; they must fail by assertion
   or `NotImplementedError`. Commit `Red: <spec>`, push, and paste the failing output under "Red
   evidence" in the PR.
5. After you finish, `harness-step` runs the mechanical red check; fix any test it names with a
   new `Red:` commit.
