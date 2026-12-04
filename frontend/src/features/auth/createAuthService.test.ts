// The fake sign-in service is for tests only: a production build must never use it
// (security.md#Authentication).
import { afterEach, describe, expect, test, vi } from 'vitest'

import { createAuthService } from './createAuthService'
import { fakeAuthService } from './fakeAuthService'

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('createAuthService', () => {
  test('uses the fake service when VITE_AUTH_MODE is fake outside a production build', () => {
    vi.stubEnv('VITE_AUTH_MODE', 'fake')
    vi.stubEnv('PROD', false)

    expect(createAuthService()).toBe(fakeAuthService)
  })

  test('refuses the fake service in a production build', () => {
    vi.stubEnv('VITE_AUTH_MODE', 'fake')
    vi.stubEnv('PROD', true)

    expect(() => createAuthService()).toThrow(
      'VITE_AUTH_MODE=fake is for tests only and cannot be used in a production build.',
    )
  })
})
