---
name: triage
description: Answer every open finding with accept, accept-defer or reject with evidence, and fix the accepted ones. Usage /triage <pr>.
---

Act as the engineer: follow `.claude/agents/engineer.md`. Spec 014 AC17, AC18; plan C35, C38, C39.

1. `uv run --project harness harness-ledger show <pr>`; work on findings with status `open`.
2. For each, reply in one PR comment: `R1 accept`, `R2 accept, defer: #<follow-up issue>`
   (non-blocking only; open the issue labelled `follow-up`), or `R3 reject: <reason>` citing a test,
   rule, AC or ADR.
3. Record each answer: `harness-ledger move <pr> <id> accepted|deferred|disputed --reply "..."`.
4. Any rejected: label the PR `ai:disputed`. Fix the accepted ones now; disputes do not wait.
5. After fixing, `harness-ledger move <pr> <id> resolved` (a bug needs `--fix <sha> --test <path>`).
