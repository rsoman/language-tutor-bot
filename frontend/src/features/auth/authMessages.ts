// What the sign-in screens say, in one place (spec 012).
import { AuthFailure } from './authService'

export const MIN_PASSWORD_LENGTH = 8

const UNAVAILABLE = "Couldn't reach the sign-in service. Try again."

/** The message for a failed sign-in service call. */
export function messageFor(error: unknown): string {
  if (!(error instanceof AuthFailure)) return UNAVAILABLE
  switch (error.kind) {
    case 'invalid-credentials':
      // One message whether or not the email has an account, so nobody learns which.
      return 'Email or password is incorrect.'
    case 'invalid-token':
      return 'This reset link has expired or was already used.'
    case 'unavailable':
      return UNAVAILABLE
    case 'rejected':
      return error.message
  }
}

/** "learner@example.com" becomes "l•••@example.com", for the "check your email" page. */
export function maskEmail(email: string): string {
  const at = email.indexOf('@')
  if (at < 1) return '•••'
  return `${email.slice(0, 1)}•••${email.slice(at)}`
}

/** Checks the login form before anything is sent. Returns a message, or null when it is fine. */
export function checkLogin(email: string, password: string): string | null {
  if (email === '' || password === '') return 'Enter your email and password.'
  return null
}

/** Checks a new password and its second copy before anything is sent. */
export function checkNewPassword(password: string, again: string): string | null {
  if (password.length < MIN_PASSWORD_LENGTH) return 'Use at least 8 characters.'
  if (password !== again) return "Passwords don't match."
  return null
}
