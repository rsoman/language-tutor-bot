import { defineConfig, devices } from '@playwright/test'
import { defineBddConfig } from 'playwright-bdd'

// playwright-bdd turns e2e/features/*.feature into Playwright tests (in .features-gen/),
// using the step definitions in e2e/steps/. Same idea as pytest-bdd on the backend.
const bddTestDir = defineBddConfig({
  features: 'e2e/features/*.feature',
  steps: 'e2e/steps/*.ts',
})

const port = 4173

export default defineConfig({
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? 'github' : 'list',
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    trace: 'off',
  },
  projects: [
    // The spec's acceptance criteria, generated from the .feature files.
    { name: 'bdd', testDir: bddTestDir, use: { ...devices['Desktop Chrome'] } },
    // Plain Playwright tests for non-behavioural criteria such as accessibility.
    { name: 'a11y', testDir: 'e2e/a11y', use: { ...devices['Desktop Chrome'] } },
    // Layout criteria that need a real browser (CSS grid), such as column counts.
    { name: 'layout', testDir: 'e2e/layout', use: { ...devices['Desktop Chrome'] } },
    // Screenshots of each mode at each breakpoint, uploaded by CI for PR review.
    { name: 'screenshots', testDir: 'e2e/screenshots', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    // --host 127.0.0.1: Vite may otherwise listen only on IPv6 (::1) on CI runners,
    // and the readiness check below would never connect.
    // VITE_AUTH_MODE=fake: the app talks to the fake sign-in service in e2e/steps/fakeAuth.ts
    // instead of Neon Auth (spec 012).
    command: `pnpm exec vite --host 127.0.0.1 --port ${port} --strictPort`,
    env: { VITE_AUTH_MODE: 'fake' },
    url: `http://127.0.0.1:${port}`,
    // Never reuse a dev server: it may run without VITE_AUTH_MODE=fake.
    reuseExistingServer: false,
  },
})
