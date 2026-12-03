// Accessibility check for spec 012: axe finds no violations on each sign-in screen at the three
// D0004 breakpoints, on the session popup, and on the open account menu.
import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

import { installLearner } from '../steps/fakeAuth'

const screens = [
  { name: 'mobile', width: 390, height: 844 },
  { name: 'tablet', width: 834, height: 1112 },
  { name: 'desktop', width: 1280, height: 800 },
]
const pages = [
  { path: '/login', heading: 'Log in' },
  { path: '/signup', heading: 'Create an account' },
  { path: '/forgot-password', heading: 'Forgot password?' },
  { path: '/reset-password?token=some-token', heading: 'Set a new password' },
]

for (const screen of screens) {
  for (const authPage of pages) {
    test(`${authPage.path} has no axe violations on ${screen.name}`, async ({ page }) => {
      await installLearner(page, false)
      await page.setViewportSize({ width: screen.width, height: screen.height })
      await page.goto(authPage.path)
      await expect(page.getByRole('heading', { name: authPage.heading, level: 1 })).toBeVisible()
      const results = await new AxeBuilder({ page }).analyze()
      expect(results.violations).toEqual([])
    })
  }
}

test('the login screen with an error has no axe violations', async ({ page }) => {
  await installLearner(page, false)
  await page.goto('/login')
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByText('Enter your email and password.')).toBeVisible()
  const results = await new AxeBuilder({ page }).analyze()
  expect(results.violations).toEqual([])
})

test('the session popup has no axe violations', async ({ page }) => {
  await installLearner(page)
  // 'qaa': a private-use language code, valid for axe's lang rule (see axe.spec.ts).
  const language = {
    code: 'qaa',
    name: 'Examplish',
    native_name: 'Exemplar',
    level_system: 'TEST',
    levels: [{ code: 'L1', rank: 1 }],
  }
  await page.route('**/api/languages', (route) => route.fulfill({ json: [language] }))
  // The session has ended: the conversation start answers 401, which opens the popup.
  await page.route('**/api/conversations', (route) =>
    route.fulfill({ status: 401, json: { detail: 'Not signed in' } }),
  )
  await page.addInitScript(() =>
    localStorage.setItem('vaikhari.languageChoice', JSON.stringify({ code: 'qaa', level: 'L1' })),
  )
  await page.goto('/conversation')
  await expect(page.getByRole('dialog', { name: 'Your session has ended' })).toBeVisible()
  const results = await new AxeBuilder({ page }).analyze()
  expect(results.violations).toEqual([])
})

test('the open account menu has no axe violations', async ({ page }) => {
  await installLearner(page)
  await page.goto('/conversation')
  await page.getByRole('button', { name: 'Account' }).click()
  await expect(page.getByRole('menu')).toBeVisible()
  const results = await new AxeBuilder({ page }).analyze()
  expect(results.violations).toEqual([])
})
