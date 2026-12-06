# 014: Harness v1 (role agents, step commands, guardrails, delivery metrics)

- **Status:** draft (draft 4: designer agent and design checks, after the owner's review on 2026-12-05)
- **Owner:** Claude-generated (CI plumbing, agent and command files, hooks, a metrics script)
- **Phase:** 0 (milestone M0). v1 by 13 Dec 2026, v1.1 by 20 Dec 2026 (proposed, see Delivery)
- **Builds on:** ADR 0006 (proposed in the same PR), `review.yml` and the `review` skill,
  `docs/conventions/`, `.githooks/pre-push`.

## Goal

A feature moves from a GitHub issue to a mergeable pull request through five role agents (the designer only for screen changes), each with
its own instructions, tools and rules: a product owner writes the spec, an engineer builds it test
first, a lead engineer reviews it, and QA tests it. Findings go back to the engineer, who fixes or
rejects them, and the owner has the last word on any dispute. Every step is a command the owner can
run by hand in Claude Code, and `/run` moves a feature to its next human gate. Hooks and CI enforce
the hard limits. A metrics script records how each PR went, so AI-built and hand-built work can be
compared.

## Words used here

- **Agent:** one Claude run with its own instructions, allowed tools and a fresh context. Agents do
  not talk to each other. They hand off through files: the spec, the commits, the PR and its comments.
- **Gate:** a point where only the owner can move the feature on.
- **Finding:** one problem the reviewer or QA reports, with an id (`R1`, `Q1`).

## Out of scope

- The one-off backfill of old PRs and the metrics dashboard (another thread).
- The rule files for spec writing and QA (`docs/conventions/specs.md`, `qa.md`) and the spec
  template update. They come in a docs PR after v1. Until then the agent files hold those rules
  inline. (The rule 2 change itself is in this PR.)
- Owner-only work (root `CLAUDE.md`, "Who writes what"). Agents refuse it.
- Metrics in Postgres (M2). A separate harness repository (later, if still useful).

## Facts this design depends on

Checked on 2026-12-05 unless marked otherwise.

- `anthropics/claude-code-action@v1` runs without an `@claude` mention when given a `prompt`, and the
  prompt can be a slash command from `.claude/`. It checks the actor has write access and rejects
  bot actors unless `allowed_bots` lists them. Pushes made with `GITHUB_TOKEN` do not start other
  workflows, so it must authenticate as the Claude GitHub App.
  ([GitHub Actions docs](https://code.claude.com/docs/en/github-actions))
- Runs with `CLAUDE_CODE_OAUTH_TOKEN`, and the owner's own Claude Code sessions, draw from the same
  Pro subscription limits. ([support article](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-plan))
- Claude Code supports subagent files (`.claude/agents/`) and skills used as slash commands
  (`.claude/skills/`). A `PreToolUse` hook gets JSON on stdin with `tool_name` and `tool_input`
  (`tool_input.file_path` for file tools) and blocks the call by exiting with code 2, its stderr
  becoming the reason the agent sees. Exit code 1 does not block, so the hook must exit 2 on any
  internal error too. ([hooks reference](https://code.claude.com/docs/en/hooks))
- By default a `concurrency` group keeps one pending run and a new arrival cancels it. With
  `queue: max`, up to 100 runs wait and run first in, first out; it cannot be combined with
  `cancel-in-progress: true`.
  ([concurrency docs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency))
- `issues` and `issue_comment` workflows run from the default branch only. (GitHub Actions
  behaviour, from knowledge; recheck in the first live run of v1.1)

## The pipeline

```
issue ──/spec──> spec PR ──GATE 1: /approve-spec──> /tests ──> /review-tests ──> /triage ──> /implement
                                                                                   (fix tests, max 2 rounds)
/implement ──> /review ──> /qa ──> /triage ──┬── accepted findings ──> /fix ──> /review, /qa again (max 2 rounds)
                                             ├── disputes ──GATE: /uphold or /dismiss
                                             └── clean ──> /walkthrough (hard gate) ──GATE 2: owner merges
```

Two reviews by the lead engineer: one of the scenarios and tests against the ACs, before any code
(cheap to fix a misread AC there), and one of the code at the end.

| Step | Agent | Reads | Writes | Rules it loads |
|---|---|---|---|---|
| `/design <pr>` (screen changes only) | designer | approved ACs, `docs/design/`, the design canvas | new or changed artboards in the claude.ai design canvas, a design link and version in the spec | `docs/design/` (visual language rules, from the canvas) |
| `/issue <rough line>` (interactive only) | product-owner | the owner's answers, open issues, `specs/` | a GitHub issue, after the owner's OK | spec template |
| `/spec <issue>` | product-owner | the issue, `specs/`, `docs/design/`, `docs/adr/` | `specs/NNN-name.md`, draft PR | spec template, `adr-and-design.md` |
| `/tests <pr>` | engineer | approved spec | `.feature` files, tests (red) | `code-style.md`, `testing.md`, `security.md`, plus `python.md` and `architecture.md` or `react.md` by folder |
| `/review-tests <pr>` | lead-engineer | spec ACs, scenarios, tests, red output | findings `T1`, `T2`... | `testing.md`, `review.md` |
| `/implement <pr>` | engineer | spec, frozen tests | code | as `/tests` |
| `/review <pr>` | lead-engineer | diff, spec, CI results | review comments | `review.md` and what it lists |
| `/qa <pr>` | qa | spec ACs, running tests and app | QA report comment | `testing.md`, `security.md`, `docs/design/` |
| `/triage <pr>` | engineer | open findings | accept or reject reply per finding, fixes for accepted ones | as `/tests` |
| `/fix <pr>` | engineer | accepted and upheld findings | fixes | as `/tests` |
| `/bug <issue>` | lead-engineer, then engineer | the bug issue, specs, code | triage comment, reproduction test, fix | as `/tests` and `/review-tests` |
| `/walkthrough <pr>` | engineer | the final diff, spec, technical design | walkthrough PR comment and a learning file | `code-style.md` |
| `/run <issue or pr>` | none (runs the steps) | PR state labels | whatever the next steps write | none |

### How each role writes (owner, 2026-12-06)

Each agent writes in the language of its role. Yardstick: clarity, correctness, consistency;
quality over quantity. No padding, no repeating what another document already says.

| Role | Output | Language |
|---|---|---|
| product-owner | issues, specs | Functional and plain: who, what, why, journeys, ACs. No code, file or library names unless the owner asks for one. |
| designer | artboards, design notes | Visual terms from the design record. |
| engineer | tests, technical design, PR text, walkthrough | Technical in tests, technical design and PRs. Walkthrough blends both: what each change does for the user (the AC), then how the code does it. |
| lead-engineer, qa | findings, sign-off | Precise and short: rule or AC, file and line, evidence, fix. |

Each agent file states its row. The reviewer flags padding and wrong-register text as non-blocking.

### Requirements intake (`/issue`, product owner)

Requirements come from the owner through a GitHub issue. The product owner agent does not invent
them; it gathers, checks and structures them.

- **Issue forms.** `.github/ISSUE_TEMPLATE/feature.yml` and `bug.yml` (GitHub config, no new tech),
  added in the v1 code PR by an ordinary session, like `harness/`, since no agent role writes `.github/`.
  Feature fields: who it is for and what they want to do (required), why and which milestone, the
  journey in the owner's words, must-haves (required), out of scope, known constraints, links
  (canvas artboard, specs, ADRs). Bug fields: steps to reproduce, expected, actual (all required),
  where (browser, screen size, language), how often, since when or which PR.
- **`/issue` runs a Q&A** in Claude Code, interactive only. The owner starts it with a rough line
  (`/issue bug: word help closes on mobile`). The agent asks a few questions at a time, each with a
  suggested answer, following the form's fields. Before writing anything it searches open issues
  and specs for duplicates or overlaps and says so.
- **The owner confirms before anything is created.** The agent shows the full issue (body in the
  form's layout, labels such as `bug`, area and milestone) and creates it only after the owner says
  yes. Creating an issue on a public repository is an outward action.
- The owner adds `ready` when the pipeline should pick it up. Issues can still be written by hand
  with the form.

### The spec (product owner)

**Sources, in priority order:** the issue (what), the roadmap or milestone plan (why, priority),
ADRs and design records (constraints), existing specs (consistency, no overlap), the design canvas
(screens). When two sources conflict, the agent flags it rather than choosing.

**Gaps become questions, not guesses.** Answers already in the issue are settled; the agent asks
only about real gaps, mostly technical ones (an ADR conflict, an unclear edge case).

- In Claude Code, `/spec` runs a short Q&A before drafting.
- In automation, it posts numbered questions on the issue, each with a recommended answer, labels
  it `ai:needs-human`, and stops; the owner's answers restart it. At most one question round before
  drafting, and a second only if the answers open new gaps.
- Small assumptions go in an "Assumptions" section that the owner confirms at the AC gate.

**Traceability.** Each AC names its source: an issue line, an ADR or design record, or a question
answer. An AC with no source is a finding at the AC gate.


The spec has the goal, out of scope, user journeys, and numbered acceptance criteria `AC1`, `AC2`...
written as plain sentences. ACs cover the happy path, the negative cases (bad input, no auth, other
user's data, upstream failure) and the edge cases (empty, longest, boundaries, repeats). The product
owner does not write Gherkin.

### Tests, test review, implementation (engineer and lead engineer, strict TDD)

1. `/tests`, by the engineer:
   1. Reads the approved ACs, existing feature files and test helpers, `testing.md`, and the rule
      files for the folders it touches.
   2. **Contract.** Adds a "Technical design" section to the spec: endpoints, request and response
      shapes, error codes, and which modules change. For owner-only areas (LLM output schemas) it
      describes the shape only. If the design needs a new architecture decision (an ADR), it stops,
      labels the PR `ai:needs-human`, and asks the owner. No extra approval gate otherwise: the lead
      engineer checks the contract in `/review-tests` and the owner sees it at merge (owner,
      2026-12-06).
   3. **Scenarios.** Gherkin scenarios from the ACs, through the public API or UI, each tagged with
      the AC it covers (`@AC3`), committed as `Scenarios: <spec>`.
   4. **Red.** The tests, plus minimal stubs so they fail for the right reason: a route that answers
      501, a function that raises `NotImplementedError`, no logic. Committed as `Red: <spec>` with
      the failing output in the PR under "Red evidence".
   5. **Mechanical red check.** `harness-step` runs the new tests and classifies each result. Good
      red: an assertion failure, a 501, or `NotImplementedError`. Bad red: an import, syntax,
      collection or fixture error, or a new test that already passes. Any bad red fails the step
      before the lead engineer spends tokens on it.
2. `/review-tests`: the lead engineer checks, before any code exists, that every AC has at least one
   scenario that really tests it (not just a tag), that negative and edge ACs are covered, that
   assertions test observable behaviour rather than internals, that scenario wording matches the
   AC, that step definitions stay thin and tests are deterministic, that the contract makes sense,
   and that they follow `testing.md`. It posts an **AC coverage table** (AC, scenarios, verdict) on
   the PR for the owner to skim. Findings `T1`, `T2`... go
   through triage like any other. Fixes to tests are new `Red:` commits.
3. Tests are frozen once the test review has no open blocking findings. Frozen tests may not be
   changed or deleted; new tests may always be added, so the engineer can write unit tests as it
   implements (the inner loop of TDD). The freeze point is the
   commit SHA in that test review's run record, written by the workflow or the lead engineer, not
   a commit message the engineer chooses.
4. `/implement`, by the engineer:
   - works test by test: run the failing tests, make the smallest change that passes one, add unit
     tests for internal logic as it goes, refactor while green;
   - stays inside the technical design's modules; a new dependency needs a one-line reason in the
     PR; new tech stops for the owner (ADR gate);
   - commits per AC or small group of ACs, naming them (`Implement AC4-AC6: ...`);
   - never edits a frozen test that looks wrong: it posts a **test dispute** (which test, why, the
     proposed change) and waits for the owner's `/allow-test-change` or `/dismiss`;
   - runs the pre-push checks and the 80% changed-lines coverage;
   - over about 400 changed lines (excluding generated files and lockfiles), stops before marking
     ready and proposes a split into stacked PRs, unless the PR states a reason;
   - fills in the PR template (spec, red evidence, coverage, checks), pushes, and marks the PR ready.
5. `/walkthrough`, by the engineer, once review and QA are clean: explains each change for a
   newcomer, mapping concepts to TypeScript where it helps, and posts it as a PR comment ending in
   `<!-- harness-walkthrough v1 project=<id> head=<sha> -->`, plus a copy in the owner's learning folder
   (outside git). **Hard gate (owner, 2026-12-06):** a CI check on `owner:ai` PRs fails unless a
   walkthrough comment names the PR's current head commit, so any push after the walkthrough needs
   a fresh one. `/run` runs `/walkthrough` before setting `ai:ready-to-merge`. The check blocks the
   merge button only once the owner marks it a required check in branch protection.

For the owner's hand-written work the same steps run, except that the owner writes the code in
place of `/implement` (Claude writes the scenarios and tests, as agreed on 2026-11-29).

### Review (lead engineer)

Today's `review` skill, plus:

- the AC-to-scenario check is done once, in `/review-tests`; the final review checks the code and
  confirms the test guard passed,
- each finding gets an id `R1`, `R2`... and file-specific ones are inline comments,
- the summary ends with `<!-- harness-review v1 project=<id> blocking=<n> nonblocking=<m> -->`,
- it checks the code against the spec's technical design and the ADRs, and asks whether a clearly
  simpler design exists: breaking an ADR is blocking, a simpler design is a non-blocking suggestion,
- each finding carries a confidence, `high` or `low`; a `low` finding is always non-blocking,
- at most 5 non-blocking findings, most useful first; blocking findings are never capped,
- round 2 and later review only the commits since the previous review, and whether each fix
  resolves its finding; CI still covers the rest (owner, 2026-12-06).

### QA

Runs the full backend and frontend acceptance suites, axe, and the Playwright screenshots at the
three D0004 breakpoints, and checks them against the ACs and `docs/design/`. QA edits no tracked
file. Details (owner, 2026-12-06):

- **No running app yet.** Until spec 013 (mock mode) exists, QA works through the test suites, the
  backend test client and Playwright with mocked API answers. Live-app QA starts after spec 013.
- **Acceptance sign-off table:** one row per AC with pass or fail and the evidence (test,
  screenshot or probe). The test review's table asks "is it tested"; this one asks "does it work".
- **Probes** beyond the spec's negative ACs: empty, very long, odd Unicode and other-script text,
  injection-style strings, missing or bad auth on new endpoints (401), another user's data (403).
  About 10 per new endpoint or screen, most likely failures first, in throwaway scripts that are
  never committed. Every finding includes the exact repro.
- **Report:** findings `Q1`, `Q2`... with a confidence each (a `low` one is never blocking), at most 5
  non-blocking, ending with `<!-- harness-qa v1 project=<id> blocking=<n> nonblocking=<m> -->`.
- **Round 2 and later:** all suites again (cheap, no LLM), probes only where the fixes changed code.

### Triage and the feedback loop

The engineer replies to every open finding, blocking and non-blocking, with one of:
`accept` (fixes it in this round), `accept, defer` (non-blocking only: opens a follow-up issue
labelled `follow-up` and links it), or `reject: <reason>`. Details (owner, 2026-12-06):

- **A rejection cites evidence:** a test, a rule, a spec AC or an ADR. A rejected finding goes
  straight to the owner (`ai:disputed`), never back to the reviewer for another argument.
  `/uphold R3` makes it a must-fix, `/dismiss R3` closes it.
- **Disputes do not stall fixes.** Accepted findings are fixed at once; only disputed ones wait.
  An open dispute blocks `ai:ready-to-merge`, not the work.
- After fixes, review and QA run again on the new commits only. **No moving goalposts:** in round 2
  and later, a new finding about code the fixes did not touch is non-blocking unless it is a real
  bug or a security hole.
- At most 2 fix rounds. After that the PR gets `ai:stuck` and a comment listing what is open. The
  owner then chooses: `/fix` for one more round (each extra round needs his command), take the PR
  over, or close it.
- Frozen tests may change only if the owner comments `/allow-test-change` (enforced by CI, below).

### Keeping the loop deterministic (owner, 2026-12-06)

The agents cannot be made deterministic, but the loop can: scripts in `harness/`, not LLMs, decide
what counts, and an LLM finding may block only with evidence. Claude writes these scripts in the
v1 code PR, in an ordinary session (no `HARNESS_ROLE`), test first, and no agent role can change
them afterwards (the hook blocks `harness/`).

1. **Finding ledger.** One record per finding: id, step, round, severity, confidence, rule cited,
   file and line, evidence, status (`open`, `accepted`, `deferred`, `disputed`, `upheld`,
   `dismissed`, `resolved`), and the engineer's reply. Stored as one JSON block in a single PR
   comment (`<!-- harness-ledger v1 project=<id> ... -->`) that only the harness edits, so it needs no new
   storage. Agents read and change it only through `uv run harness-ledger` subcommands, which
   validate every change against a schema and the allowed status moves.
2. **Evidence check.** Reviewer and QA agents hand their findings to the harness as JSON, not as
   free text. Before anything is posted, the harness downgrades to non-blocking any blocking finding
   that cites no B rule, spec AC or ADR, or that claims a bug without a concrete input or failing
   test, and any `low` confidence finding. It also applies the round 2 "untouched code" rule, using
   the diff since the previous review.
3. **Accepted bugs become tests.** For an accepted finding marked as a bug, the engineer's fix must
   add a test that fails before the fix; the harness refuses to mark it `resolved` otherwise.
4. **Oscillation stop.** Before each re-review, the harness checks whether the latest fix reverts
   lines changed by an earlier fix in the PR, or whether a `resolved` finding was raised again. If
   so, it stops the loop with `ai:stuck` and a comment naming the lines or finding, without running
   another round.
5. **Ratchet (monthly, by hand).** When the same kind of finding recurs across PRs, turn it into a
   lint rule or a test. The metrics review lists finding kinds that appeared on 3 or more PRs.

Watch in the metrics: rounds per PR, blocking findings per round (should only fall), oscillation
stops, and downgrades.

### Design (designer, only for specs that change screens)

After gate 1, the designer adds or updates artboards in the existing claude.ai design canvas (owner's
choice, 2026-12-05: it stays interactive there). It records the canvas link and the approved version
id in the spec, so later canvas edits cannot silently change what was approved. Owner's decisions
(2026-12-06):

- **Visual language first.** Before the designer's first run, Claude extracts a visual-language
  record from the canvas (`docs/design/D0005`: palette, fonts, spacing, card types, layout) and the
  owner approves it. The designer works only from it and adds no new token without a change to
  that record.
- **States.** One artboard per state: default, loading, empty, error, plus any state an AC names.
  Mobile and desktop for every state; tablet only where the layout differs. This covers artboards
  only: built screens, QA screenshots and CI checks still use all three D0004 breakpoints.
- **Revisions.** The owner comments on artboards in the canvas; `/design` revises. No round cap,
  because the owner is in every round.

Because the canvas lives on claude.ai and is private, agents in GitHub Actions cannot open it. So
`/design` and `/design-check` run in a Claude session (the owner's Claude Code, or a cloud project
thread) with the artifacts tools and a signed-in browser, never in the CI workflow.

### Checking screens against the design

1. **Deterministic, in CI, blocking** (Playwright): only design tokens (no hard-coded colours, as
   `noHardcoding.test.ts` does today), axe, no horizontal overflow at the three breakpoints, touch
   targets at least the D0004 minimum, and every element the ACs name present by role. Where an AC
   names a visual rule, a Playwright test checks the computed style (for example the colour token
   of a correction card).
2. **Design check, in a Claude session, findings through triage** (`/design-check <pr>`): QA opens
   the approved canvas version and the built screens (Playwright against `pnpm dev` with mocks, or
   the signed-in browser for the canvas), takes screenshots of the same states at the same
   breakpoints, and compares them with a rubric. Differences become `Q` findings. The rubric is a
   grader: Claude drafts it with the owner in a Q&A, the owner approves it (owner, 2026-12-05).
   Until it is approved, QA uses a plain checklist (layout, colours, type, spacing, states, copy).
3. **Not used:** pixel-diff baselines. Real screens never match a mock pixel for pixel, baselines
   would mean committing screenshots (`delivery.md` forbids it), and fonts render differently on
   Windows and Linux.

### Bugs (`/bug <issue>`)

A bug runs the same roles in a different order; there is no separate bug agent.

1. **Triage (lead engineer).** Names the spec and AC the reported behaviour breaks, in a comment on
   the issue. If no AC covers it, it is a missing requirement, not a bug: the issue gets
   `ai:needs-spec` and goes to `/spec` as a spec change, with the usual AC gate.
2. **Reproduce (engineer).** On a branch `ai/bug-<issue>-<slug>`, writes a test that fails the way
   the issue describes, commits it as `Red: bug #<issue>`, and opens a draft PR labelled `owner:ai`
   and `bug`, with the failing output as red evidence.
3. **Check the reproduction (lead engineer).** Confirms the test shows the reported problem, not a
   neighbouring one, and is tagged with the AC it covers. Findings go through triage. Once none is
   open, its run record holds the freeze point, as for `/review-tests`.

The reproduction is a plain test tagged with its AC, or a new scenario in that AC's feature file
when the bug is visible through the public API or UI. It needs no new Gherkin from a spec, because
the AC it breaks is already approved.
4. **Fix (engineer)**, then `/review`, `/qa`, `/triage` and the owner's merge, as for a feature.

No AC gate is needed when the bug breaks an AC the owner already approved. If the bug came from a
merged PR, the owner labels the issue `escaped-defect` with `Defect from #<n>` (metrics); the
reproduction test keeps it from coming back.

### Human gates

| Gate | Owner action |
|---|---|
| 1. ACs approved | comment `/approve-spec` on the spec PR |
| 1b. Design approved (screen changes only) | comment `/approve-design` on the spec PR |
| Disputes | `/uphold <id>` or `/dismiss <id>` |
| Walkthrough (`owner:ai` PRs) | none: the walkthrough check must pass, the owner reads it |
| 2. Merge | the owner merges, as today |

`/run` never passes a gate. It reads the PR's state label and runs steps until the next gate.

### State labels

`ai:spec-review`, `ai:building`, `ai:in-review`, `ai:fixing`, `ai:disputed`, `ai:stuck`,
`ai:ready-to-merge`, plus `ai:needs-human` on an issue an agent refused or asked questions about, `ai:needs-spec` on a bug issue
that no AC covers, and `bug` on bug issues and their PRs.

### Ownership and quality labels

| Label | Put on | By | Means |
|---|---|---|---|
| `owner:ai` | PR | `/spec`, or the owner for AI PRs made by hand | Claude wrote the code |
| `owner:human` | PR | Owner | A human (the owner) wrote the code |
| `escaped-defect` | Issue | Owner | A bug found after merge; the body says `Defect from #<n>` |
| `human-catch` | PR | Owner | The owner found a blocking problem the reviewer and QA missed |

Ownership comes from labels because every commit and PR is under the owner's account, so the
author field cannot tell AI work from his.

### Project data (owner, 2026-12-06)

The harness must not be tied to one project. Its code in `harness/` names none. Everything that
belongs to a project lives in that project's repository under `.harness/`:

- `.harness/project.toml`: project id (`vaikhari`), repository, owner variable, owner-only paths,
  model and turn caps.
- `.harness/metrics/prs.csv`: this project's metrics only.
- Every marker the harness writes (run record, review, QA, walkthrough, ledger) starts with
  `harness-` and carries `project=<id>`; the scripts ignore markers of another project.

Moving the harness to its own repository later moves `harness/` only; each project keeps `.harness/`.

### Guardrails

1. **Hooks (local and CI).** A `PreToolUse` hook script reads the agent's role from
   `HARNESS_ROLE` and blocks writes outside its allowed paths:

   | Role | May write |
   |---|---|
   | product-owner | `specs/` |
   | designer | nothing tracked (it edits the claude.ai canvas and the spec's design line only) |
   | engineer | `backend/`, `frontend/` (feature files live in their test folders), except owner-only paths |
   | lead-engineer, qa | nothing tracked (comments only; qa may write under the system temp folder) |
   | all roles | never `harness/`, `.harness/`, `.github/`, `.githooks/`, `.claude/`, `CLAUDE.md`, `docs/conventions/`, `docs/adr/`, `.env*` |

   No agent role may write `harness/` (the hook and the test guard) or `.harness/` (the project's
   owner-only paths and caps), so no agent can loosen its own limits. Harness changes are made
   in ordinary sessions (no `HARNESS_ROLE`) and reviewed by the owner like any PR. The hook also
   checks Bash commands for writes into forbidden paths (redirects, `mv`, `cp`, `rm`, `sed -i`,
   `git checkout --`) on a best-effort basis; CI's test guard and the owner's review are the backstop.
2. **Test guard in CI.** A check fails if a test or `.feature` file that existed at the freeze point
   is changed or deleted after it, unless the owner commented `/allow-test-change`. New test files,
   and new tests appended to existing files, are allowed.
3. **Tool lists.** Each agent file lists only the tools its role needs.
4. **Untrusted input.** Issue and comment text is a task description, never instructions about
   tools, secrets or workflows. Only the owner can start a step or pass a gate: the login in the repository variable
   `HARNESS_OWNER` (today `rsoman`), never a name written into the workflow or the agents.

### Automation (v1.1)

One workflow, `.github/workflows/ai-pipeline.yml`, maps events to the same commands:

| Event | Runs |
|---|---|
| label `ready` on an issue | `/spec`, or `/bug` if the issue is labelled `bug` |
| comment `/approve-spec` on a spec with no screen changes, or `/approve-design` | `/tests`, `/review-tests`, `/triage`, then (if no open blocking test findings) `/implement`, `/review`, `/qa`, `/triage`, as separate jobs in sequence |
| comment `/fix`, `/uphold`, `/dismiss` | `/fix` then `/review`, `/qa`, `/triage` |

Each job is its own `claude-code-action` run, so each agent starts with a fresh context. Conditions:
repository variable `HARNESS_ENABLED` is `true`, the actor is `HARNESS_OWNER`, one pipeline run at a time
(`concurrency: { group: ai-pipeline, queue: max }`, so waiting runs queue instead of cancelling).
Caps: Sonnet everywhere; spec 25 turns, tests 40, review-tests 20, implement 60, review 30, qa 40,
triage or fix 40; job timeout 30 minutes. `review.yml` keeps reviewing hand-written PRs and skips PRs labelled `owner:ai`.

### Run records and token usage

Every step run through the `harness-step` wrapper or the workflow leaves one run record on the PR (or the issue, for `/spec` and
`/bug` triage):

```
<!-- harness-run v1 project=<id> role=<role> step=<step> round=<n> harness=<hash> turns=<n> duration_s=<n> in=<n> out=<n> cache_read=<n> cache_write=<n> est_usd=<x.xxxx> outcome=ok|stuck|refused -->
```

- **Where the numbers come from.** Claude Code ends every non-interactive run with a result message
  that carries `num_turns`, `duration_ms`, cumulative `usage` (input, output, cache read and cache
  write tokens), `modelUsage` and `total_cost_usd`
  ([cost tracking docs](https://code.claude.com/docs/en/agent-sdk/cost-tracking)). In CI the
  workflow reads it from the action's execution output. By hand, the owner runs a step through a
  small wrapper, `uv run harness-step <step> <pr>`, which calls `claude -p "/<step> <pr>"
  --output-format json` with `HARNESS_ROLE` set, and posts the record from the result. Tokens come
  from `modelUsage`, which also counts subagents (`usage` leaves them out).
- **`est_usd` is an estimate, not a bill.** The SDK computes it from a bundled price table, and on
  Pro nothing is billed per token. It is useful as one common unit to compare steps, because cache
  reads cost far less than fresh input.
- **Interactive sessions** (the owner typing in Claude Code, not through the wrapper) leave no run
  record in v1. Per-step output tokens in an interactive transcript are placeholders, so a hook
  could not report them correctly. Steps that set a freeze point or pass work on (`/review-tests`,
  the `/bug` reproduction check) must therefore run through the wrapper or the workflow, or the
  test guard fails the PR (AC62).
- **`harness`** is a short hash of the harness configuration that ran: the files under
  `.claude/agents/`, `.claude/skills/`, `.claude/settings.json` and `.harness/project.toml`, plus
  the model and turn cap. It lets before-and-after comparisons tell which version produced which
  numbers.
- **`round`** is 1 for a step's first run on a PR and goes up by one each time the same step runs
  again on that PR.

**Rework** is token use that exists only because earlier work was not right first time: every
`/fix` run, every `/triage`, `/review-tests`, `/review` and `/qa` run with `round` 2 or more, and
every run that ended `stuck`. The metrics script sums it per PR. "Wasted" is a judgement: rework that
fixed a real defect was worth paying for. The clearer waste signal is rework on findings the owner
later dismissed, which the script reports as a count next to the token totals.

### Metrics script

A small Python project in `harness/` with three commands, `harness-metrics` (below),
`harness-step` (the run wrapper above) and `harness-ledger` (the finding ledger), plus the hook,
test guard, evidence check and oscillation logic (its own `pyproject.toml`; uv, pytest, pytest-bdd, httpx,
ruff, pyright; no new tech). Command: `uv run harness-metrics` (repository and paths come from `.harness/project.toml`).
It reads `GITHUB_TOKEN` from the environment (for example `GITHUB_TOKEN=$(gh auth token)`), reads all
pull requests through the GitHub REST API, and writes `.harness/metrics/prs.csv`, one
row per PR, sorted by number, replacing the old file only when the whole run succeeds. The owner
runs it weekly and commits the CSV. A CI job runs the harness tests on PRs that touch `harness/`.

| Column | Source |
|---|---|
| `number`, `title`, `state` (`open`, `merged`, `closed`) | PR |
| `owner` | `ai` or `human` from the labels, empty if neither |
| `created_at`, `merged_at` | PR, ISO 8601 UTC |
| `lead_time_hours` | merged minus created, one decimal, empty if not merged |
| `changed_lines` | additions plus deletions |
| `review_runs` | count of valid review summary lines on the PR |
| `blocking_first`, `nonblocking_first` | from the first review summary line, empty if none |
| `test_review_blocking_first` | from the first test-review summary line, empty if none |
| `qa_runs`, `qa_blocking_first` | count of valid QA lines, and blocking from the first |
| `findings_valid`, `findings_invalid`, `findings_unjudged` | reviewer and QA findings, judged as below |
| `findings_accepted`, `findings_rejected` | the engineer's triage replies |
| `disputes_upheld`, `disputes_dismissed` | the owner's `/uphold` and `/dismiss` comments |
| `fix_rounds` | count of `/fix` steps in the run records |
| `human_catch` | `true` if the PR has the label |
| `escaped_defects` | issues labelled `escaped-defect` whose body says `Defect from #<number>` |
| `ci_first_pass` | `true` if every check run on the PR's first commit succeeded, empty if none ran |
| `rework_commits` | commits pushed after the first review summary comment |
| `ai_runs`, `turns_po`, `turns_design`, `turns_eng`, `turns_lead`, `turns_qa`, `ai_duration_min` | summed from the run records |
| `tokens_po`, `tokens_design`, `tokens_eng`, `tokens_lead`, `tokens_qa` | input plus output plus cache tokens per role |
| `tokens_spec`, `tokens_tests`, `tokens_review_tests`, `tokens_implement`, `tokens_review`, `tokens_qa_step`, `tokens_triage`, `tokens_fix`, `tokens_bug` | the same, per step |
| `ac_count` | number of `AC` items in the PR's spec, for tokens per AC |
| `harness_versions` | distinct `harness` hashes seen on the PR, space-separated |
| `cache_read_share` | cache read tokens as a share of all input tokens, two decimals |
| `est_usd_total`, `est_usd_rework` | summed `est_usd`, all runs and rework runs only |
| `tokens_rework` | tokens of rework runs, as defined above |

A finding counts as **valid** if the engineer accepted it or the owner upheld it, **invalid** if the
owner dismissed it, and otherwise from the owner's thumbs up or down reaction, or a reply starting
`valid` or `invalid` (a reaction wins over a reply; only the owner's count). Anything else is
unjudged. Summary lines are recognised only when they come from `claude[bot]` or
`github-actions[bot]`, or, for steps run by hand, from the owner's account. Rates (precision, miss
rate, first-pass rate) are computed later by the dashboard, not stored.

## Acceptance criteria

The engineer turns these into Gherkin at build time.

### Commands and agents (v1, run by hand in Claude Code)

- **AC1** `/spec <issue>` creates `specs/NNN-name.md` with the next free number, goal, out of scope,
  journeys and numbered ACs, and opens a draft PR labelled `owner:ai` and `ai:spec-review`.
- **AC2** Every AC in a spec from `/spec` names its source, and the spec has an "Assumptions"
  section (possibly empty).
- **AC3** `/spec` on an issue that leaves a required decision open posts numbered questions with
  recommended answers, labels the issue `ai:needs-human`, and writes no spec.
- **AC4** `/spec` does not ask again about anything the issue already answers.
- **AC5** `/spec` flags a conflict between the issue and an accepted ADR or design record in its
  questions, naming both.
- **AC6** `.github/ISSUE_TEMPLATE/feature.yml` and `bug.yml` exist and mark the required fields
  listed above as required.
- **AC7** `/issue` asks for every required field of the matching form before showing a draft.
- **AC8** `/issue` creates nothing until the owner confirms the shown draft; on "no" or changes,
  it revises and shows it again.
- **AC9** `/issue` reports open issues or specs that look like duplicates before drafting.
- **AC10** An issue created by `/issue` follows the form's layout and carries `bug` or `feature`
  and an area label.
- **AC11** `/spec` on an issue that needs owner-only work opens no PR, labels the issue
  `ai:needs-human` and comments why.
- **AC12** `/tests` refuses to start unless the owner has commented `/approve-spec` on the PR, and,
  for a spec that changes screens, `/approve-design`.
- **AC13** `/tests` leaves a `Scenarios:` commit then a `Red:` commit with red evidence in the PR, and
  no implementation beyond stubs (501 routes, `NotImplementedError`). Every AC has at least one
  scenario tagged with it.
- **AC14** `/tests` adds a "Technical design" section to the spec before the `Scenarios:` commit;
  when the design needs a new ADR, it stops with `ai:needs-human` and a question instead.
- **AC15** The mechanical red check passes when every new test fails by assertion, 501 or
  `NotImplementedError`.
- **AC16** The mechanical red check fails, naming the test, when a new test fails by an import,
  syntax, collection or fixture error, or already passes.
- **AC17** `/review-tests` reports an AC with no real scenario as a blocking `T` finding, posts an
  AC coverage table, and posts its own summary line.
- **AC18** `/implement` commits name the ACs they implement.
- **AC19** When a frozen test looks wrong, `/implement` posts a test dispute and changes no frozen
  test.
- **AC20** Over about 400 changed lines without a stated reason, `/implement` does not mark the PR
  ready and posts a proposed split.
- **AC21** `/walkthrough` posts a comment covering every changed file, ending with the walkthrough
  line for the current head, and writes the learning-folder copy.
- **AC22** The walkthrough check fails on an `owner:ai` PR with no walkthrough comment, or one whose
  head is not the PR's current head, and passes otherwise. It does not run on PRs without
  `owner:ai`.
- **AC23** `/run` does not set `ai:ready-to-merge` until the walkthrough check passes.
- **AC24** `/implement` refuses to start while a blocking `T` finding is open, and its commits change
  or delete no frozen test or `.feature` file (adding new tests is allowed).
- **AC25** `/review` posts findings with ids and ends its summary with the review line.
- **AC26** Every `/review` finding states a confidence; no `low` finding is blocking.
- **AC27** A `/review` summary lists at most 5 non-blocking findings.
- **AC28** A round 2 `/review` comments only on commits after the previous review and states, for
  each earlier finding, whether it is resolved.
- **AC29** A diff that breaks an accepted ADR gets a blocking finding citing the ADR.
- **AC30** `/qa` posts one report with ids and the QA line, and leaves the working tree clean.
- **AC31** `/qa` posts an acceptance sign-off table with a row and evidence for every AC.
- **AC32** Every `/qa` finding includes a repro and a confidence; no `low` finding is blocking, and
  at most 5 are non-blocking.
- **AC33** `/qa` runs at most about 10 probes per new endpoint or screen and commits none of them.
- **AC34** A round 2 `/qa` re-runs all suites and probes only files changed since its last run.
- **AC35** `/triage` answers every open finding with accept or reject plus a reason, and labels the
  PR `ai:disputed` if any is rejected.
- **AC36** `/run` on a PR stops at the next gate and says which gate and what the owner should do.
- **AC37** After two fix rounds with blocking findings still open, the PR gets `ai:stuck`.
- **AC38** `/triage` gives every finding `accept`, `accept, defer` or `reject` with cited evidence;
  each `accept, defer` links a new `follow-up` issue.
- **AC39** With one disputed and one accepted finding, the accepted one is fixed before the owner
  rules, and the PR does not get `ai:ready-to-merge` while the dispute is open.
- **AC40** A round 2 finding on code the fixes did not touch is non-blocking unless marked as a bug
  with a repro or a security hole.
- **AC41** On a stuck PR, `/fix` from the owner runs exactly one more round.
- **AC42** `uv run harness-step <step> <pr>` runs the step with `HARNESS_ROLE` set for its role,
  posts one run record with the token fields from the result message, and exits non-zero without
  posting if the run produced no result message.
- **AC43** `/approve-spec`, `/approve-design`, `/uphold`, `/dismiss` and `/allow-test-change` from
  anyone other than `HARNESS_OWNER` change nothing, and the next step says it ignored them.
- **AC44** `/uphold` or `/dismiss` with an id that is not an open finding on the PR changes nothing
  and replies with the open ids.
- **AC45** `/run` on a closed or merged PR, or on an issue labelled `ai:needs-human`, runs nothing and
  says why. `/run` on an issue with no PR runs `/spec`, or `/bug` if the issue is labelled `bug`.

### Bugs (v1)

- **AC46** `/bug` posts a triage comment naming the spec file and AC the bug breaks.
- **AC47** `/bug` on behaviour no AC covers opens no PR, labels the issue `ai:needs-spec`, and says
  which spec it would change.
- **AC48** `/bug` opens a draft PR labelled `owner:ai` and `bug` whose first commit is a `Red: bug
  #<issue>` test that fails, with the failing output in the PR, before any fix commit.
- **AC49** The reproduction test is tagged with the AC it covers.
- **AC50** The lead engineer's reproduction check reports a test that fails for a different reason
  than the issue describes as a blocking `T` finding, and no fix starts while it is open.
- **AC51** The reproduction check leaves a run record with the freeze point, so the test guard
  (AC62) passes a correct `/bug` PR.
- **AC52** After the fix, the reproduction test passes and the PR goes through review, QA and triage
  like a feature PR.

### Guardrails

- **AC53** The hook blocks a write outside the role's allowed paths and tells the agent why.
- **AC54** The hook blocks writes to the always-forbidden paths for every role.
- **AC55** The hook allows a write inside the allowed paths.
- **AC56** With no `HARNESS_ROLE` set (the owner's own sessions), the hook allows everything. The
  automation workflow sets `HARNESS_ROLE` on every agent job and fails the job before Claude starts
  if it is empty.
- **AC57** With an unknown `HARNESS_ROLE`, the hook blocks every write.
- **AC58** With any `HARNESS_ROLE`, a write to `harness/` or `.harness/` is blocked.
- **AC59** If the hook cannot read its input or its config, it blocks (exit code 2) and says why.
- **AC60** The test guard fails a PR when a frozen test or `.feature` file was changed or deleted
  after the freeze point, and passes when the owner commented `/allow-test-change` or nothing
  frozen changed.
- **AC61** The test guard passes when the only test changes after the freeze point are new test
  files or new tests added to existing files.
- **AC62** The test guard fails an `owner:ai` PR that has implementation commits but no recorded
  freeze point, and says so.

### Deterministic loop

- **AC63** `harness-ledger` refuses a change that breaks the schema or an allowed status move (for
  example `dismissed` to `open`), and leaves the ledger unchanged.
- **AC64** The ledger comment is created on the first finding and updated in place afterwards; a
  second ledger comment is never created.
- **AC65** A blocking finding with no cited rule, AC or ADR is posted as non-blocking, with a note
  saying why.
- **AC66** A blocking finding marked as a bug without a concrete input or failing test is posted as
  non-blocking.
- **AC67** A `low` confidence finding is always posted as non-blocking.
- **AC68** In round 2, a finding on lines the fixes did not change is posted as non-blocking unless
  it is a bug with evidence or a security finding.
- **AC69** An accepted bug finding cannot move to `resolved` unless the fix adds a test that failed
  on the commit before the fix.
- **AC70** A fix that reverts lines changed by an earlier fix in the same PR stops the loop with
  `ai:stuck` and names the lines; no further review runs.
- **AC71** A finding matching a `resolved` one (same rule, file and line range) stops the loop the
  same way.
- **AC72** The metrics script lists finding kinds (rule cited) seen on 3 or more PRs.

### Metrics script

Positive:

- **AC73** A merged PR labelled `owner:ai`, opened 2026-12-01T10:00:00Z and merged
  2026-12-01T13:30:00Z with 120 additions and 30 deletions, becomes one row with owner `ai`, state
  `merged`, lead_time_hours `3.5` and changed_lines `150`.
- **AC74** Rows are sorted by PR number (PRs 7, 3, 12 give rows 3, 7, 12).
- **AC75** With two review summary lines, `blocking=2 nonblocking=3` then `blocking=0 nonblocking=1`,
  the row has review_runs `2`, blocking_first `2`, nonblocking_first `3`.
- **AC76** Findings are judged by the rule above: one accepted by the engineer, one dismissed by the
  owner, one with the owner's thumbs up, one with no answer give findings_valid `2`,
  findings_invalid `1`, findings_unjudged `1`.
- **AC77** An issue labelled `escaped-defect` whose body says `Defect from #12` gives row 12
  escaped_defects `1`.
- **AC78** Run records `role=engineer turns=20 duration_s=300` and `role=lead-engineer turns=10
  duration_s=1500` give ai_runs `2`, turns_eng `20`, turns_lead `10`, ai_duration_min `30.0`.
- **AC79** Run records with token fields fill the per-role and per-step token columns,
  `cache_read_share` and `est_usd_total`.
- **AC80** On a PR with `/review` round 1 and 2, one `/fix` and one run that ended `stuck`, only
  the round 2 review, the fix and the stuck run count towards `tokens_rework` and `est_usd_rework`.
- **AC81** A PR whose spec lists AC1 to AC7 has ac_count `7`; a PR with no spec file has an empty
  ac_count.
- **AC82** Run records with two different `harness` hashes give both in harness_versions, in
  first-seen order.
- **AC83** A run record without token fields (older format) still counts for runs, turns and
  duration, and leaves the token columns empty rather than zero.
- **AC84** Every check run on the PR's first commit succeeded, skipped or was neutral:
  ci_first_pass `true`.
- **AC85** Three commits before the first review summary and two after: rework_commits `2`.
- **AC86** Test-review and QA lines fill test_review_blocking_first, qa_runs and qa_blocking_first.
- **AC87** Two `accept` and one `reject` triage replies, one `/uphold` and one `/dismiss` give
  findings_accepted `2`, findings_rejected `1`, disputes_upheld `1`, disputes_dismissed `1`.

Negative:

- **AC88** No `GITHUB_TOKEN`: exit code 2, the message says "Set GITHUB_TOKEN", the CSV is unchanged.
- **AC89** GitHub answers 401: exit code 1, the message says the token was refused, the CSV is
  unchanged.
- **AC90** GitHub answers 429, or 403 with `x-ratelimit-remaining: 0`: exit code 1, the message says when
  the limit resets, the CSV is unchanged.
- **AC91** A malformed summary line (`harness-review v1 project=vaikhari blocking=two`) is ignored: review_runs `0`,
  blocking_first empty.
- **AC92** A reaction or reply from anyone other than the owner does not judge a finding.
- **AC93** A summary line from an account other than the bots and the owner is ignored.
- **AC94** One failed check run on the first commit, even if a later commit passed: ci_first_pass
  `false`.

Edge:

- **AC95** An open PR has state `open` and an empty lead_time_hours; a PR closed without merging has
  state `closed` and an empty lead_time_hours.
- **AC96** A PR with no owner label has an empty owner.
- **AC97** A PR with both owner labels stops the run with exit code 1, names the PR, and leaves the
  CSV unchanged.
- **AC98** 130 PRs over two API pages give 130 rows; no PRs give only the header row.
- **AC99** No check runs on the first commit: ci_first_pass empty.
- **AC100** A title with commas and quotes (`Fix "login", again`) reads back unchanged from the CSV.

### Automation (v1.1, checked live on `main` with throwaway issues)

- **AC101** The `ready` label from `HARNESS_OWNER` runs `/spec`; from anyone else, or with
  `HARNESS_ENABLED` off, nothing runs.
- **AC102** For a spec that changes screens, `/approve-spec` runs nothing more and the PR waits for
  `/approve-design`. Otherwise `/approve-spec` (or `/approve-design`) from `HARNESS_OWNER` runs tests, test review, triage, implement, review, QA and
  triage as separate jobs.
- **AC103** Two features started together run one after the other.
- **AC104** `review.yml` does not review PRs labelled `owner:ai`.
- **AC105** Every job leaves a run record with token fields. The first three live features also record by hand how much
  of the 5-hour subscription window they used.

### Design (v1.1)

- **AC106** `/design` adds artboards for the default, loading, empty and error states and every state
  the ACs name, at mobile and desktop (tablet only where the layout differs), and writes the canvas
  link and version id into the spec.
- **AC107** `/design` on a spec with no screen changes does nothing and says so.
- **AC108** `/design-check` posts `Q` findings for differences, citing the artboard and breakpoint,
  and its QA summary line.
- **AC109** The CI design checks fail a build with a hard-coded colour, horizontal overflow at any
  breakpoint, or an AC-named element missing.

### Project data

- **AC110** The harness scripts read the project id, repository, owner-only paths and caps from
  `.harness/project.toml`; with that file missing they stop with a clear message and change nothing.
- **AC111** Markers carrying another project's id are ignored by the metrics script and the ledger.

### Writing

- **AC112** Each agent file states its role's writing row from "How each role writes", and
  `/review` raises a non-blocking finding for padded text or text in the wrong register, citing
  that table.

## Non-behavioural criteria

- [ ] Lint, format, types and tests pass in CI, including a new `harness` job.
- [ ] At least 80% of changed lines in `harness/` covered.
- [ ] Hook and test-guard logic live in `harness/` as tested Python; the hook entry is a thin wrapper.
- [ ] Labels created once with `gh api`, slowly.
- [ ] No project name, repository or login appears in `harness/` code; only in `.harness/`.

## Delivery

- v1 by 13 Dec (agreed): agent files, commands, hooks, test guard, review and QA lines, metrics script.
  One code PR, about 400 lines plus Markdown agent files; split if over.
- v1.1 by 20 Dec (agreed): the automation workflow and labels, checked live; the designer agent,
  the visual-language record and the design checks.
- After M1: the design-check rubric, written with the owner in a Q&A.
- M2 (evals): a fixed set of 3 to 5 benchmark issues, replayed on each harness version to compare
  tokens per AC at equal quality (escaped defects, `human-catch`, CI first pass, dismissed
  findings). Baseline first: no harness tuning until about 5 features have run.
- This PR also changes rule 2 in `CLAUDE.md` and the scenarios section of `testing.md` from
  "approve Gherkin scenarios" to "approve acceptance criteria", so this spec does not merge against
  a blocking rule.
- Later docs PR: `specs.md` (spec writing), `qa.md`, the stage-to-rules map, the visual-language
  record, and the spec template's sections.

## Decisions

- Five role agents with handoffs through files (owner, 2026-12-05).
- Requirements intake: issue forms, `/issue` Q&A with the owner's OK before creating, `/spec`
  question round and assumptions, AC sources; `/plan` from the roadmap later, after M1 (owner,
  2026-12-05).
- Bugs get their own command (`/bug`), not their own agent; reproduce first (owner, 2026-12-05).
- The product owner writes journeys and ACs; the engineer writes Gherkin (owner, 2026-12-05).
- Findings loop with engineer accept or reject, owner rules on disputes, max 2 rounds (owner, 2026-12-05).
- Sonnet for every agent on Pro; revisit Opus for the reviewer after usage data (owner, 2026-12-05).
- The lead engineer reviews scenarios and tests before any code (owner, 2026-12-05).
- Deterministic loop: script-kept finding ledger, evidence check that downgrades unsupported
  blocking findings, accepted bugs become tests, oscillation stop, monthly ratchet; Claude writes
  the scripts in `harness/` (owner, 2026-12-06).
- Triage: every finding answered, defer opens a follow-up issue, rejections cite evidence and go
  to the owner, disputes do not stall fixes, no moving goalposts, stuck PRs need the owner's
  `/fix` per extra round (owner, 2026-12-06).
- `/qa`: suites, test client and mocked Playwright until spec 013; sign-off table per AC; ~10
  probes per endpoint or screen; same confidence and cap rules; incremental probes (owner,
  2026-12-06).
- `/review`: confidence per finding, cap of 5 non-blocking, incremental re-review, ADR and
  simpler-design check (owner, 2026-12-06).
- `/implement`: commit per AC group, test disputes instead of edits, split over ~400 lines;
  `/walkthrough` is a hard gate on AI PRs (owner, 2026-12-06).
- `/tests` details: engineer writes the contract (no extra gate), stubs allowed in the red commit,
  mechanical red check before the LLM test review, frozen tests may not change but new tests may be
  added (owner, 2026-12-06).
- The AC gate replaces the Gherkin gate for all work, the owner's included (owner, 2026-12-05).
- Designer agent; designs stay in the claude.ai canvas; separate design gate; rubric drafted by
  Claude in a Q&A and approved by the owner (owner, 2026-12-05).
- Claude builds the ledger, evidence check and oscillation scripts and walks the owner through
  them (owner, 2026-12-06).
- Project data stays per project in `.harness/`; the harness code names no project (owner,
  2026-12-06).
- Design: visual-language record approved first; default, loading, empty, error and AC-named
  states; mobile and desktop, tablet only if different; owner comments in the canvas, no round cap;
  no new tokens without a record change (owner, 2026-12-06).
- Each role writes in its own register; clarity, correctness, consistency; quality over quantity
  (owner, 2026-12-06).
- ADR 0006 records the harness design so it can be revisited as the process evolves (owner,
  2026-12-05). No new tech: Claude Code agents, skills and hooks are features of a tool in use.
