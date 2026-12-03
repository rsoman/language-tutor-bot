// The sign-in service used by tests (VITE_AUTH_MODE=fake). It speaks a small JSON protocol at
// /__fake-auth/*, answered by MSW in Vitest (src/test/server.ts) and by page.route() in
// Playwright (e2e/steps/fakeAuth.ts), so tests never reach Neon (testing.md).
import { AuthFailure, type AuthService, type AuthUser } from './authService'

type FakeReply = { status: number; body: Record<string, unknown> }

async function call(path: string, method: 'GET' | 'POST', body?: unknown): Promise<FakeReply> {
  let response: Response
  try {
    response = await fetch(new URL(`/__fake-auth${path}`, window.location.origin), {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new AuthFailure('unavailable', 'Network error')
  }
  const json: unknown = await response.json().catch(() => ({}))
  const replyBody =
    typeof json === 'object' && json !== null ? (json as Record<string, unknown>) : {}
  return { status: response.status, body: replyBody }
}

function failureFrom(reply: FakeReply): AuthFailure {
  const message = typeof reply.body.message === 'string' ? reply.body.message : 'Failed'
  if (reply.status >= 500) return new AuthFailure('unavailable', message)
  if (reply.body.code === 'INVALID_EMAIL_OR_PASSWORD') {
    return new AuthFailure('invalid-credentials', message)
  }
  if (reply.body.code === 'INVALID_TOKEN') return new AuthFailure('invalid-token', message)
  return new AuthFailure('rejected', message)
}

function userFrom(reply: FakeReply): AuthUser {
  const user = reply.body.user as { email?: unknown } | null | undefined
  if (!user || typeof user.email !== 'string') throw new AuthFailure('rejected', 'No user')
  return { email: user.email }
}

async function postExpectingOk(path: string, body: unknown): Promise<FakeReply> {
  const reply = await call(path, 'POST', body)
  if (reply.status !== 200) throw failureFrom(reply)
  return reply
}

export const fakeAuthService: AuthService = {
  async currentUser() {
    const reply = await call('/session', 'GET')
    if (reply.status !== 200) throw failureFrom(reply)
    return reply.body.user ? userFrom(reply) : null
  },
  async getToken() {
    const reply = await call('/token', 'GET')
    if (reply.status !== 200) return null
    return typeof reply.body.token === 'string' ? reply.body.token : null
  },
  async signIn(email, password) {
    return userFrom(await postExpectingOk('/sign-in/email', { email, password }))
  },
  async signUp(email, password) {
    return userFrom(await postExpectingOk('/sign-up/email', { email, password }))
  },
  async signInWithGoogle(returnTo) {
    const reply = await postExpectingOk('/sign-in/social', {
      provider: 'google',
      callbackURL: returnTo,
    })
    if (typeof reply.body.url === 'string') window.location.assign(reply.body.url)
  },
  async signOut() {
    await postExpectingOk('/sign-out', {})
  },
  async requestPasswordReset(email, resetPageUrl) {
    await postExpectingOk('/request-password-reset', { email, redirectTo: resetPageUrl })
  },
  async resetPassword(token, newPassword) {
    await postExpectingOk('/reset-password', { token, newPassword })
  },
}
