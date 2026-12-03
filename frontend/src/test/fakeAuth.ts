// The fake sign-in service for Vitest (spec 012), answered by MSW. Every test starts signed in
// as learner@example.com, so tests written before sign-in existed run unchanged.
// fakeAuthService.ts calls these paths; e2e/steps/fakeAuth.ts answers the same ones in Playwright.
import { http, HttpResponse } from 'msw'

type Credentials = { email?: string; password?: string; token?: string; newPassword?: string }

export const VALID_RESET_TOKEN = 'valid-reset-token'

export const fakeAuth = {
  signedInEmail: null as string | null,
  accounts: {} as Record<string, string>,
  token: 'fake-token-1',
  signUpRequests: 0,
}

export function resetFakeAuth() {
  fakeAuth.signedInEmail = 'learner@example.com'
  fakeAuth.accounts = { 'learner@example.com': 'correct-horse-1' }
  fakeAuth.token = 'fake-token-1'
  fakeAuth.signUpRequests = 0
}

export const fakeAuthHandlers = [
  http.get('*/__fake-auth/session', () => {
    const user = fakeAuth.signedInEmail ? { email: fakeAuth.signedInEmail } : null
    return HttpResponse.json({ user })
  }),
  http.get('*/__fake-auth/token', () => {
    if (!fakeAuth.signedInEmail)
      return HttpResponse.json({ message: 'No session' }, { status: 401 })
    return HttpResponse.json({ token: fakeAuth.token })
  }),
  http.post('*/__fake-auth/sign-in/email', async ({ request }) => {
    const { email = '', password } = (await request.json()) as Credentials
    if (fakeAuth.accounts[email] === undefined || fakeAuth.accounts[email] !== password) {
      return HttpResponse.json({ code: 'INVALID_EMAIL_OR_PASSWORD' }, { status: 401 })
    }
    fakeAuth.signedInEmail = email
    return HttpResponse.json({ user: { email } })
  }),
  http.post('*/__fake-auth/sign-up/email', async ({ request }) => {
    const { email = '', password = '' } = (await request.json()) as Credentials
    fakeAuth.signUpRequests += 1
    if (fakeAuth.accounts[email] !== undefined) {
      return HttpResponse.json(
        { code: 'USER_ALREADY_EXISTS', message: 'User already exists.' },
        { status: 422 },
      )
    }
    fakeAuth.accounts[email] = password
    fakeAuth.signedInEmail = email
    return HttpResponse.json({ user: { email } })
  }),
  http.post('*/__fake-auth/request-password-reset', () => HttpResponse.json({})),
  http.post('*/__fake-auth/reset-password', async ({ request }) => {
    const { token, newPassword = '' } = (await request.json()) as Credentials
    if (token !== VALID_RESET_TOKEN) {
      return HttpResponse.json({ code: 'INVALID_TOKEN', message: 'Invalid token' }, { status: 400 })
    }
    fakeAuth.accounts['learner@example.com'] = newPassword
    return HttpResponse.json({})
  }),
  // Google is down in Vitest: jsdom cannot leave the page, so only the failure is testable here.
  http.post('*/__fake-auth/sign-in/social', () =>
    HttpResponse.json({ message: 'Down' }, { status: 503 }),
  ),
  http.post('*/__fake-auth/sign-out', () => {
    fakeAuth.signedInEmail = null
    return HttpResponse.json({})
  }),
]
