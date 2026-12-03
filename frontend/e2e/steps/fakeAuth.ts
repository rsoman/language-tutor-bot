/**
 * A fake sign-in service for the BDD steps (spec 012).
 *
 * In tests the app talks to /__fake-auth/* instead of Neon Auth (src/features/auth/fakeAuthService.ts),
 * and page.route() answers here. It also guards every /api/* call the way the real backend does
 * (spec 011): without the current token, the answer is 401.
 */
import type { Page, Route } from '@playwright/test'

export const VALID_RESET_TOKEN = 'valid-reset-token'

export type FakeAuth = {
  /** Accounts by email: their password. */
  accounts: Record<string, string>
  /** Who is signed in, or null. Every existing scenario starts signed in. */
  signedInEmail: string | null
  /** Bumped when the session ends, so earlier tokens stop working. */
  tokenGeneration: number
  /** When true, every sign-in service call fails with a 503. */
  down: boolean
  /** When true, sign-in requests are held until the scenario ends. */
  slow: boolean
  /** Who Google signs in as when the learner continues with Google. */
  googleEmail: string | null
  signInRequests: number
  signUpRequests: number
}

type Credentials = {
  email?: string
  password?: string
  newPassword?: string
  token?: string
  callbackURL?: string
}

/** The default: signed in as learner@example.com, so screens open as they did before sign-in. */
export function signedInFakeAuth(): FakeAuth {
  return {
    accounts: { 'learner@example.com': 'correct-horse-1' },
    signedInEmail: 'learner@example.com',
    tokenGeneration: 1,
    down: false,
    slow: false,
    googleEmail: null,
    signInRequests: 0,
    signUpRequests: 0,
  }
}

/**
 * For specs outside the BDD fixtures (axe, layout, screenshots): the fake sign-in service, with
 * the learner signed in unless `signedIn` is false.
 */
export async function installLearner(page: Page, signedIn = true) {
  const auth = signedInFakeAuth()
  if (!signedIn) auth.signedInEmail = null
  // Never settles: these specs never make the fake service slow.
  await installFakeAuth(page, auth, new Promise(() => {}))
}

// Public on the backend too (spec 011), so they never answer 401.
const PUBLIC_API_PATHS = ['/api/languages', '/api/health']

function currentToken(auth: FakeAuth): string {
  return `fake-token-${auth.tokenGeneration}`
}

function signIn(auth: FakeAuth, email: string) {
  auth.signedInEmail = email
  auth.tokenGeneration += 1
}

export async function installFakeAuth(page: Page, auth: FakeAuth, scenarioEnded: Promise<void>) {
  const answer = (route: Route, status: number, json: unknown) => route.fulfill({ status, json })

  await page.route('**/__fake-auth/**', async (route) => {
    const path = new URL(route.request().url()).pathname.replace(/^\/__fake-auth/, '')
    const body = (route.request().postDataJSON() ?? {}) as Credentials
    if (path === '/sign-in/email') auth.signInRequests += 1
    if (path === '/sign-up/email') auth.signUpRequests += 1
    if (auth.down) {
      await answer(route, 503, { message: 'Service unavailable' })
      return
    }
    if (auth.slow && path === '/sign-in/email') {
      await scenarioEnded
      await route.abort().catch(() => {})
      return
    }
    switch (path) {
      case '/session': {
        const user = auth.signedInEmail ? { email: auth.signedInEmail } : null
        await answer(route, 200, { user })
        return
      }
      case '/token': {
        if (!auth.signedInEmail) {
          await answer(route, 401, { message: 'No session' })
          return
        }
        await answer(route, 200, { token: currentToken(auth) })
        return
      }
      case '/sign-in/email': {
        const email = body.email ?? ''
        if (auth.accounts[email] === undefined || auth.accounts[email] !== body.password) {
          await answer(route, 401, { code: 'INVALID_EMAIL_OR_PASSWORD', message: 'Invalid' })
          return
        }
        signIn(auth, email)
        await answer(route, 200, { user: { email } })
        return
      }
      case '/sign-up/email': {
        const email = body.email ?? ''
        if (auth.accounts[email] !== undefined) {
          await answer(route, 422, { code: 'USER_ALREADY_EXISTS', message: 'User already exists.' })
          return
        }
        auth.accounts[email] = body.password ?? ''
        signIn(auth, email)
        await answer(route, 200, { user: { email } })
        return
      }
      case '/sign-in/social': {
        // Google's own screens are skipped: the learner comes straight back signed in.
        if (auth.googleEmail) signIn(auth, auth.googleEmail)
        await answer(route, 200, { url: body.callbackURL ?? '/' })
        return
      }
      case '/sign-out': {
        auth.signedInEmail = null
        auth.tokenGeneration += 1
        await answer(route, 200, {})
        return
      }
      case '/request-password-reset':
        await answer(route, 200, {})
        return
      case '/reset-password': {
        if (body.token !== VALID_RESET_TOKEN) {
          await answer(route, 400, { code: 'INVALID_TOKEN', message: 'Invalid token' })
          return
        }
        // The fake has one account to reset: the first one.
        const [email] = Object.keys(auth.accounts)
        if (email) auth.accounts[email] = body.newPassword ?? ''
        await answer(route, 200, {})
        return
      }
      default:
        await answer(route, 404, { message: `Unknown fake auth path ${path}` })
    }
  })

  // Registered after the fake API routes, so it runs first and falls back to them.
  // A predicate, not the glob '**/api/**', which would also catch Vite's /src/api/*.ts modules.
  const isApiCall = (url: URL) => url.pathname.startsWith('/api/')
  await page.route(isApiCall, async (route) => {
    if (PUBLIC_API_PATHS.includes(new URL(route.request().url()).pathname)) {
      await route.fallback()
      return
    }
    const header = route.request().headers()['authorization']
    if (header !== `Bearer ${currentToken(auth)}` || !auth.signedInEmail) {
      await answer(route, 401, { detail: 'Not signed in' })
      return
    }
    await route.fallback()
  })
}

/** The session ends: the current token stops working and no new one is issued. */
export function endSession(auth: FakeAuth) {
  auth.signedInEmail = null
  auth.tokenGeneration += 1
}
