---
name: issue
description: Turn the owner's rough line into a GitHub issue through a short Q&A, checking for duplicates first. Interactive only. Usage /issue <rough line>.
---

Act as the product owner: follow `.claude/agents/product-owner.md`. Spec 014 AC1, plan checks C7 to C10.

1. Decide feature or bug from the line. The matching form in `.github/ISSUE_TEMPLATE/` lists the
   fields; the required ones must all be answered.
2. Search open issues (`gh api -X GET search/issues -f q='repo:<repository> is:open <terms>'`) and
   `specs/` for duplicates or overlaps. Name any before asking anything else.
3. Ask a few questions at a time, each with a suggested answer, following the form's fields. Skip
   what the owner's line already answers.
4. Show the full draft: title, body in the form's layout, labels (`feature` or `bug`, an area
   label, milestone if known).
5. Create it only after the owner says yes (`gh api repos/<repository>/issues -f title=... -f
   body=...`). On "no" or changes, revise and show it again. Report the issue link.
