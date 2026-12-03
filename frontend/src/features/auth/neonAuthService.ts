// The real sign-in service: Neon Auth (ADR 0003) through its SDK, @neon/auth.
// The SDK keeps the session in Neon's cookies; the session it returns carries a short-lived JWT
// (15 minutes), which the API client sends as a Bearer token (spec 011). Nothing here writes to browser storage.
import { createAuthClient } from '@neon/auth'

import { AuthFailure, type AuthService, type AuthUser } from './authService'

/** The shape of a Better Auth error, which the SDK returns instead of throwing. */
type SdkError = { status?: number; code?: string; message?: string } | null | undefined

type SdkResult = { data?: unknown; error?: SdkError }

function failureFrom(error: NonNullable<SdkError>): AuthFailure {
  const message = error.message ?? 'Failed'
  if (error.status === undefined || error.status >= 500)
    return new AuthFailure('unavailable', message)
  if (error.code === 'INVALID_EMAIL_OR_PASSWORD')
    return new AuthFailure('invalid-credentials', message)
  if (error.code === 'INVALID_TOKEN') return new AuthFailure('invalid-token', message)
  return new AuthFailure('rejected', message)
}

/** Runs one SDK call: a network error or an error result becomes an AuthFailure. */
async function run(call: () => Promise<SdkResult>): Promise<unknown> {
  let result: SdkResult
  try {
    result = await call()
  } catch {
    throw new AuthFailure('unavailable', 'Network error')
  }
  if (result.error) throw failureFrom(result.error)
  return result.data
}

function userFrom(data: unknown): AuthUser | null {
  const user = (data as { user?: { email?: unknown } } | null | undefined)?.user
  return user && typeof user.email === 'string' ? { email: user.email } : null
}

function requireUser(data: unknown): AuthUser {
  const user = userFrom(data)
  if (!user) throw new AuthFailure('rejected', 'No user in the answer')
  return user
}

/** The part before @, as the display name Neon Auth requires. We keep no other PII (security.md). */
function nameFromEmail(email: string): string {
  return email.split('@')[0] ?? email
}

/** The JWT, which Neon's SDK puts in the session it returns (as its own getJWTToken does). */
function tokenFrom(data: unknown): string | null {
  const token = (data as { session?: { token?: unknown } } | null | undefined)?.session?.token
  return typeof token === 'string' ? token : null
}

export function createNeonAuthService(authUrl: string): AuthService {
  // The Better Auth client, Neon Auth's default (vanilla) adapter.
  const auth = createAuthClient(authUrl)

  return {
    async currentUser() {
      return userFrom(await run(() => auth.getSession()))
    },
    async getToken() {
      try {
        return tokenFrom(await run(() => auth.getSession()))
      } catch {
        return null
      }
    },
    async signIn(email, password) {
      return requireUser(await run(() => auth.signIn.email({ email, password })))
    },
    async signUp(email, password) {
      return requireUser(
        await run(() => auth.signUp.email({ email, password, name: nameFromEmail(email) })),
      )
    },
    async signInWithGoogle(returnTo) {
      // The SDK sends the browser to Google; it comes back to returnTo signed in.
      await run(() => auth.signIn.social({ provider: 'google', callbackURL: returnTo }))
    },
    async signOut() {
      await run(() => auth.signOut())
    },
    async requestPasswordReset(email, resetPageUrl) {
      await run(() => auth.requestPasswordReset({ email, redirectTo: resetPageUrl }))
    },
    async resetPassword(token, newPassword) {
      await run(() => auth.resetPassword({ token, newPassword }))
    },
  }
}
