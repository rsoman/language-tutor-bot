/**
 * Step definitions for e2e/features/012-login-screens.feature.
 *
 * The fake sign-in service lives in fakeAuth.ts; fixtures.ts installs it in every scenario.
 */
import { expect, type Page } from '@playwright/test'

import { endSession, VALID_RESET_TOKEN } from './fakeAuth'
import { Given, Then, When } from './fixtures'

// --- Helpers -------------------------------------------------------------

function sessionPopup(page: Page) {
  return page.getByRole('dialog', { name: 'Your session has ended' })
}

function loginHeading(page: Page) {
  return page.getByRole('heading', { name: 'Log in', level: 1 })
}

async function fillLogin(page: Page, email: string, password: string) {
  await page.getByRole('textbox', { name: 'Email' }).fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
}

async function fillSignup(page: Page, email: string, password: string, again: string) {
  await page.getByRole('textbox', { name: 'Email' }).fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByLabel('Re-enter password', { exact: true }).fill(again)
}

// --- Given ---------------------------------------------------------------

Given(
  'an account {string} with password {string} exists',
  ({ fakeAuth }, email: string, password: string) => {
    fakeAuth.accounts[email] = password
  },
)

Given('the learner is signed out', ({ fakeAuth }) => {
  fakeAuth.signedInEmail = null
  fakeAuth.tokenGeneration += 1
})

Given('the learner is signed in as {string}', ({ fakeAuth }, email: string) => {
  expect(fakeAuth.signedInEmail).toBe(email)
})

Given('the sign-in service is down', ({ fakeAuth }) => {
  fakeAuth.down = true
})

Given('the sign-in service is slow', ({ fakeAuth }) => {
  fakeAuth.slow = true
})

// --- When ----------------------------------------------------------------

When('the learner opens the login screen', async ({ page }) => {
  await page.goto('/login')
})

When('the learner opens the sign-up screen', async ({ page }) => {
  await page.goto('/signup')
})

When(
  'the learner logs in as {string} with password {string}',
  async ({ page }, email: string, password: string) => {
    await expect(loginHeading(page)).toBeVisible()
    await fillLogin(page, email, password)
    await page.getByRole('button', { name: 'Log in' }).click()
  },
)

When(
  'the learner fills in {string} and {string}',
  async ({ page }, email: string, password: string) => {
    await fillLogin(page, email, password)
  },
)

When(
  'the learner signs up with {string} and password {string}',
  async ({ page }, email: string, password: string) => {
    await fillSignup(page, email, password, password)
    await page.getByRole('button', { name: 'Create account' }).click()
  },
)

When(
  'the learner fills the sign-up form with {string}, password {string} and {string}',
  async ({ page }, email: string, password: string, again: string) => {
    await fillSignup(page, email, password, again)
  },
)

When('the learner presses {string}', async ({ page }, name: string) => {
  await page.getByRole('button', { name, exact: true }).click()
})

When('the learner presses {string} twice', async ({ page }, name: string) => {
  const button = page.getByRole('button', { name, exact: true })
  // force: the second click must reach the button even if it is already disabled.
  await button.click()
  await page.getByRole('button', { name: 'Logging in…' }).click({ force: true })
})

When('the learner continues with Google as {string}', async ({ page, fakeAuth }, email: string) => {
  fakeAuth.googleEmail = email
  await page.getByRole('button', { name: 'Continue with Google' }).click()
})

When('the learner asks for a password reset link for {string}', async ({ page }, email: string) => {
  await page.goto('/login')
  await page.getByRole('link', { name: 'Forgot password?' }).click()
  // The login page has an Email field too: wait for the new page, or the email goes into the
  // old field just before the route changes and the reset form is sent empty.
  await expect(page.getByRole('heading', { name: 'Forgot password?', level: 1 })).toBeVisible()
  await page.getByRole('textbox', { name: 'Email' }).fill(email)
  await page.getByRole('button', { name: 'Send reset link' }).click()
})

When('the learner opens the forgot-password screen', async ({ page }) => {
  await page.goto('/forgot-password')
})

When('the learner sends a reset link to {string}', async ({ page }, email: string) => {
  await page.getByRole('textbox', { name: 'Email' }).fill(email)
  await page.getByRole('button', { name: 'Send reset link' }).click()
})

When(
  'the learner continues with Google as {string} in the popup',
  async ({ page, fakeAuth }, email: string) => {
    fakeAuth.googleEmail = email
    const popup = sessionPopup(page)
    await expect(popup).toBeVisible()
    await popup.getByRole('button', { name: 'Continue with Google' }).click()
  },
)

When('the learner opens a valid password reset link', async ({ page }) => {
  await page.goto(`/reset-password?token=${VALID_RESET_TOKEN}`)
})

When('the learner opens an expired password reset link', async ({ page }) => {
  await page.goto('/reset-password?token=expired-token')
})

When('the learner sets the new password {string}', async ({ page }, password: string) => {
  await page.getByLabel('New password', { exact: true }).fill(password)
  await page.getByLabel('Re-enter new password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Save new password' }).click()
})

When('the learner opens the account menu', async ({ page }) => {
  await page.getByRole('button', { name: 'Account' }).click()
})

When('the learner logs out', async ({ page }) => {
  await page.getByRole('menuitem', { name: 'Log out' }).click()
})

When('the session ends', async ({ page, fakeAuth }) => {
  // Let the screen finish loading first, so the session ends while the learner works, not
  // halfway through opening the screen.
  await page.waitForLoadState('networkidle')
  endSession(fakeAuth)
})

When(
  'the learner logs in again in the popup with password {string}',
  async ({ page, fakeAuth }, password: string) => {
    // The popup fills in the email of the learner who was signed in.
    const popup = sessionPopup(page)
    await expect(popup).toBeVisible()
    await popup.getByLabel('Password', { exact: true }).fill(password)
    await popup.getByRole('button', { name: 'Log in' }).click()
    expect(fakeAuth).toBeDefined()
  },
)

When(
  'the learner logs in in the popup as {string} with password {string}',
  async ({ page }, email: string, password: string) => {
    const popup = sessionPopup(page)
    await expect(popup).toBeVisible()
    await popup.getByRole('textbox', { name: 'Email' }).fill(email)
    await popup.getByLabel('Password', { exact: true }).fill(password)
    await popup.getByRole('button', { name: 'Log in' }).click()
  },
)

When(
  'the learner looks up {string} and sends {string} at the same time',
  async ({ page }, word: string, message: string) => {
    const lookup = page.getByRole('textbox', { name: 'Word to look up' })
    await lookup.fill(word)
    await page.getByRole('textbox', { name: 'Message' }).fill(message)
    // Both requests leave before the popup opens: dispatchEvent skips the wait for the button
    // to be clickable, which would last until the popup covers it.
    await Promise.all([
      page.getByRole('button', { name: 'Send', exact: true }).dispatchEvent('click'),
      lookup.press('Enter'),
    ])
  },
)

// --- Then ----------------------------------------------------------------

Then('the login screen is shown', async ({ page }) => {
  await expect(loginHeading(page)).toBeVisible()
})

Then('the email field still holds {string}', async ({ page }, email: string) => {
  await expect(page.getByRole('textbox', { name: 'Email' })).toHaveValue(email)
})

Then('no sign-up request was sent', ({ fakeAuth }) => {
  expect(fakeAuth.signUpRequests).toBe(0)
})

Then('no sign-in request was sent', ({ fakeAuth }) => {
  expect(fakeAuth.signInRequests).toBe(0)
})

Then('one sign-in request was sent', async ({ fakeAuth }) => {
  await expect.poll(() => fakeAuth.signInRequests).toBe(1)
})

Then('the button {string} is shown', async ({ page }, name: string) => {
  await expect(page.getByRole('button', { name, exact: true })).toBeVisible()
})

Then('a link {string} is shown', async ({ page }, name: string) => {
  await expect(page.getByRole('link', { name, exact: true })).toBeVisible()
})

Then('the account menu shows {string}', async ({ page }, email: string) => {
  await expect(page.getByRole('menu').getByText(email, { exact: true })).toBeVisible()
})

Then('the session popup is shown', async ({ page }) => {
  await expect(sessionPopup(page)).toBeVisible()
})

Then('exactly one session popup is shown', async ({ page }) => {
  await expect(sessionPopup(page)).toBeVisible()
  await expect(page.getByRole('dialog')).toHaveCount(1)
})

Then('the session popup is not shown', async ({ page }) => {
  await expect(sessionPopup(page)).toHaveCount(0)
})

Then('the tutor received {string} once', async ({ fakeApi }, message: string) => {
  await expect
    .poll(() => fakeApi.receivedMessages.filter((sent) => sent === message).length)
    .toBe(1)
})

Then('the dictionary received {string} once', async ({ fakeApi }, word: string) => {
  await expect.poll(() => fakeApi.receivedQueries.filter((query) => query === word).length).toBe(1)
})

Then('the side panel is not shown', async ({ page }) => {
  await expect(loginHeading(page)).toBeVisible()
  await expect(page.getByRole('complementary')).toBeHidden()
})

Then('the login form is centred', async ({ page }) => {
  const viewport = page.viewportSize()
  const box = await page.getByRole('main').locator('form').boundingBox()
  expect(viewport).not.toBeNull()
  expect(box).not.toBeNull()
  if (!viewport || !box) return
  const leftGap = box.x
  const rightGap = viewport.width - (box.x + box.width)
  expect(Math.abs(leftGap - rightGap)).toBeLessThanOrEqual(2)
})

Then('no sign-in token is in localStorage or sessionStorage', async ({ page }) => {
  await expect(page.getByRole('navigation', { name: 'Practice mode' })).toBeVisible()
  const stored = await page.evaluate(() => {
    const values: string[] = []
    for (const storage of [localStorage, sessionStorage]) {
      for (let index = 0; index < storage.length; index += 1) {
        const key = storage.key(index)
        if (key) values.push(`${key}=${storage.getItem(key) ?? ''}`)
      }
    }
    return values.join('\n')
  })
  expect(stored).not.toContain('fake-token')
})
