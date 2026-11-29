/**
 * Step definitions for e2e/features/004-word-help.feature.
 * The fake dictionary lives in fixtures.ts.
 */
import { expect, type Page } from '@playwright/test'

import { Given, Then, When } from './fixtures'

function panel(page: Page) {
  return page.getByRole('dialog', { name: 'Word help' })
}

function messageBox(page: Page) {
  return page.getByRole('textbox', { name: 'Message' })
}

function wordHelpButton(page: Page) {
  return page.getByRole('button', { name: 'Word help', exact: true })
}

Given(
  'the dictionary knows {string} as {string}, a {string} with {string} {string} and {string} {string}',
  async (
    { fakeApi },
    query: string,
    headword: string,
    partOfSpeech: string,
    name1: string,
    value1: string,
    name2: string,
    value2: string,
  ) => {
    fakeApi.dictionary[query] = {
      headword,
      part_of_speech: partOfSpeech,
      features: [
        { name: name1, value: value1 },
        { name: name2, value: value2 },
      ],
      example: { text: 'Example sentence.', translation: 'Example translation.' },
    }
  },
)

Given(
  'the dictionary knows {string} as {string}, an {string} with no features and no example',
  async ({ fakeApi }, query: string, headword: string, partOfSpeech: string) => {
    fakeApi.dictionary[query] = {
      headword,
      part_of_speech: partOfSpeech,
      features: [],
      example: null,
    }
  },
)

Given('the word lookup will fail once', async ({ fakeApi }) => {
  fakeApi.lookupFailuresLeft = 1
})

Given('the dictionary answers {string} slowly', async ({ fakeApi }, query: string) => {
  fakeApi.slowQueries.push(query)
})

When('the learner opens word help', async ({ page }) => {
  await wordHelpButton(page).click()
})

When('the learner looks up {string}', async ({ page }, word: string) => {
  await panel(page).getByRole('textbox', { name: 'Word to look up' }).fill(word)
  await panel(page).getByRole('textbox', { name: 'Word to look up' }).press('Enter')
})

When('the learner types {string} in word help', async ({ page }, word: string) => {
  await panel(page).getByRole('textbox', { name: 'Word to look up' }).fill(word)
})

When('the learner picks the word help button', async ({ page }) => {
  await wordHelpButton(page).click()
})

When('the learner inserts the word into the message', async ({ page }) => {
  await panel(page).getByRole('button', { name: 'Insert into my message' }).click()
})

// 'the learner presses Escape' is shared, in main-screen-shell.steps.ts.

Then('the word help panel is shown', async ({ page }) => {
  await expect(panel(page)).toBeVisible()
})

Then('the word help panel is not shown', async ({ page }) => {
  await expect(panel(page)).toHaveCount(0)
})

Then('the word help input has focus', async ({ page }) => {
  await expect(panel(page).getByRole('textbox', { name: 'Word to look up' })).toBeFocused()
})

Then('the word help shows {string}', async ({ page }, text: string) => {
  await expect(panel(page).getByText(text, { exact: true })).toBeVisible()
})

Then('the word help does not show {string}', async ({ page, fakeApi }, text: string) => {
  // Wait until every lookup the page sent has been answered, so a late answer has arrived.
  await expect.poll(() => fakeApi.answeredQueries.length).toBe(fakeApi.receivedQueries.length)
  await expect(panel(page).getByText(text, { exact: true })).toHaveCount(0)
})

Then('the word help shows no example sentence', async ({ page }) => {
  await expect(panel(page).getByText('Example sentence.', { exact: true })).toHaveCount(0)
})

Then('the message box contains {string}', async ({ page }, text: string) => {
  await expect(messageBox(page)).toHaveValue(text)
})

Then('the message box contains exactly {string}', async ({ page }, text: string) => {
  await expect(messageBox(page)).toHaveValue(text)
})

Then('the message box has focus', async ({ page }) => {
  await expect(messageBox(page)).toBeFocused()
})

Then('no word lookup was sent', async ({ page, fakeApi }) => {
  // There is no event to wait for when nothing is sent, so give a stray request a moment to
  // reach the fake dictionary before checking that none did.
  await expect(panel(page)).toBeVisible()
  await page.waitForTimeout(250)
  expect(fakeApi.receivedQueries).toEqual([])
})

Then('the word lookup sent was {string}', async ({ fakeApi }, query: string) => {
  await expect.poll(() => fakeApi.receivedQueries).toEqual([query])
})

Then('the {string} button in word help is disabled', async ({ page }, label: string) => {
  await expect(panel(page).getByRole('button', { name: label })).toBeDisabled()
})

Then('the word help panel sits just above the tab bar', async ({ page }) => {
  const box = await panel(page).boundingBox()
  const tabs = await page.getByRole('navigation', { name: 'Practice mode' }).boundingBox()
  expect(box).not.toBeNull()
  expect(tabs).not.toBeNull()
  if (!box || !tabs) return
  const gap = tabs.y - (box.y + box.height)
  expect(gap).toBeGreaterThanOrEqual(0)
  expect(gap).toBeLessThan(8)
})

Then('the word help button has focus', async ({ page }) => {
  await expect(wordHelpButton(page)).toBeFocused()
})

Then('the word help panel spans the width of the screen', async ({ page }) => {
  const box = await panel(page).boundingBox()
  const viewport = page.viewportSize()
  expect(box).not.toBeNull()
  expect(viewport).not.toBeNull()
  if (!box || !viewport) return
  expect(Math.round(box.x)).toBe(0)
  expect(Math.round(box.width)).toBe(viewport.width)
})
