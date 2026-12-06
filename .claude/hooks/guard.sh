#!/usr/bin/env bash
# PreToolUse guard (spec 014 AC29, plan "Guardrails").
# Owner's own sessions (no HARNESS_ROLE) pass straight through. For agent roles, the Python hook
# decides; any failure here (uv missing, crash) exits 2, because Claude Code ignores exit code 1.
if [ -z "${HARNESS_ROLE:-}" ]; then
  exit 0
fi
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
uv run --quiet --project "$root/harness" harness-hook
code=$?
if [ "$code" -ne 0 ] && [ "$code" -ne 2 ]; then
  echo "Harness guard could not run (exit $code); blocked." >&2
  exit 2
fi
exit "$code"
