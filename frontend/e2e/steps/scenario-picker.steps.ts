/**
 * Step definitions for e2e/features/005-scenario-picker.feature.
 * The fake scenarios live here; the fake API that serves them is in fixtures.ts.
 */
import { expect, type Page } from '@playwright/test'

import { Given, Then, When, type FakeScenario } from './fixtures'

const CAFE: FakeScenario = {
  id: 's-cafe',
  title: 'Cafe scene',
  native_title: 'Cafe native',
  topics: 'Drinks',
  level: 'L1',
  recommended: true,
  done: false,
  last_result: null,
}

const BAKERY: FakeScenario = {
  id: 's-bakery',
  title: 'Bakery scene',
  native_title: 'Bakery native',
  topics: 'Bread',
  level: 'L1',
  recommended: false,
  done: true,
  last_result: 'Last time: 1 correction',
}

const DOCTOR: FakeScenario = {
  id: 's-doctor',
  title: 'Doctor scene',
  native_title: 'Doctor native',
  topics: 'Body',
  level: 'L2',
  recommended: false,
  done: false,
  last_result: null,
}

/** A scenario card: a button whose name starts with the scenario's title. */
function card(page: Page, title: string) {
  return page
    .getByRole('main')
    .getByRole('button', { name: new RegExp(`^${title}`) })
    .first()
}

function section(page: Page, heading: string) {
  return page.getByRole('region', { name: heading, exact: true })
}

/** Matches a card's text by its first words: the title comes first in each card. */
function startsWith(title: string): RegExp {
  return new RegExp(`^${title}`)
}

// --- Given ---------------------------------------------------------------

Given('the scenarios on offer are the fake set', async ({ fakeApi }) => {
  fakeApi.scenarios = [CAFE, BAKERY, DOCTOR]
})

Given('the scenarios on offer are only at {string}', async ({ fakeApi }, level: string) => {
  fakeApi.scenarios = fakeApi.scenarios.filter((scenario) => scenario.level === level)
})

Given('every {string} scenario on offer is recommended', async ({ fakeApi }, level: string) => {
  fakeApi.scenarios = fakeApi.scenarios.map((scenario) =>
    scenario.level === level ? { ...scenario, recommended: true } : scenario,
  )
})

Given('every {string} scenario on offer is done', async ({ fakeApi }, level: string) => {
  fakeApi.scenarios = fakeApi.scenarios.map((scenario) =>
    scenario.level === level ? { ...scenario, done: true } : scenario,
  )
})

Given('no scenario on offer is recommended', async ({ fakeApi }) => {
  fakeApi.scenarios = fakeApi.scenarios.map((scenario) => ({ ...scenario, recommended: false }))
})

Given('no scenarios are on offer', async ({ fakeApi }) => {
  fakeApi.scenarios = []
})

Given('the scenarios request fails once', async ({ fakeApi }) => {
  fakeApi.scenarioFailuresLeft = 1
})

Given('the scenarios request is slow', async ({ fakeApi }) => {
  fakeApi.slowScenarios = true
})

Given(
  'at level {string} the API also sends {string} at {string}',
  async ({ fakeApi }, askedLevel: string, title: string, sentLevel: string) => {
    const extra = fakeApi.scenarios.find((scenario) => scenario.title === title)
    if (!extra) throw new Error(`No fake scenario called ${title}`)
    const atAskedLevel = fakeApi.scenarios.filter((scenario) => scenario.level === askedLevel)
    fakeApi.scenariosByLevel[askedLevel] = [...atAskedLevel, { ...extra, level: sentLevel }]
  },
)

// --- When ----------------------------------------------------------------

When('the learner opens the scenario page', async ({ page }) => {
  await page.getByRole('link', { name: /Choose a scenario|Change$/ }).click()
  await expect(page.getByRole('heading', { name: 'Choose a scenario' })).toBeVisible()
})

When('the learner picks the scenario {string}', async ({ page }, title: string) => {
  await card(page, title).click()
})

// --- Then ----------------------------------------------------------------

Then('the scenario chip reads {string}', async ({ page }, text: string) => {
  await expect(page.getByRole('link', { name: text, exact: true })).toBeVisible()
})

Then('the section {string} lists {string}', async ({ page }, heading: string, titles: string) => {
  const cards = section(page, heading).getByRole('listitem')
  await expect(cards).toHaveText(titles.split(', ').map(startsWith))
})

Then('the page has no section {string}', async ({ page }, heading: string) => {
  await expect(page.getByRole('heading', { name: 'Choose a scenario' })).toBeVisible()
  await expect(section(page, heading)).toHaveCount(0)
})

Then('the page says {string}', async ({ page }, text: string) => {
  await expect(page.getByRole('main').getByText(text, { exact: true })).toBeVisible()
})

Then('the page does not say {string}', async ({ page }, text: string) => {
  await expect(page.getByRole('heading', { name: 'Choose a scenario' })).toBeVisible()
  await expect(page.getByRole('main').getByText(text, { exact: true })).toHaveCount(0)
})

Then('the page does not list {string}', async ({ page }, title: string) => {
  await expect(page.getByRole('main').getByRole('listitem')).not.toHaveCount(0)
  await expect(card(page, title)).toHaveCount(0)
})

Then('the {string} card shows {string}', async ({ page }, title: string, text: string) => {
  await expect(card(page, title)).toContainText(text)
})

Then(
  'the {string} cards sit in one row that scrolls sideways',
  async ({ page }, heading: string) => {
    const list = section(page, heading).getByRole('list')
    // Wait for the cards: they arrive after the sign-in token is fetched (spec 012).
    await expect(list.getByRole('listitem').first()).toBeVisible()
    const tops = await list
      .getByRole('listitem')
      .evaluateAll((items) => items.map((item) => item.getBoundingClientRect().top))
    expect(tops.length).toBeGreaterThan(1)
    expect(new Set(tops).size).toBe(1)
    const scrolls = await list.evaluate(
      (element) =>
        getComputedStyle(element).overflowX === 'auto' && element.scrollWidth > element.clientWidth,
    )
    expect(scrolls).toBe(true)
  },
)

Then('the chat does not show {string}', async ({ page }, text: string) => {
  await expect(page.getByRole('textbox', { name: 'Message' })).toBeVisible()
  await expect(page.getByRole('main').getByText(text, { exact: true })).toHaveCount(0)
})

Then(
  'the conversation was started with scenario {string}',
  async ({ page, fakeApi }, scenarioId: string) => {
    await expect(page.getByRole('textbox', { name: 'Message' })).toBeVisible()
    await expect.poll(() => fakeApi.conversationScenarios.at(-1)).toBe(scenarioId)
  },
)
