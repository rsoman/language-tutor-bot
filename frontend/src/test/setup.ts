// Runs before every Vitest file.
import '@testing-library/jest-dom/vitest'

import { cleanup } from '@testing-library/react'

import { resetFakeAuth } from './fakeAuth'
import { server } from './server'

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))
beforeEach(() => resetFakeAuth())
afterEach(() => {
  server.resetHandlers()
  cleanup()
  localStorage.clear()
})
afterAll(() => server.close())
