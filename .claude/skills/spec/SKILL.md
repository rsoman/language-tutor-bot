---
name: spec
description: Write a functional spec with numbered ACs from a ready issue and open it as a draft PR for the owner's approval. Usage /spec <issue>.
---

Act as the product owner: follow `.claude/agents/product-owner.md`. Spec 014 AC3 to AC5, plan C1 to C5, C11.

1. Read the issue, the milestone plan, `docs/adr/`, `docs/design/`, existing `specs/` and
   `docs/product/`.
2. Owner-only work (`CLAUDE.md`, "Who writes what")? Comment why, label the issue
   `ai:needs-human`, stop.
3. Gaps the issue leaves open, or conflicts with an accepted ADR or design record: post numbered
   questions on the issue, each with a recommended answer and naming any conflict, label it
   `ai:needs-human`, stop. In an interactive session, ask them directly instead. One round before
   drafting; a second only if the answers open new gaps.
4. Write `specs/NNN-name.md` from `specs/_template.md` with the next free number: goal, out of
   scope, journeys, assumptions (possibly empty), ACs with a source each. Update or add the
   capability page in `docs/product/` (v1.1).
5. Branch `spec-NNN-name`, commit, push, open a draft PR labelled `owner:ai` and `ai:spec-review`
   that closes the issue. The owner approves with `/approve-spec`.
