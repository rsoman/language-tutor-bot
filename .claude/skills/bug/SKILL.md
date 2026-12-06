---
name: bug
description: Triage a bug issue against the spec, reproduce it with a failing test, check the repro, then fix. Usage /bug <issue>.
---

Spec 014 AC25, AC26; plan C46 to C50.

1. As the lead engineer (`.claude/agents/lead-engineer.md`): find the spec and AC the bug breaks
   and post a triage comment naming them. None? Label the issue `ai:needs-spec`, say which spec it
   would change, stop.
2. As the engineer (`.claude/agents/engineer.md`): branch `bug-<issue>`, add a test tagged with
   the AC that reproduces the bug and fails; commit `Red: bug #<issue>`; open a draft PR labelled
   `owner:ai` and `bug` with the failing output.
3. The lead engineer's check runs as its own step, `harness-step bug-check <pr>`: it confirms the
   test fails for the reported reason, which sets the freeze point.
4. Then `/implement`, `/review`, `/qa` and merge as for a feature.
