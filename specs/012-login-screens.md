# 012: Login screens (sign-in, sign-up, password reset, sign-out)

- **Status:** draft
- **Owner:** Claude-generated (frontend and all tests). The backend side is spec 011 (Ravi).
- **Phase:** 1
- **Builds on:** spec 011 (backend auth, spec-only PR pending), ADR 0003 (Neon Auth), spec 002
  (main screen shell).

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

- The frontend uses the Neon Auth SDK, `@neon/neon-js`, with its React adapter. New dependency:
  one-line reason in the code PR.
- Calls: `signUp.email`, `signIn.email`, Google through the SDK's social sign-in, `signOut`,
  `getSession`, and `requestPasswordReset` for reset. The reset guide says its SDK method is "not
  fully supported yet" while the SDK reference lists it; the code PR tries it first and reports.
- Reset is by emailed link, valid for 1 hour (Neon's default). There is no reset code.
- The SDK keeps the session in Neon's cookies. API calls send the JWT from `getSession()` as
  `Authorization: Bearer` (spec 011). The token lives in memory only, never in `localStorage`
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

New board needed (same layout as Log in). Name, email, password, re-enter password, the three
password rules from the reset board (at least 8 characters, not a commonly used password, both
match), "Create account", "Continue with Google", "Already have an account? Log in".

The "not a commonly used password" rule is checked by Neon Auth if it supports it; otherwise the
rule is dropped from the list (the code PR checks and says which).

### Reset password (`/reset-password` and the link target)

1. "Forgot password?": email field, "Send reset link", "Back to log in".
2. "Check your email": "If an account exists for <masked email>, we've sent a link to reset your
   password. It expires in 1 hour." with "Back to log in".
3. From the emailed link: "Set a new password", new password and re-enter, the password rules,
   "Save and log in".

### Signed in: the account button

The header gets an account button (icon, `aria-label="Account"`) that opens a small menu with the
learner's email and "Log out". Log out ends the session and goes to `/login`.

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
- After signing in **as a different learner**, the app goes to the first mode and drops what was on
  screen, so one learner never sees another's work.
- "Continue with Google" leaves the page for Google and comes back to the same address. Text typed
  but not sent is lost in that case (accepted; open question below).
- "Forgot password?" in the popup opens the reset flow as a full page.
- Several calls failing at once open one popup, and each failed call is sent again after sign-in.

## Test scenarios

Approved by the owner in Q&A before the spec-only PR (`docs/conventions/testing.md`).

Scenarios go in `frontend/e2e/features/012-login-screens.feature`, word for word. The tests never
reach Neon: Playwright answers Neon Auth's endpoints with `page.route` (fake accounts below), and
Vitest uses MSW. The fake account is `learner@example.com` with password `correct-horse-1`.

To be filled after the Q&A (positive, negative, edge).

## Non-behavioural criteria

- [ ] Lint, format, types, build and tests pass in CI.
- [ ] At least 80% of changed lines covered.
- [ ] axe passes on every new screen and on the popup.
- [ ] Screenshots of the new screens at the three D0004 breakpoints (CI artifact).
- [ ] No token in `localStorage` or `sessionStorage`.
- [ ] No target language or level named on these screens.
- [ ] `@neon/neon-js` added with a one-line reason.

## Decisions

- Email and password with reset, plus Google; no codes, no phone (owner, 2026-11-29 and 2026-12-01).
- Sign-up is part of this spec (owner, 2026-12-01).
- Reset by emailed link, Neon's default (owner, 2026-12-01).
- One generic wrong-credentials message (owner, 2026-12-01).
- Sign-out from an account button in the header (owner, 2026-12-01).
- Session end shows a sign-in popup over the current screen (owner, 2026-12-01).
- Tablet and phone use a centred card (owner, 2026-12-01; D0004).

## Notes

Open questions for the Q&A:

- Sign-up with an existing email: Neon Auth may answer "user already exists", which tells a
  stranger that the email has an account. Hiding it needs email verification (pre-launch). Accept
  for now?
- Google from the popup loses unsent text. Keep the unsent message in `sessionStorage` across the
  redirect, or accept the loss?
