// Picks the sign-in service at build time. VITE_AUTH_MODE=fake is set only by the test runners
// (vite.config.ts for Vitest, playwright.config.ts for e2e), so a normal build uses Neon Auth.
import type { AuthService } from './authService'
import { fakeAuthService } from './fakeAuthService'
import { createNeonAuthService } from './neonAuthService'

export function createAuthService(): AuthService {
  if (import.meta.env.VITE_AUTH_MODE === 'fake') return fakeAuthService
  const authUrl = import.meta.env.VITE_NEON_AUTH_URL
  if (typeof authUrl !== 'string' || authUrl === '') {
    throw new Error('VITE_NEON_AUTH_URL is not set. See frontend/.env.example.')
  }
  return createNeonAuthService(authUrl)
}
