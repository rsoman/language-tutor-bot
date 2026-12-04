// Spec 005 layout criteria: column counts per breakpoint (D0004). They need a real browser
// for CSS grid, so they run here instead of in Vitest (jsdom does no layout).
import { expect, test, type Page } from '@playwright/test'

import { SCENE_ONE, SCENE_THREE, SCENE_TWO } from '../../src/test/fakeScenarios'
import { installLearner } from '../steps/fakeAuth'

// Spec 012: every screen needs a signed-in learner.
test.beforeEach(async ({ page }) => {
  await installLearner(page)
})

const LANGUAGES = [
  {
    code: 'qaa',
    name: 'Testish',
    native_name: 'Testish',
    level_system: 'TEST',
    levels: [
      { code: 'L1', rank: 1 },
      { code: 'L2', rank: 2 },
    ],
  },
]

// Four scenarios at L1, more than one row holds at any breakpoint.
const SCENARIOS = [
  SCENE_ONE,
  SCENE_TWO,
  { ...SCENE_ONE, id: 's-5', title: 'Scene five' },
  { ...SCENE_TWO, id: 's-6', title: 'Scene six' },
  SCENE_THREE,
]

async function openScenarioPage(page: Page, width: number, height: number) {
  await page.route('**/api/languages', (route) => route.fulfill({ json: LANGUAGES }))
  await page.route('**/api/scenarios?*', (route) => route.fulfill({ json: SCENARIOS }))
  await page.setViewportSize({ width, height })
  await page.addInitScript(() =>
    localStorage.setItem(
      'vaikhari.languageChoice',
      JSON.stringify({ code: 'qaa', level: 'L1', levels: { qaa: 'L1' } }),
    ),
  )
  await page.goto('/conversation/scenarios')
}

/** How many columns the cards of a section sit in: the number of different left edges. */
async function columnCount(page: Page, heading: string): Promise<number> {
  const items = page.getByRole('region', { name: heading }).getByRole('listitem')
  await expect(items.first()).toBeVisible()
  const lefts = await items.evaluateAll((elements) =>
    elements.map((element) => Math.round(element.getBoundingClientRect().left)),
  )
  return new Set(lefts).size
}

test('the desktop layout has 3 columns', async ({ page }) => {
  await openScenarioPage(page, 1280, 800)
  expect(await columnCount(page, 'All L1 scenarios')).toBe(3)
})

test('the tablet layout has 2 columns', async ({ page }) => {
  await openScenarioPage(page, 834, 1112)
  expect(await columnCount(page, 'All L1 scenarios')).toBe(2)
})

test('on a phone the full list is single-column rows', async ({ page }) => {
  await openScenarioPage(page, 390, 844)
  expect(await columnCount(page, 'All L1 scenarios')).toBe(1)
  expect(await columnCount(page, 'Stretch · L2')).toBe(1)
})
