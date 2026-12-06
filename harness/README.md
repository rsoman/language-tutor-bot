# Harness

The AI delivery harness (spec 014, plan `docs/plans/014-harness-v1.md`, ADR 0006). It names no
project: each project's settings live in its own `.harness/project.toml`.

## Run the checks

```bash
cd harness
uv sync
uv run ruff check . && uv run ruff format --check . && uv run pyright
uv run pytest --cov=harness
```

## What is here so far

| Module | Does | Spec |
|---|---|---|
| `project.py` | Reads `.harness/project.toml`; stops with a clear message if missing | AC35 |
| `paths.py` | Matches paths against the settings' folder and glob patterns | AC29 |
| `guard.py` | Decides whether a role may make a tool call | AC29 |
| `hook.py` | `harness-hook`: the PreToolUse hook entry; exits 0 or 2, never 1 | AC29 |
| `testguard.py` | `harness-test-guard`: frozen tests may not change after the freeze point | AC12 |
| `markers.py` | Reads `<!-- harness-<kind> v1 project=<id> ... -->` markers | AC35 |
| `ledger.py` | The finding ledger: schema, allowed status moves, one PR comment per project | AC20, AC22 |
| `evidence.py` | Downgrades blocking findings that lack evidence | AC16, AC19 |
| `loopstop.py` | Regression proof for bug fixes, reverted fixes, recurring findings | AC20, AC21 |
| `github.py` | Small GitHub REST client (paged reads, plain errors for 401 and rate limits) | AC33 |
| `runrecord.py` | Builds and reads run records; the harness version hash | AC31 |
| `step.py` | `harness-step <step> <pr>`: runs a step with its role, posts the run record | AC31 |
| `ledgercli.py` | `harness-ledger show/add/move`: the only way agents change the ledger | AC19 to AC22 |
| `metrics.py` | `harness-metrics`: builds the weekly metrics file and the ratchet list | AC32 to AC35 |
| `redcheck.py` | Runs the PR's new tests once; each must fail by assertion or NotImplementedError | AC10 |
| `walkthrough.py` | `harness-walkthrough-check`: walkthrough for the current head on owner:ai PRs | AC23 |
| `metricsource.py` | Reads PRs, comments, commits, checks and specs for the metrics | AC32 |

## The team

Role definitions are in `.claude/agents/` (product-owner, designer, engineer, lead-engineer, qa),
commands in `.claude/skills/` (`/issue`, `/spec`, `/tests`, `/review-tests`, `/implement`,
`/review`, `/qa`, `/triage`, `/fix`, `/bug`, `/walkthrough`, `/run`), issue forms in
`.github/ISSUE_TEMPLATE/`. `tests/test_team_files.py` checks they exist and that none can merge.

## Run a step by hand

```bash
export GITHUB_TOKEN=$(gh auth token) HARNESS_OWNER=<your login>
uv run --project harness harness-step review 42
```

## Weekly metrics

```bash
export GITHUB_TOKEN=$(gh auth token) HARNESS_OWNER=<your login>
uv run --project harness harness-metrics     # writes .harness/metrics/prs.csv, then commit it
```

It reads every PR (about five API reads each) and replaces the file only if the whole run works.

The hook runs through `.claude/hooks/guard.sh` (registered in `.claude/settings.json`) only when
`HARNESS_ROLE` is set, so the owner's own sessions are never blocked.
