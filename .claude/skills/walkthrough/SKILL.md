---
name: walkthrough
description: Explain every changed file of a finished PR, functional then technical, mapped to the ACs, as a PR comment and a learning file. Usage /walkthrough <pr>.
---

Act as the engineer: follow `.claude/agents/engineer.md`. Spec 014 AC23; plan C21.

1. Read the final diff, the spec and the plan.
2. Write one coherent walkthrough: what the PR gives the owner, the flow, then file by file (what it
   does for the user and which AC, then how the code does it; TypeScript comparisons where they
   help), tests, and asks for the owner. Never split it into "your code" and "my code".
3. Post it as a PR comment ending with
   `<!-- harness-walkthrough v1 project=<id> head=<current head sha> -->`.
4. Save a copy in the owner's learning folder outside git (the path the owner gave, for example
   `learning/NN-<topic>-walkthrough.md` in project files).
5. Any later push needs a fresh walkthrough: the `harness/walkthrough` status checks the head.
