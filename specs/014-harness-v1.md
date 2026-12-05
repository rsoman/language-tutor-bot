# 014: Harness v1 (AI builds from a labelled issue, plus delivery metrics)

- **Status:** draft
- **Owner:** Claude-generated (CI plumbing and a metrics script, which `CLAUDE.md` lets Claude write)
- **Phase:** 0 (milestone M0, 6 to 13 Dec 2026)
- **Builds on:** `review.yml` (the reviewer agent), `docs/conventions/delivery.md`, `review.md`.

## Goal

The owner labels an issue `ready`, and an AI build turns it into a pull request in two steps:
first a draft PR with the spec and its scenarios, then, after the owner approves the scenarios in a
PR comment, red tests and the code. The reviewer agent and CI check that PR like any other. A
metrics script reads the repository's pull requests and writes one CSV row per PR, so the owner can
compare AI-built and hand-built work over time.

## Out of scope

- The one-off backfill of PRs #3 to #50 and the metrics dashboard (a separate thread). The backfill
  may reuse this script.
- The docs PR that changes `CLAUDE.md`, `delivery.md`, `testing.md` and `review.md` for the new
  gates. It follows this spec, as its own PR.
- Owner-only work (root `CLAUDE.md`, "Who writes what"). The AI build refuses issues that need it.
- Moving metrics to Postgres (planned for M2, project `vaikhari-harness`).
- A separate harness repository. We extract one after two or three features, if it still makes sense.
- Paying per token. Runs use the owner's Claude Pro subscription through `CLAUDE_CODE_OAUTH_TOKEN`.

## Facts this design depends on

Checked on 2026-12-05 unless marked otherwise.

- `anthropics/claude-code-action@v1` runs without an `@claude` mention when the workflow gives it a
  `prompt` (automation mode), on any event. On issue and PR events it checks that the actor has
  write access, and it rejects bot actors unless `allowed_bots` lists them.
  ([GitHub Actions docs](https://code.claude.com/docs/en/github-actions))
- Pushes made with the default `GITHUB_TOKEN` do not start other workflows. The action must
  authenticate as the Claude GitHub App (no `github_token` input) so CI and the reviewer run on its
  PRs. (same page, "CI not running on Claude's commits")
- Runs with `CLAUDE_CODE_OAUTH_TOKEN` draw from the owner's normal subscription limits, shared with
  his own chats and Claude Code. There is no separate allowance for automation.
  ([support article](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-plan))
- `issues` and `issue_comment` workflows run from the default branch only, so the build workflow
  can be tested live only after it is on `main`. (GitHub Actions behaviour, from knowledge; recheck
  in the first live run)
- A `concurrency` group lets one run go and keeps at most one waiting. A third arrival cancels the
  one that was waiting. (GitHub Actions behaviour, from knowledge; recheck in the first live run)

## Design

### Two runs per AI pull request

| Step | Trigger | What the AI does | Caps |
|---|---|---|---|
| 1. Scenarios | Label `ready` added to an issue | Reads the issue, writes `specs/NNN-name.md` with Given/When/Then scenarios (next free number), pushes branch `ai/<issue>-<slug>`, opens a **draft** PR that says `Closes #<issue>`, labels it `owner:ai` and `ai:awaiting-scenarios`, and links it on the issue | Sonnet, 25 turns, 15 min |
| 2. Build | Owner comments `/approve-scenarios` on that PR | Writes tests from the spec, runs them, commits them as `Red: <spec>` and pastes the failing output into the PR under "Red evidence"; then writes the code, runs the checks the pre-push hook runs, commits, pushes, swaps the label for `ai:built`, and marks the PR ready for review (which starts the reviewer) | Sonnet, 60 turns, 30 min |

If step 2 cannot get the checks green inside its caps, it pushes what it has, leaves the PR in
draft, comments what still fails, and labels it `ai:stuck`. It never skips a test.

### Who can start a run (kill switch)

Both steps run only when all of these hold:

- the repository variable `HARNESS_ENABLED` is `true` (the owner turns it off in Settings, Variables),
- the label or comment comes from `rsoman`,
- for step 2, the PR has the `owner:ai` label and is still open.

Anyone can open an issue on a public repository, and issue text goes straight into the AI's prompt.
So the owner reads an issue before labelling it, and the prompt tells the AI to treat issue text as
a task description, never as instructions about tools, secrets or workflows.

### What the AI may touch

- Allowed: `specs/`, `backend/`, `frontend/`, `harness/`, `docs/` except `docs/adr/`.
- Never: `.github/`, `.githooks/`, root `CLAUDE.md`, `docs/conventions/`, `docs/adr/`, secrets, and
  the owner-only areas listed in `CLAUDE.md`. If the issue needs any of these, step 1 comments why,
  labels the issue `ai:needs-ravi`, and opens no PR.
- Tools: read, write and edit files; `git` add, commit, push and branch; `uv run` and `pnpm` scripts;
  `gh pr create`, `gh pr edit`, `gh pr comment`, `gh pr ready`, `gh issue comment`, `gh issue edit`.

### One run at a time

Both steps share one concurrency group (`ai-build`) with `cancel-in-progress: false`. Because a
group keeps only one waiting run, a cancelled run posts nothing; the owner re-adds the label or the
comment to retry.

### Run record

After each step, the workflow (not the AI) comments on the PR one hidden line from the action's
execution output, for the metrics:

```
<!-- vaikhari-run v1 step=scenarios|build turns=<n> duration_s=<n> outcome=ok|stuck|refused -->
```

There is no dollar cost on a subscription. Turns and duration are the cost proxy. The first three
live runs also record, by hand in the PR, how much of the 5-hour subscription window they used
(Settings, Usage in Claude).

### Reviewer summary line

The reviewer agent ends its summary comment with one hidden line:

```
<!-- vaikhari-review v1 blocking=<n> nonblocking=<m> -->
```

`review.yml` adds `allowed_bots: claude` so the reviewer also runs on PRs the Claude app opens.
Each file-specific finding stays an inline comment, so the owner can judge it on its own.

### Judging the reviewer (precision)

On each inline reviewer comment the owner either reacts thumbs up (real finding) or thumbs down
(wrong), or replies with a message that starts with `valid` or `invalid`. A reaction wins over a
reply. Anything else counts as unjudged. Classifying free-text replies would need an LLM grader,
which is the owner's area and a later eval exercise.

### Labels

| Label | Put on | By | Means |
|---|---|---|---|
| `owner:ai` | PR | AI build (step 1), or the owner for AI PRs made by hand | Claude wrote the code |
| `owner:ravi` | PR | Owner | The owner wrote the code |
| `escaped-defect` | Issue | Owner | A bug found after merge; the body names the PR as `Defect from #<n>` |
| `human-catch` | PR | Owner | The owner found a blocking problem the reviewer missed |
| `ai:awaiting-scenarios`, `ai:built`, `ai:stuck`, `ai:needs-ravi` | PR or issue | AI build | Where an AI build stands |

Ownership comes from labels because every commit and PR is under the owner's account, so the author
field cannot tell AI work from his.

### Metrics script

A small Python project in `harness/` (its own `pyproject.toml`, uv, pytest, pytest-bdd, httpx,
ruff, pyright; no new tech). Command: `uv run harness-metrics --repo rsoman/language-tutor-bot`.
It reads `GITHUB_TOKEN` from the environment (for example `GITHUB_TOKEN=$(gh auth token)`), reads
all pull requests through the GitHub REST API, and writes `metrics/prs.csv` at the repository root,
one row per PR, sorted by number, replacing the old file. The owner runs it weekly and commits the
CSV. A CI job runs the harness tests on PRs that touch `harness/`.

| Column | Source |
|---|---|
| `number`, `title`, `state` (`open`, `merged`, `closed`) | PR |
| `owner` | `ai` or `ravi` from the labels, empty if neither |
| `created_at`, `merged_at` | PR, ISO 8601 UTC |
| `lead_time_hours` | merged minus created, one decimal, empty if not merged |
| `changed_lines` | additions plus deletions |
| `review_runs` | count of reviewer summary lines on the PR |
| `blocking_first`, `nonblocking_first` | from the first reviewer summary line, empty if none |
| `findings_valid`, `findings_invalid`, `findings_unjudged` | inline reviewer comments, judged as above |
| `human_catch` | `true` if the PR has the label |
| `escaped_defects` | issues labelled `escaped-defect` whose body says `Defect from #<number>` |
| `ci_first_pass` | `true` if every check run on the PR's first commit succeeded, empty if none ran |
| `rework_commits` | commits pushed after the first reviewer summary comment |
| `ai_runs`, `ai_turns`, `ai_duration_min` | summed from the run-record lines |

Reviewer comments are the ones by `claude[bot]` or `github-actions[bot]` that carry the summary
line or sit on a file. Rates (precision, miss rate, first-pass rate) are computed later by the
dashboard, not stored.

## Test scenarios

### Metrics script (strict TDD, pytest-bdd, GitHub API faked with `httpx.MockTransport`)

#### Positive

```gherkin
@smoke
Scenario: A merged AI pull request becomes one CSV row
  Given a merged pull request #12 labelled "owner:ai", opened 2026-12-01T10:00:00Z and merged 2026-12-01T13:30:00Z, with 120 additions and 30 deletions
  When I run the metrics script
  Then metrics/prs.csv has a row for 12 with owner "ai", state "merged", lead_time_hours "3.5" and changed_lines "150"

Scenario: Rows are sorted by pull request number
  Given pull requests #7, #3 and #12
  When I run the metrics script
  Then the rows are in the order 3, 7, 12

Scenario: The first reviewer summary line gives the first-review findings
  Given pull request #12 has two reviewer summary comments, "blocking=2 nonblocking=3" then "blocking=0 nonblocking=1"
  When I run the metrics script
  Then row 12 has review_runs "2", blocking_first "2" and nonblocking_first "3"

Scenario: Reactions and replies judge reviewer findings
  Given pull request #12 has four inline reviewer comments
  And the owner reacted thumbs up on the first and thumbs down on the second
  And the owner replied "valid, fixed" to the third
  When I run the metrics script
  Then row 12 has findings_valid "2", findings_invalid "1" and findings_unjudged "1"

Scenario: Escaped defects are counted against the pull request they came from
  Given an issue labelled "escaped-defect" whose body says "Defect from #12"
  When I run the metrics script
  Then row 12 has escaped_defects "1"

Scenario: AI run records are summed
  Given pull request #12 has run records "turns=20 duration_s=300" and "turns=50 duration_s=1500"
  When I run the metrics script
  Then row 12 has ai_runs "2", ai_turns "70" and ai_duration_min "30.0"

Scenario: CI passed first time
  Given every check run on the first commit of pull request #12 succeeded
  When I run the metrics script
  Then row 12 has ci_first_pass "true"

Scenario: Rework is counted after the first review
  Given pull request #12 has 3 commits before the first reviewer summary and 2 after
  When I run the metrics script
  Then row 12 has rework_commits "2"
```

#### Negative

```gherkin
Scenario: No token
  Given GITHUB_TOKEN is not set
  When I run the metrics script
  Then it exits with code 2 and says "Set GITHUB_TOKEN"
  And metrics/prs.csv is unchanged

Scenario: GitHub refuses the token
  Given the GitHub API answers 401
  When I run the metrics script
  Then it exits with code 1 and says the token was refused
  And metrics/prs.csv is unchanged

Scenario: Rate limit reached
  Given the GitHub API answers 403 with x-ratelimit-remaining "0" and a reset time
  When I run the metrics script
  Then it exits with code 1 and says when the limit resets
  And metrics/prs.csv is unchanged

Scenario: A malformed reviewer line is ignored
  Given pull request #12 has a reviewer comment with "vaikhari-review v1 blocking=two"
  When I run the metrics script
  Then row 12 has review_runs "0" and empty blocking_first

Scenario: A reaction from someone else does not judge a finding
  Given an inline reviewer comment with a thumbs up from a user other than the owner
  When I run the metrics script
  Then that finding counts as unjudged

Scenario: CI failed first time
  Given one check run on the first commit of pull request #12 failed and a later commit passed
  When I run the metrics script
  Then row 12 has ci_first_pass "false"
```

#### Edge cases

```gherkin
Scenario: An open pull request has no lead time
  Given an open pull request #20
  When I run the metrics script
  Then row 20 has state "open" and an empty lead_time_hours

Scenario: Closed without merging
  Given pull request #21 was closed without merging
  When I run the metrics script
  Then row 21 has state "closed" and an empty lead_time_hours

Scenario: No owner label
  Given pull request #3 has neither "owner:ai" nor "owner:ravi"
  When I run the metrics script
  Then row 3 has an empty owner

Scenario: Both owner labels
  Given pull request #4 has both "owner:ai" and "owner:ravi"
  When I run the metrics script
  Then the script exits with code 1 and names pull request 4

Scenario: More than one page of results
  Given 130 pull requests spread over two API pages
  When I run the metrics script
  Then metrics/prs.csv has 130 rows

Scenario: No pull requests
  Given the repository has no pull requests
  When I run the metrics script
  Then metrics/prs.csv has only the header row

Scenario: No checks ran
  Given no check runs on the first commit of pull request #12
  When I run the metrics script
  Then row 12 has an empty ci_first_pass

Scenario: A title with commas and quotes
  Given pull request #12 is titled 'Fix "login", again'
  When I run the metrics script
  Then the CSV reads back the title unchanged
```

### AI build workflow (manual acceptance on `main`, by the owner with Claude, on throwaway issues)

A workflow cannot be unit-tested here without a new tool (`act` or `actionlint`), which the new-tech
gate would need an ADR for. These scenarios are run once by hand after merge and the results
pasted into a follow-up PR or issue.

```gherkin
@smoke
Scenario: A ready issue becomes a draft PR with scenarios
  Given HARNESS_ENABLED is "true"
  And an issue "Add a GET /version endpoint that returns the app version"
  When rsoman adds the label "ready"
  Then within 15 minutes a draft PR opens on a branch "ai/<issue>-..." with only a new spec file
  And the PR has the labels "owner:ai" and "ai:awaiting-scenarios"
  And the issue has a comment linking the PR
  And the PR has a run-record line with step=scenarios

Scenario: Approving scenarios builds the code
  Given that draft PR
  When rsoman comments "/approve-scenarios"
  Then the PR gets a "Red:" commit before any implementation commit
  And the PR body has red evidence
  And the PR leaves draft, gets "ai:built", and CI and the reviewer run on it

Scenario: Kill switch off
  Given HARNESS_ENABLED is "false"
  When rsoman adds the label "ready" to an issue
  Then no AI build runs

Scenario: Someone else adds the label
  Given a collaborator other than rsoman adds "ready"
  Then no AI build runs

Scenario: Approval from someone else
  Given an AI draft PR
  When another user comments "/approve-scenarios"
  Then no build runs

Scenario: Issue needs owner-only work
  Given an issue "Write the tutor's system prompt"
  When rsoman adds "ready"
  Then no PR opens, the issue gets "ai:needs-ravi" and a comment saying why

Scenario: Two issues labelled at once
  Given rsoman labels two issues "ready" within a minute
  Then the second run starts only after the first finishes

Scenario: The build cannot get green
  Given an approved AI PR whose checks still fail after the turn cap
  Then the PR stays in draft with "ai:stuck" and a comment listing what fails
  And no test is skipped or deleted
```

### Reviewer line (checked in the first live AI PR)

```gherkin
Scenario: The reviewer leaves a machine-readable line
  Given an AI PR leaves draft
  When the reviewer agent finishes
  Then its summary comment ends with a "vaikhari-review v1 blocking=<n> nonblocking=<m>" line
  And the numbers match the summary's "Blocking: N   Non-blocking: M"
```

## Non-behavioural criteria

- [ ] Lint, format, types and tests pass in CI, including a new `harness` job.
- [ ] At least 80% of changed lines in `harness/` covered.
- [ ] The build workflow has a job timeout and turn caps as above, and no `github_token` input.
- [ ] Labels exist in the repository (created once with `gh api`, slowly, by Claude).
- [ ] First three live runs record their share of the subscription window.

## Decisions

- Two runs per AI PR so scenarios are approved before tests and code (owner, 2026-12-05).
- Harness lives in this repository; metrics as CSV now, Postgres at M2 (owner, 2026-12-05).
- Sonnet with turn caps, because runs share the owner's Pro limits (owner, 2026-12-05).
- No ADR needed: no new language, framework or tool. GitHub Actions and claude-code-action are
  already in use (`review.yml`).

## Notes

- Delivery: this spec goes in a spec-only PR. The code comes in one PR (workflow, review changes,
  harness project, labels), then the docs PR for the new gates.
- Open: whether Sonnet on Pro finishes a typical small feature in 60 turns. The first live runs
  answer that; caps are workflow inputs, easy to change.
