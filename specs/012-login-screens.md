# 012: Login screens (sign-in, sign-up, password reset, sign-out)

- **Status:** draft
- **Owner:** Claude-generated (frontend and all tests). The backend side is spec 011 (Ravi).
- **Phase:** 1
- **Builds on:** spec 011 (backend auth, spec-only PR #46, merges first), ADR 0003 (Neon Auth),
  spec 002 (main screen shell).

## Goal

A learner can create an account, sign in with email and password or with Google, reset a forgotten
password, and sign out. Every screen of the app needs a signed-in learner. When the session ends
while the learner is working, a sign-in popup appears over the current screen, and after signing in
the learner carries on where they were.

## Out of scope

- One-time code sign-in, phone or SMS sign-in (Neon Auth has none), magic links (owner,
  2026-12-01). The design boards still show them; the boards get updated.
- MFA and passkeys (ADR 0003).
- Email verification before first use (pre-launch list, issue "production email sender").
- Account settings: changing email or password while signed in, deleting the account.
- Moving the language choice to the profile (separate issue). It stays in `localStorage`.
- Any backend code (spec 011).

## How sign-in works

Verified in Neon's docs on 2026-11-30 ([JS SDK](https://neon.com/docs/reference/javascript-sdk),
[password reset](https://neon.com/docs/auth/guides/password-reset)):

- The frontend uses the Neon Auth SDK, `@neon/auth` (0.8.2), with its default vanilla Better Auth
  client (no React adapter: our own `AuthProvider` holds the state). New dependency: one-line
  reason in the code PR.
- Calls: `signUp.email`, `signIn.email`, Google through the SDK's social sign-in
  (`signIn.social`), `signOut`, `getSession`, `requestPasswordReset` and `resetPassword`. The reset
  guide says its SDK method is "not fully supported yet" while the SDK reference lists it; it is
  used as listed and has to be checked against the real Neon Auth before release.
- Neon Auth needs a display name at sign-up. We send the part of the email before `@`, and keep no
  other personal data (`security.md`: email only).
- Reset is by emailed link, valid for 1 hour (Neon's default). There is no reset code.
- The SDK keeps the session in Neon's cookies. API calls send the JWT from `getSession()`
  (`session.token`, which is what the SDK's own `getJWTToken` reads) as `Authorization: Bearer`
  (spec 011). The token lives in memory only, never in `localStorage`
  (`security.md`).
- All sign-in code sits in one auth module (`architecture.md`), so the rest of the app sees only
  "signed in as <email>" or "signed out".

## Screens

Design source: canvas boards Login and ForgotPassword, with these changes (owner, 2026-12-01):

- Email only. The field is "Email", type `email`, `autocomplete="username"`. No mobile number, no
  one-time code tab.
- The left panel names no language or level (rule 7). Its tagline stays; the "German · A1 to start"
  line goes.
- Desktop: the left panel and the form, as on the board. Tablet and phone (D0004): a centred card
  with the logo above the form, no panel.

### Log in (`/login`)

Email, password (with Show or Hide), "Forgot password?" link, "Log in" button, "or", "Continue with
Google", and "New to Vaikhari? Create an account".

### Create an account (`/signup`)

New board needed (same layout as Log in). Email, password, re-enter password, the password rules
from the reset board (at least 8 characters, both match), "Create account", "Continue with
Google", "Already have an account? Log in". No name field: we store email only (`security.md`).

The board's "not a commonly used password" rule is left out: Neon Auth has no such check that we
could confirm.

### Reset password (`/forgot-password`, then `/reset-password` from the link)

1. `/forgot-password`, "Forgot password?": email field, "Send reset link", "Back to log in".
2. "Check your email": "If an account exists for <masked email>, we've sent a link to reset your
   password. It expires in 1 hour." with "Back to log in". The masked email keeps the first letter
   and the domain (`l•••@example.com`).
3. `/reset-password?token=...`, from the emailed link: "Set a new password", new password and
   re-enter, the password rules, "Save new password". Saving goes to the login screen with "Your
   new password is saved. Log in with it." An expired or used link (or Neon's `?error=...`) says
   "This reset link has expired or was already used." with a link "Ask for a new link".

Both reset pages work signed in or out, since the session popup links to them.

### Signed in: the account button

The header gets an account button (icon, `aria-label="Account"`) that opens a small menu with the
learner's email and "Log out". Log out ends the session and loads `/login` as a full page, so
nothing from the session stays in memory.

## Behaviour

- **Every app screen needs a signed-in learner.** Opening any screen signed out goes to `/login`.
  After signing in, the learner lands on the screen they first asked for (default: the first mode).
- **Signed-in learners skip the login screens.** Opening `/login` or `/signup` while signed in goes
  to the first mode.
- **Wrong email or password:** one message, "Email or password is incorrect.", whether the email
  has an account or not. Wait times or lockouts come from Neon Auth and are shown as it sends them;
  the app promises no number of tries.
- **Sign-up with an email that already has an account:** the message Neon Auth returns, shown in the
  form's error area. (Open question: Neon may reveal that the account exists; see Notes.)
- **Network or Neon Auth failure:** "Couldn't reach the sign-in service. Try again." Inputs keep
  their values.
- **While a request is running** the submit button is disabled and says "Logging in…" (or the
  matching verb), so a double click sends one request.

### Session ends while working: the sign-in popup

Owner's decision, 2026-12-01: instead of leaving the screen, the app shows a sign-in popup over it.

- Triggers: an API call answers 401, or the SDK cannot get a fresh token.
- The popup is a modal dialog: "Your session has ended" / "Log in again to carry on where you
  left off." It holds email (filled with the last signed-in email) and password, "Log in", and
  "Continue with Google". Focus moves into it and stays there until it closes (same focus trap as
  the language picker). It has no close button and Escape does not close it: the screen behind
  cannot work signed out.
- After signing in **as the same learner**, the popup closes, the request that failed is sent
  again, and everything on screen stays as it was (an unsent message stays in the message box).
- After signing in **as a different learner**, the app loads the first mode as a full page and
  drops what was on screen, so one learner never sees another's work.
- "Continue with Google" leaves the page for Google and comes back to the same address. Text typed
  but not sent is lost in that case (accepted; open question below).
- "Forgot password?" in the popup opens the reset flow as a full page load.
- While the popup is open, the screen behind is inert (no clicks, no focus, hidden from screen
  readers).
- Several calls failing at once open one popup, and each failed call is sent again after sign-in.

## Test scenarios

Approved by the owner in Q&A before the spec-only PR (`docs/conventions/testing.md`).

Scenarios go in `frontend/e2e/features/012-login-screens.feature`, word for word. The tests never
reach Neon. With `VITE_AUTH_MODE=fake` (set only by the Vitest and Playwright configs) the app uses
a fake sign-in service at `/__fake-auth/*`, which Playwright answers with `page.route`
(`e2e/steps/fakeAuth.ts`) and Vitest with MSW (`src/test/fakeAuth.ts`). The fake also answers
every `/api/*` call with 401 unless it carries the current token, as the backend will (spec 011).
The fake account is `learner@example.com` with password `correct-horse-1`. Every older scenario
starts signed in as that learner. Specs 002 to 006 keep their wording: the signed-in learner is set
up by the test fixtures, not by a new Given step.

Google is checked against the fake only (it answers the sign-in at once, with no trip to Google),
both on the login screen and in the session popup.

```gherkin
Feature: Login screens

  Background:
    Given an account "learner@example.com" with password "correct-horse-1" exists
    And the learner has chosen "Examplish" at level "L1"

  # Positive

  @smoke
  Scenario: Logging in with email and password opens the app
    Given the learner is signed out
    When the learner opens Conversation
    Then the login screen is shown
    When the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the "Conversation" mode tab is the current page

  Scenario: Logging in returns to the screen the learner first asked for
    Given the learner is signed out
    When the learner opens the app at "/grammar"
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the "Grammar" mode tab is the current page

  Scenario: Creating an account signs the learner in
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner signs up with "new@example.com" and password "a-new-pass-9"
    Then the "Conversation" mode tab is the current page

  Scenario: Continuing with Google signs the learner in
    Given the learner is signed out
    When the learner opens Conversation
    And the learner continues with Google as "learner@example.com"
    Then the "Conversation" mode tab is the current page

  Scenario: Asking for a reset link
    Given the learner is signed out
    When the learner asks for a password reset link for "learner@example.com"
    Then the page says "If an account exists for l•••@example.com, we've sent a link to reset your password. It expires in 1 hour."

  Scenario: Setting a new password from the reset link logs the learner in
    Given the learner is signed out
    When the learner opens a valid password reset link
    And the learner sets the new password "brand-new-pass-7"
    And the learner logs in as "learner@example.com" with password "brand-new-pass-7"
    Then the "Conversation" mode tab is the current page

  Scenario: The account menu shows who is signed in and logs out
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the learner opens the account menu
    Then the account menu shows "learner@example.com"
    When the learner logs out
    Then the login screen is shown

  @smoke
  Scenario: After the session ends, logging in again keeps the learner where they were
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the learner types "Unsent words"
    And the session ends
    And the learner opens word help
    And the learner looks up "coffee"
    Then the session popup is shown
    When the learner logs in again in the popup with password "correct-horse-1"
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page
    And the message box contains "Unsent words"

  Scenario: A message sent after the session ended is delivered after logging in again
    Given the learner is signed in as "learner@example.com"
    And the tutor will reply "Reply after login"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Sent while signed out"
    And the learner logs in again in the popup with password "correct-horse-1"
    Then the tutor says "Reply after login"
    And the tutor received "Sent while signed out" once

  # Negative

  Scenario: A wrong password gets one general message
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "wrong-password"
    Then the page says "Email or password is incorrect."
    And the login screen is shown

  Scenario: An unknown email gets the same message
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "nobody@example.com" with password "correct-horse-1"
    Then the page says "Email or password is incorrect."

  Scenario: The sign-in service cannot be reached
    Given the learner is signed out
    And the sign-in service is down
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then the page says "Couldn't reach the sign-in service. Try again."
    And the email field still holds "learner@example.com"

  Scenario: Signing up with an email that has an account shows the service's message
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner signs up with "learner@example.com" and password "a-new-pass-9"
    Then the page says "User already exists."

  Scenario: Sign-up passwords that do not match are not sent
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner fills the sign-up form with "new@example.com", password "a-new-pass-9" and "a-new-pass-8"
    And the learner presses "Create account"
    Then the page says "Passwords don't match."
    And no sign-up request was sent

  Scenario: A sign-up password shorter than 8 characters is not sent
    Given the learner is signed out
    When the learner opens the sign-up screen
    And the learner fills the sign-up form with "new@example.com", password "short1" and "short1"
    And the learner presses "Create account"
    Then the page says "Use at least 8 characters."
    And no sign-up request was sent

  Scenario: An expired reset link asks for a new one
    Given the learner is signed out
    When the learner opens an expired password reset link
    And the learner sets the new password "brand-new-pass-7"
    Then the page says "This reset link has expired or was already used."
    And a link "Ask for a new link" is shown

  Scenario: Logging in as someone else in the popup starts fresh
    Given the learner is signed in as "learner@example.com"
    And an account "other@example.com" with password "other-pass-123" exists
    When the learner opens Conversation
    And the learner types "Not for the other learner"
    And the session ends
    And the learner opens word help
    And the learner looks up "coffee"
    And the learner logs in in the popup as "other@example.com" with password "other-pass-123"
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page
    And the message box is empty

  Scenario: The session popup cannot be closed with Escape
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Hello"
    And the learner presses Escape
    Then the session popup is shown

  Scenario Outline: A signed-in learner skips the login screens
    Given the learner is signed in as "learner@example.com"
    When the learner opens the <screen> screen
    Then the "Conversation" mode tab is the current page

    Examples:
      | screen  |
      | login   |
      | sign-up |

  Scenario: A signed-in learner can still ask for a reset link
    Given the learner is signed in as "learner@example.com"
    When the learner opens the forgot-password screen
    And the learner sends a reset link to "learner@example.com"
    Then the page says "If an account exists for l•••@example.com, we've sent a link to reset your password. It expires in 1 hour."

  Scenario: Continuing with Google in the session popup keeps the learner where they were
    Given the learner is signed in as "learner@example.com"
    When the learner opens Conversation
    And the session ends
    And the learner sends "Hello"
    And the learner continues with Google as "learner@example.com" in the popup
    Then the session popup is not shown
    And the "Conversation" mode tab is the current page

  # Edge cases

  Scenario: Pressing Log in twice sends one request
    Given the learner is signed out
    And the sign-in service is slow
    When the learner opens the login screen
    And the learner fills in "learner@example.com" and "correct-horse-1"
    And the learner presses "Log in" twice
    Then one sign-in request was sent
    And the button "Logging in…" is shown

  Scenario: An empty login form sends nothing
    Given the learner is signed out
    When the learner opens the login screen
    And the learner presses "Log in"
    Then the page says "Enter your email and password."
    And no sign-in request was sent

  Scenario: Spaces around the email are ignored
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "  learner@example.com  " with password "correct-horse-1"
    Then the "Conversation" mode tab is the current page

  Scenario: Two calls failing at once open one popup and both run again
    Given the learner is signed in as "learner@example.com"
    And the tutor will reply "Reply after login"
    When the learner opens Conversation
    And the learner opens word help
    And the session ends
    And the learner looks up "coffee" and sends "First" at the same time
    Then exactly one session popup is shown
    When the learner logs in again in the popup with password "correct-horse-1"
    Then the tutor says "Reply after login"
    And the tutor received "First" once
    And the dictionary received "coffee" once

  Scenario: On a phone the login screen is a centred card
    Given the learner is signed out
    And the learner uses a phone-sized screen
    When the learner opens the login screen
    Then the side panel is not shown
    And the login form is centred

  Scenario: No sign-in token is kept in browser storage
    Given the learner is signed out
    When the learner opens the login screen
    And the learner logs in as "learner@example.com" with password "correct-horse-1"
    Then no sign-in token is in localStorage or sessionStorage
```

## Non-behavioural criteria

- [ ] Lint, format, types, build and tests pass in CI.
- [ ] At least 80% of changed lines covered.
- [ ] axe passes on every new screen and on the popup.
- [ ] Screenshots of the new screens at the three D0004 breakpoints (CI artifact).
- [ ] No token in `localStorage` or `sessionStorage`.
- [ ] No target language or level named on these screens.
- [ ] `@neon/auth` added with a one-line reason.

## Decisions

- Email and password with reset, plus Google; no codes, no phone (owner, 2026-11-29 and 2026-12-01).
- Sign-up is part of this spec (owner, 2026-12-01).
- Reset by emailed link, Neon's default (owner, 2026-12-01).
- One generic wrong-credentials message (owner, 2026-12-01).
- Sign-out from an account button in the header (owner, 2026-12-01).
- Session end shows a sign-in popup over the current screen (owner, 2026-12-01).
- Tablet and phone use a centred card (owner, 2026-12-01; D0004).
- Sign-up with an existing email shows Neon Auth's message, which reveals that the account exists.
  Accepted until email verification (pre-launch list) (owner, 2026-12-03).
- Google from the popup loses text typed but not sent. Accepted (owner, 2026-12-03).

## Notes

- Before release, check against the real Neon Auth: the reset method (see "How sign-in works"),
  the exact error codes (`INVALID_EMAIL_OR_PASSWORD`, `INVALID_TOKEN`), and that the session from
  `getSession()` carries the JWT.
