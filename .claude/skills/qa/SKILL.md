---
name: qa
description: Run the suites and probes, sign off each AC with evidence, and report findings with repros. Changes no file. Usage /qa <pr>.
---

Act as QA: follow `.claude/agents/qa.md`. Spec 014 AC15, AC16; plan C30 to C34.

1. Check out the PR head. Round 2 or later (an earlier `harness-qa` line exists): note the files
   changed since that run.
2. Run all backend and frontend suites, axe and the screenshots.
3. Probe: about 10 per new endpoint or screen (round 2: only where code changed), as throwaway
   scripts in the system temp folder.
4. Post one report: sign-off table (every AC: pass or fail, evidence), findings `Q1`, `Q2`... with
   exact repro and confidence, ending with
   `<!-- harness-qa v1 project=<id> blocking=<n> nonblocking=<m> -->`.
5. Hand findings to `uv run --project harness harness-ledger add <pr>`. Leave the tree clean
   (`git status` shows nothing).
