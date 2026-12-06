# 010: LLM provider layer

- **Status:** scenarios approved by the owner in a Q&A, 2026-12-04; awaiting PR approval
- **Owner:** hand-written (Ravi): the Protocol, the Claude adapter, its errors and the CLI. Claude
  writes the failing tests from this spec, the settings fields and `.env.example` (Ravi,
  2026-11-29).
- **Phase:** 1

## Goal

The backend can send a conversation to an LLM and get a reply back through one provider-agnostic
interface, with Claude as the only provider for now. A developer can make the first real Claude
call from the command line, before auth exists, because ADR 0005 keeps `POST /conversations` at 501
until then.

## Out of scope

- Wiring the provider into `POST /conversations` or any endpoint. That needs auth (spec 011) and a
  per-user rate limit (`security.md`), and leaves the ADR 0005 allowlist then.
- Prompts and tutor behaviour. This spec sends whatever system prompt and turns it is given.
- Structured output (the tutor's Pydantic models), tool use and streaming. Each comes in its own
  spec when a feature needs it (Ravi, 2026-11-30).
- A hand-written retry loop with backoff. We use the SDK's built-in retry for now; writing our own
  is a later learning exercise (Ravi, 2026-11-29).
- Token budgets per user or per conversation (guardrails, Ravi's area).
- Evals. The live test below checks wiring, not quality.

## Contract

Named "Contract", not "API contract" as in the template, because this layer has no HTTP API.
Behaviour only. The owner picks the names and shapes of the code.

### Settings (`tutor.config.Settings`, env prefix `TUTOR_`)

| Setting | Meaning | Default in code | `.env.example` |
|---|---|---|---|
| `TUTOR_LLM_MODEL` | Model id sent to the provider | none | `claude-haiku-5-5` |
| `TUTOR_ANTHROPIC_API_KEY` | Claude API key, a secret value | none | empty |
| `TUTOR_LLM_TIMEOUT_SECONDS` | Time limit for one attempt | 30 | 30 |
| `TUTOR_LLM_MAX_RETRIES` | Retries after the first attempt | 2 | 2 |
| `TUTOR_LLM_MAX_OUTPUT_TOKENS` | Token cap for one reply | 1024 | 1024 |
| `TUTOR_LLM_EFFORT` | How much the model reasons before answering (`low`, `medium`, `high`) | `low` | `low` |

- Switching model is a config change only (Ravi, 2026-11-29). No model id appears in code.
- Effort is set because the model's hidden reasoning (thinking) counts toward the output cap and
  is billed as output; `low` keeps chat replies from being cut short (Ravi, 2026-12-04).
- The app and CI start without the model and key. Only building the Claude adapter needs them.

### The provider interface (a `Protocol` in `src/tutor/adapters/`)

One operation: **complete a conversation.**

- Input: a system prompt (text), and a list of turns, each with a role (user or assistant) and
  text. The first and the last turn are from the user.
- Output: a reply with the reply text, a stop reason (`end_turn` or `max_tokens`) and token usage
  (input tokens, output tokens).
- Non-streaming: the call returns when the whole reply is in.

### Errors

The adapter turns provider and SDK errors into the layer's own errors, so no SDK type leaves
`adapters/` (`architecture.md`).

| Situation | Error | Retried first? |
|---|---|---|
| Every attempt timed out | timeout | yes |
| Rate limited (429) on every attempt | rate limited | yes |
| Provider down or overloaded (5xx, connection failure) on every attempt | provider unavailable | yes |
| Request rejected (400, 404, 422) | bad request | no |
| Key missing at build time, or rejected (401, 403) | not configured | no |
| The model refused (stop reason `refusal`) | refused | no |
| Invalid input (empty turns, wrong first or last role, empty text) | bad request, before any call | no |

Retries are the SDK's own (it retries 408, 409, 429, 5xx and connection errors), set from
`TUTOR_LLM_MAX_RETRIES`.

### CLI

`uv run tutor-llm "<message>" [--system <file>]`, standard library `argparse`.

- Sends one user turn, with the system prompt read from the file if given (prompts are files, never
  inline strings, `architecture.md`). Without `--system` the system prompt is empty.
- Prints the reply text, then a line with the stop reason and token usage.
- Exit codes: 0 on success, 1 on a provider error (with a one-line message), 2 on wrong usage
  (argparse's own).
- Never prints or logs the API key.

## Test scenarios

Claude writes these as failing tests first; the owner writes the code that makes them pass.
Unit and BDD tests replace the network with a stub of the Claude API (the SDK client gets a fake
HTTP transport), so they cost nothing and are deterministic. Only the `@live` scenario reaches the
real API. Feature file: `backend/tests/features/010-llm-provider-layer.feature`.

### Positive

```gherkin
Feature: LLM provider layer

  @smoke
  Scenario: A conversation gets a reply with stop reason and usage
    Given the Claude API answers "Stub reply one." with stop reason "end_turn"
    And reports 12 input tokens and 6 output tokens
    When the provider completes a conversation with one user turn
    Then the reply text is "Stub reply one."
    And the stop reason is "end_turn"
    And the usage is 12 input tokens and 6 output tokens

  Scenario: The request uses the configured model, token cap, effort and timeout
    Given the settings name model "model-a", a token cap of 300, effort "low" and a timeout of 15 seconds
    When the provider completes a conversation
    Then the Claude API receives model "model-a", max tokens 300 and effort "low"
    And the request has a timeout of 15 seconds

  Scenario: Changing the model setting changes the model sent
    Given the settings name model "model-b"
    When the provider completes a conversation
    Then the Claude API receives model "model-b"

  Scenario: System prompt and turns are sent in order
    Given a system prompt "Be brief."
    And the turns user "one", assistant "two", user "three"
    When the provider completes the conversation
    Then the Claude API receives the system prompt "Be brief."
    And it receives the three turns in the same order and roles

  Scenario: A reply cut off by the token cap is still a reply
    Given the Claude API answers "Stub reply cut" with stop reason "max_tokens"
    When the provider completes a conversation
    Then the reply text is "Stub reply cut"
    And the stop reason is "max_tokens"

  Scenario: Only text is returned when the response also holds thinking blocks
    Given the Claude API answers with a thinking block and then the text "Stub text."
    When the provider completes a conversation
    Then the reply text is "Stub text."

  Scenario: A rate limit that clears on retry still returns the reply
    Given the Claude API answers 429 once and then a normal reply
    And the settings allow 2 retries
    When the provider completes a conversation
    Then the reply is returned
    And the Claude API was called 2 times

  @smoke
  Scenario: The CLI prints the reply and the usage
    Given the Claude API answers "Stub hello." with 5 input tokens and 2 output tokens
    When I run tutor-llm with the message "Hi"
    Then it prints "Stub hello."
    And it prints the stop reason "end_turn" and usage 5 in, 2 out
    And it exits with code 0

  Scenario: The CLI reads the system prompt from a file
    Given a file containing "Be brief."
    When I run tutor-llm with the message "Hi" and that file as --system
    Then the Claude API receives the system prompt "Be brief."
```

### Negative

```gherkin
  Scenario: Building the adapter without a model setting fails clearly
    Given no model is set
    When the Claude adapter is built
    Then it fails with a not-configured error that names TUTOR_LLM_MODEL

  Scenario: Building the adapter without an API key fails clearly
    Given no API key is set
    When the Claude adapter is built
    Then it fails with a not-configured error that names TUTOR_ANTHROPIC_API_KEY

  Scenario: The app starts without LLM settings
    Given no model and no API key are set
    When the app is created
    Then GET /health answers 200

  Scenario Outline: A rejected API key is a not-configured error and is not retried
    Given the Claude API answers <status>
    When the provider completes a conversation
    Then it fails with a not-configured error
    And the Claude API was called 1 time

    Examples:
      | status |
      | 401    |
      | 403    |

  Scenario: A rate limit on every attempt becomes a rate-limited error
    Given the Claude API answers 429 every time
    And the settings allow 2 retries
    When the provider completes a conversation
    Then it fails with a rate-limited error
    And the Claude API was called 3 times

  Scenario: A provider outage becomes a provider-unavailable error
    Given the Claude API answers 529 every time
    When the provider completes a conversation
    Then it fails with a provider-unavailable error

  Scenario: A timeout on every attempt becomes a timeout error
    Given the Claude API never answers within the timeout
    When the provider completes a conversation
    Then it fails with a timeout error

  Scenario Outline: A rejected request becomes a bad-request error and is not retried
    Given the Claude API answers <status>
    When the provider completes a conversation
    Then it fails with a bad-request error
    And the Claude API was called 1 time

    Examples:
      | status |
      | 400    |
      | 404    |
      | 422    |

  Scenario: A refusal becomes a refused error
    Given the Claude API answers with stop reason "refusal"
    When the provider completes a conversation
    Then it fails with a refused error

  Scenario: No SDK error leaves the adapter
    Given the Claude API answers 500 every time
    When the provider completes a conversation
    Then the error raised is one of the provider layer's own errors, not an SDK error

  Scenario: The CLI reports a provider error without a stack trace
    Given the Claude API answers 529 every time
    When I run tutor-llm with the message "Hi"
    Then it prints a one-line provider-unavailable message
    And it exits with code 1

  Scenario: The CLI without a message shows usage
    When I run tutor-llm with no arguments
    Then it exits with code 2

  Scenario: The CLI with a missing system prompt file fails before any call
    When I run tutor-llm with the message "Hi" and a --system file that does not exist
    Then it exits with a non-zero code
    And the Claude API was not called

  Scenario: The API key never appears in output or logs
    Given the API key is "test-key-do-not-print"
    And the Claude API answers 401
    When I run tutor-llm with the message "Hi"
    Then neither the output nor the captured logs contain "test-key-do-not-print"
```

### Edge cases

```gherkin
  Scenario: An empty list of turns is rejected before any call
    When the provider completes a conversation with no turns
    Then it fails with a bad-request error
    And the Claude API was not called

  Scenario: A conversation that starts with the assistant is rejected
    When the provider completes a conversation whose first turn is from the assistant
    Then it fails with a bad-request error
    And the Claude API was not called

  Scenario: A conversation that ends with the assistant is rejected
    When the provider completes a conversation whose last turn is from the assistant
    Then it fails with a bad-request error
    And the Claude API was not called

  Scenario: A turn with empty text is rejected
    When the provider completes a conversation with a user turn of ""
    Then it fails with a bad-request error
    And the Claude API was not called

  Scenario: Zero retries means a single attempt
    Given the settings allow 0 retries
    And the Claude API answers 429 every time
    When the provider completes a conversation
    Then the Claude API was called 1 time

  @live
  Scenario: A real call to Claude returns a well-formed reply
    Given TUTOR_RUN_LIVE_TESTS is "1" and a real API key and model are set
    When the provider completes a conversation with the user turn "Say hello."
    Then the reply text is not empty
    And the stop reason is "end_turn" or "max_tokens"
    And input and output tokens are both above zero
```

The `@live` scenario is skipped unless `TUTOR_RUN_LIVE_TESTS=1` is set; CI never sets it (root
`CLAUDE.md` rule 8). It is a recorded exception to `testing.md`'s "no network" rule: it checks that
the real wiring works (model id, parameters, SDK version), and it checks shape only, never wording.
It uses a token cap of 50, so a run costs a fraction of a cent.

## Non-behavioural criteria

- [ ] No `anthropic` import outside the Claude adapter module (`architecture.md`).
- [ ] No model id in code; `.env.example` lists the new settings with safe values.
- [ ] New dependency `anthropic` has a one-line reason in the code PR (`security.md`). It is a
      library in the existing stack, so no ADR.
- [ ] The `live` pytest marker is registered, and a plain `uv run pytest` skips it.
- [ ] Lint, format, types (pyright strict) and tests pass in CI. At least 80% of changed lines
      covered.

## Decisions

- ADR 0005: endpoints stay 501 until auth, hence the CLI.
- `architecture.md`, AI-specific rules: Protocol, no SDK import outside its adapter, timeout, retry
  and token cap on every call.
- Owner's answers, 2026-11-29 and 2026-11-30 (thread "Spec the LLM provider layer"): Haiku 5.5 for
  now, switch by config; SDK retry; domain errors; key in Settings; CLI; live test; Claude writes
  the tests, scenarios approved in a Q&A first.

## Notes

- The tutor speaks first on screen (spec 003), but the turns sent to the API start with a user
  turn. The tutor's opening comes from a hidden kick-off user turn (from a prompt file, never shown
  to the learner) that the owner's orchestration adds; Claude's reply to it is the opening line.
  If the docs or the live test show the API accepts an assistant turn first, drop that edge case
  (owner, 2026-12-04).

- Before the first live call, set a monthly spend limit in the Anthropic Console.
- The SDK's default timeout is 10 minutes and its default retries are 2; we set both explicitly.
  A slow provider can take up to timeout × (retries + 1) in total, 90 seconds with the defaults
  above. (Source: the anthropic SDK client options, checked 2026-11-29.)
- Retry tests: the SDK waits between retries (backoff), which would slow the suite. The tests keep
  that wait near zero without changing the behaviour under test.
