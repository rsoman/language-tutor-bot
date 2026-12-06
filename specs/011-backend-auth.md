# 011: Backend auth (checking Neon Auth tokens)

- **Status:** draft
- **Owner:** hand-written by Ravi (all backend code: settings, the auth adapter, the current-user
  dependency, the `User` model, `GET /me`, the route protection). Claude writes the tests from the
  scenarios below (owner's decision, 2026-11-29). Changed on 2026-12-05 (owner's decision): Ravi
  wrote the settings, the models and a first key set cache; Claude finished the cache and wrote
  the rest (token check, route protection, `GET /me`), with a code walkthrough for Ravi's review.
- **Phase:** 1
- **Builds on:** ADR 0003 (Neon Auth), ADR 0005 (public stubs until auth). Specs 003 to 006 are on
  main with their 501 stubs. The login screens are spec 012.

## Goal

The backend knows who is calling. Every endpoint except `GET /health` and `GET /languages` needs a
valid Neon Auth token, and answers 401 without one. Routers receive a plain `User`, never a token.
This ends the ADR 0005 exception: the stubs leave the public allowlist.

## Out of scope

- The login, sign-up, password reset and sign-out screens (spec 012). Neon Auth runs those flows;
  the backend takes no part in them.
- 403 tests. No endpoint holds user data yet. Each feature spec adds its 403 tests when its
  endpoints get real data (owner's decision, 2026-11-29; see Decisions).
- App tables that reference `neon_auth.user`, and any database connection. Checking a token needs
  only the JWKS.
- Per-user rate limits (`security.md`). They come with the first LLM endpoint that has real logic.
- Production email sender and the Neon Auth production checklist (pre-launch list).
- Moving the language choice from `localStorage` to the user profile (follow-up spec).
- MFA and passkeys (ADR 0003: not available in Neon Auth yet).

## How the token gets here

Verified in Neon's docs on 2026-11-29 ([JWT guide](https://neon.com/docs/auth/guides/plugins/jwt),
[authentication flow](https://neon.com/docs/auth/authentication-flow)):

- Neon Auth's session cookie (`__Secure-neon-auth.session_token`) is an opaque token, not a JWT, so
  this backend cannot check it.
- The frontend asks the Neon Auth SDK for a JWT (`authClient.getSession()`), keeps it in memory,
  and sends it as `Authorization: Bearer <jwt>` on every API call (spec 012).
- Tokens expire after 15 minutes. The SDK fetches a fresh one when the cached one is about to expire.
- Keys are published at `<Neon Auth URL>/.well-known/jwks.json`. Tokens are signed with EdDSA
  (Ed25519). `iss` and `aud` are both the **origin** of the Neon Auth URL, not the full URL.

ADR 0003's same-origin rule still holds: it keeps Neon Auth's own cookies working for the SDK.

## Configuration

- `TUTOR_NEON_AUTH_URL`: the Neon Auth URL of the environment (dev and prod are separate Neon
  projects, ADR 0002). No default. The app refuses to start without it, except in the `test`
  environment, where tests supply a fake key set.
- Issuer and audience are derived from it (its origin), not configured separately, so they cannot
  drift apart.
- The app also refuses to start if the URL is not a usable `https://` URL with a host, so a typo
  fails at start-up instead of turning every sign-in into a puzzling 401. Plain `http://` is
  accepted only for `localhost` and `127.0.0.1` (local tools); anywhere else the keys could be
  swapped in transit. Reachability is not checked at start-up: a Neon outage must not stop the
  app from starting (owner, 2026-12-06).

## Token check (the auth adapter)

A request is signed in only if all of these hold. Otherwise the answer is 401.

1. It has an `Authorization` header with the `Bearer` scheme (case-insensitive) and one token.
   Tokens in the query string or in cookies are ignored.
2. The token's header names algorithm `EdDSA`. Any other algorithm, `none` included, is rejected
   before any signature check.
3. Its `kid` is in the key set and the signature verifies with that key.
4. `iss` equals the configured origin. `aud` equals it, or is a list that contains it
   (RFC 7519, section 4.1.3).
5. `exp` is in the future. If `nbf` is present, it is not in the future. Allowed clock skew:
   30 seconds (owner, 2026-11-30).
6. `sub` is present and not empty.

Key set handling:

- The key set is fetched on first use and kept in memory.
- A token whose `kid` is not in the cached set makes the adapter fetch the key set again, at most
  once per 60 seconds, so random `kid` values cannot make it hammer Neon. Still unknown: 401.
  If that refetch fails while keys are cached, the answer is also 401: the token's key is not one
  we know.
- The cached set has a maximum age of 1 hour. The first request after that refreshes it, so a key
  Neon retires or revokes stops being trusted within the hour. If the refresh fails, the cached keys
  stay in use, so a Neon outage does not sign everyone out. While the refresh keeps failing, it is
  retried at most once per 60 seconds, so an outage does not make every request wait for a fetch
  that times out (owner, 2026-12-06).
- If the key set cannot be fetched and none is cached: 503. After a failed first fetch, the next
  attempt waits at least 10 seconds; requests in between get the 503 at once instead of queuing
  behind fetches that time out. Short, so a brief blip at start-up costs at most 10 seconds of
  503s (owner, 2026-12-06).

The adapter sits behind a `Protocol` (architecture.md: auth is something we may swap, ADR 0003's
Cognito fallback). Tests replace it, or its key-set source, through a FastAPI dependency override,
so no test touches the network or the real clock.

## API contract

### Protected by default

Every route is protected unless it is on the public list. The list lives in one module and holds:

| Route | Why public |
|---|---|
| `GET /health` | Load balancer and uptime checks |
| `GET /languages` | Plain reference data. The frontend also needs it before sign-in is checked |

`public_stubs.py` (ADR 0005) is emptied and removed. These routes become protected, and still
answer 501 once signed in, so the frontend contract does not change:

| Route | Spec |
|---|---|
| `POST /conversations` | 003 |
| `POST /conversations/{conversation_id}/turns` | 003 |
| `GET /words/lookup` | 004 |
| `GET /scenarios` | 005 |
| `GET /grammar/topics` | 006 |

A route added later is protected unless someone adds it to the public list, which needs a reason in
its spec.

FastAPI's API docs (`/docs`, `/redoc`, `/openapi.json`) are served only in the `local` and `test`
environments; elsewhere they answer 404. They sit outside the sign-in check, and a browser cannot
send a token when it opens `/docs`, so switching them off is how they stay private. The frontend's
types are generated from the app's schema in code (ADR 0004), not from the URL (owner, 2026-12-06).

### Failure answers

- `401` `{"detail": "Not signed in"}` with header `WWW-Authenticate: Bearer`. Every reason in
  "Token check" gets this same answer, so a caller cannot probe which check failed.
- `503` `{"detail": "Sign-in check unavailable"}` when the key set cannot be fetched and none is
  cached.
- On a protected route, auth runs before input validation: a request without a token and with bad
  input gets 401, not 422.

### `GET /me`

The signed-in user, so the frontend can show who is signed in and tests have a simple protected
route that does not answer 501.

```json
{ "id": "<the token's sub>", "email": "learner@example.com" }
```

- `id` is the token's `sub`, which is the user's id in `neon_auth.user`.
- `email` is the token's `email` claim, or `null` if the token has none.
- Ravi writes the response model. The frontend type is generated from OpenAPI.

## Test scenarios

Approved by the owner before any code (`docs/conventions/testing.md`), walked through in Q&A first.

Scenarios go in `backend/tests/features/011-backend-auth.feature`, word for word. The fake key set
holds one Ed25519 key, `key-1`. A "valid token" is signed with `key-1`, has the configured issuer
and audience, `sub` `user-1`, `email` `learner@example.com`, and expires in 10 minutes. The clock
is fixed.

```gherkin
Feature: Backend auth

  Background:
    Given the auth service publishes the key "key-1"
```

### Positive

```gherkin
  @smoke
  Scenario: A signed-in learner sees who they are
    Given the learner has a valid token
    When the learner calls GET /me
    Then the response status is 200
    And the response has id "user-1" and email "learner@example.com"

  Scenario: A token without an email still signs the learner in
    Given the learner has a valid token without an email
    When the learner calls GET /me
    Then the response status is 200
    And the response has id "user-1" and no email

  Scenario: A token meant for several audiences, ours among them, is accepted
    Given the learner has a valid token whose audience is a list that includes the service
    When the learner calls GET /me
    Then the response status is 200

  Scenario Outline: Signed-in calls reach the stubs, which still answer 501
    Given the learner has a valid token
    When the learner calls <route> with valid input
    Then the response status is 501

    Examples:
      | route                                       |
      | POST /conversations                         |
      | POST /conversations/{conversation_id}/turns |
      | GET /words/lookup                           |
      | GET /scenarios                              |
      | GET /grammar/topics                         |

  Scenario Outline: Public routes need no token
    Given the learner has no token
    When the learner calls <route>
    Then the response status is 200

    Examples:
      | route          |
      | GET /health    |
      | GET /languages |

  Scenario: A token signed with a newly published key is accepted
    Given the auth service also publishes the key "key-2" after the backend cached its keys
    And the learner has a valid token signed with "key-2"
    When the learner calls GET /me
    Then the response status is 200
```

### Negative

```gherkin
  Scenario Outline: Protected routes refuse a call without a token
    Given the learner has no token
    When the learner calls <route> with valid input
    Then the response status is 401
    And the response says "Not signed in"
    And the response asks for a Bearer token

    Examples:
      | route                                       |
      | GET /me                                     |
      | POST /conversations                         |
      | POST /conversations/{conversation_id}/turns |
      | GET /words/lookup                           |
      | GET /scenarios                              |
      | GET /grammar/topics                         |

  Scenario Outline: A bad token is refused with the same answer
    Given the learner has a token that <problem>
    When the learner calls GET /me
    Then the response status is 401
    And the response says "Not signed in"

    Examples:
      | problem                                      |
      | expired a minute ago                         |
      | was issued by another auth service           |
      | is meant for another audience                |
      | is meant for a list of other audiences       |
      | is signed with a key the service never published |
      | has a changed payload after signing          |
      | uses algorithm "none"                        |
      | uses algorithm "HS256" with the public key as secret |
      | has no subject                               |
      | is not a JWT at all                          |

  Scenario Outline: A malformed Authorization header is refused
    Given the learner sends the Authorization header "<header>"
    When the learner calls GET /me
    Then the response status is 401

    Examples:
      | header                    |
      | Basic dXNlcjpwYXNz        |
      | Bearer                    |
      | Bearer <valid> <valid>    |
      | <valid>                   |

  Scenario: A token in the query string is ignored
    Given the learner has a valid token
    When the learner calls GET /me with the token in the query string and no header
    Then the response status is 401

  Scenario: A token in a cookie is ignored
    Given the learner has a valid token
    When the learner calls GET /me with the token in a cookie and no header
    Then the response status is 401

  Scenario: The auth service cannot be reached before any key is cached
    Given the auth service cannot be reached
    And the backend has no cached keys
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 503
    And the response says "Sign-in check unavailable"

  Scenario: Before any key is cached, a failed fetch is retried at most every 10 seconds
    Given the auth service cannot be reached
    And the backend has no cached keys
    And the learner has a valid token
    When the learner calls GET /me 5 times within 5 seconds
    Then every response status is 503
    And the backend tried to fetch the keys once

  Scenario: Without a token, bad input still gets 401 and not 422
    Given the learner has no token
    When the learner calls POST /conversations with an unsupported language
    Then the response status is 401
```

### Edge cases

```gherkin
  Scenario: A token within the allowed clock skew is accepted
    Given the learner has a valid token that expired 20 seconds ago
    When the learner calls GET /me
    Then the response status is 200

  Scenario: A token just past the allowed clock skew is refused
    Given the learner has a valid token that expired 31 seconds ago
    When the learner calls GET /me
    Then the response status is 401

  Scenario: A token that is not valid yet is refused
    Given the learner has a valid token that becomes valid in 5 minutes
    When the learner calls GET /me
    Then the response status is 401

  Scenario: The Bearer scheme is read regardless of case
    Given the learner sends a valid token with the scheme "bearer"
    When the learner calls GET /me
    Then the response status is 200

  Scenario: Unknown key ids do not make the backend fetch keys on every call
    Given the backend has cached its keys
    When the learner calls GET /me 5 times with tokens signed by unknown keys within a minute
    Then every response status is 401
    And the backend fetched the keys again at most once

  Scenario: Cached keys keep working when the auth service goes down
    Given the backend has cached its keys
    And the auth service cannot be reached
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 200

  Scenario: An unknown key is refused when the key refetch fails
    Given the backend has cached its keys
    And the auth service cannot be reached
    And the learner has a token signed with a key the backend has not cached
    When the learner calls GET /me
    Then the response status is 401

  Scenario: Keys older than an hour are refreshed
    Given the backend cached its keys more than an hour ago
    And the auth service no longer publishes the key "key-1"
    And the learner has a valid token
    When the learner calls GET /me
    Then the response status is 401

  Scenario: While the auth service is down, old keys are retried at most once a minute
    Given the backend cached its keys more than an hour ago
    And the auth service cannot be reached
    And the learner has a valid token
    When the learner calls GET /me 5 times within a minute
    Then every response status is 200
    And the backend fetched the keys again at most once

  Scenario: A new route is protected unless it is on the public list
    Given the app has a route that is not on the public list
    When the learner calls it without a token
    Then the response status is 401
```

The last scenario replaces the ADR 0005 guard test: a unit test walks every route in the OpenAPI
schema and fails if one that is not on the public list answers anything but 401 without a token.

Unit tests (pytest) cover what would make the feature file noisy: settings refuse to start without
`TUTOR_NEON_AUTH_URL` outside `test`, or with a URL that is not `https://` with a host (`http://`
only for `localhost` and `127.0.0.1`); issuer and audience are the URL's origin; a token with
algorithm `none` or `HS256` is refused before any key is fetched; `/docs`, `/redoc` and
`/openapi.json` answer 404 in `prod` and 200 in `local`; and the 401 answer never contains the
token or the failed check.

Times in the scenarios ("within 5 seconds", "more than an hour ago") are on a fake clock that the
test moves forward, never the real one.

## Non-behavioural criteria

- [ ] Lint, format, types, build and tests pass in CI.
- [ ] At least 80% of changed lines covered.
- [ ] No test touches the network or the real clock.
- [ ] Tokens never appear in logs or error answers.
- [ ] The JWT library is a new dependency: one-line reason in the PR.
- [ ] `public_stubs.py` and its guard test are removed; ADR 0005 is marked done.
- [ ] OpenAPI declares the Bearer scheme on protected routes only (not on `/health` or
  `/languages`), so generated frontend types and the local API docs show it.

## Decisions

- ADR 0003 (Neon Auth, same origin). This spec adds what the ADR did not say: the backend gets a
  Bearer JWT, because the session cookie is opaque (Neon docs above).
- ADR 0005 is marked done by the code PR: no stubs stay public.
- **401 tests now, 403 tests later** (owner, 2026-11-29). An exception to `security.md`'s "every
  protected endpoint has 401 and 403 tests", because no endpoint owns data yet. The first spec
  whose endpoint returns a user's own data adds its 403 tests. This matches ADR 0005: its 401 and
  403 tests apply when a stub gets real logic. These routes leave the allowlist still answering
  501, so they get 401 tests now, and the spec that gives each one logic adds its 403 tests.
- **Backend code is hand-written by Ravi; Claude writes the tests** (owner, 2026-11-29).
- **JWT library: PyJWT with the `crypto` extra** (owner, 2026-11-30), for its simple API. We only
  verify signed tokens (JWS); Neon Auth does not encrypt them, so PyJWT's lack of JWE does not
  matter. Checked on 2026-11-30 with PyJWT 2.15.1: it reads an Ed25519 JWK, verifies an EdDSA token,
  and rejects a token when `HS256` is not in the allowed algorithms.
- **`GET /languages` stays public** (owner, 2026-11-30).
- **Sign-out is not seen by the backend.** The backend is stateless: it checks the token, not a
  session. After sign-out the frontend drops its token (spec 012), but a token copied before sign-out
  keeps working until it expires, at most 15 minutes. **Accepted risk for now, to be revisited**
  (owner, 2026-11-30). Checking revocation means state checked on every request. Options, cheapest
  first: a per-user "signed out at" time that rejects tokens issued before it (signs out every
  device); a denylist of token ids (needs a `jti` or `sid` claim, not verified for Neon tokens);
  asking Neon Auth on every call. Revisit once the database exists, as its own spec.

## Notes

Sign-out, session timeout and wrong-password scenarios are in spec 012 (frontend). Neon Auth checks
passwords; the backend never sees them. On the backend, an expired
token is the timeout case, covered under Negative and Edge cases.
