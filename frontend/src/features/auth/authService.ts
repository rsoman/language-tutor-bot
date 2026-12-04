// The one interface the app uses for sign-in (architecture.md: one auth module).
// neonAuthService.ts talks to Neon Auth (ADR 0003); fakeAuthService.ts talks to the test fake.

export type AuthUser = {
  email: string
}

/**
 * Why a sign-in service call failed, in the app's own terms (spec 012):
 * - invalid-credentials: wrong email or password. One message, so nobody learns which.
 * - invalid-token: a reset link that has expired or was used.
 * - rejected: the service refused for another reason; its message is shown as it is.
 * - unavailable: the service could not be reached.
 */
export type AuthFailureKind = 'invalid-credentials' | 'invalid-token' | 'rejected' | 'unavailable'

export class AuthFailure extends Error {
  readonly kind: AuthFailureKind

  constructor(kind: AuthFailureKind, message: string) {
    super(message)
    this.kind = kind
  }
}

export type AuthService = {
  /** The signed-in learner, or null. Reads the session the service keeps in its cookies. */
  currentUser(): Promise<AuthUser | null>
  /** A fresh JWT for API calls (spec 011), or null when there is no session. Never stored. */
  getToken(): Promise<string | null>
  signIn(email: string, password: string): Promise<AuthUser>
  signUp(email: string, password: string): Promise<AuthUser>
  /** Leaves the page for Google; comes back to `returnTo` signed in. */
  signInWithGoogle(returnTo: string): Promise<void>
  signOut(): Promise<void>
  /** Emails a reset link that opens `resetPageUrl` with a token. */
  requestPasswordReset(email: string, resetPageUrl: string): Promise<void>
  resetPassword(token: string, newPassword: string): Promise<void>
}
