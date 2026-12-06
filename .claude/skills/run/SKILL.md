---
name: run
description: Run the pipeline on an issue or PR until the next owner gate, one harness step at a time. Usage /run <issue or pr>. For the owner's own session.
---

Spec 014 AC27; plan C23, C36, C45. Run only in the owner's session (no `HARNESS_ROLE`).

1. Read the state: open or closed, labels, the ledger (`harness-ledger show`), run records.
2. Closed or merged PR, or an issue labelled `ai:needs-human`: run nothing; say why.
3. Issue with no PR: `uv run --project harness harness-step spec <issue>`, or `bug` if labelled
   `bug`.
4. PR: pick the next step from the pipeline in `docs/plans/014-harness-v1.md` (`tests`,
   `review-tests`, `triage`, `implement`, `review`, `qa`, `triage`, `fix`, `walkthrough`) and run
   it with `uv run --project harness harness-step <step> <pr>`. Repeat until a gate.
5. Gates stop the run: `/approve-spec` (and `/approve-design` for screens), disputes (`/uphold`
   or `/dismiss`), `ai:stuck` (`/fix`, take over, or close), and the merge itself. Say which gate
   and what the owner should do.
6. Label `ai:ready-to-merge` only when no blocking finding or dispute is open and the
   `harness/walkthrough` status is green.
