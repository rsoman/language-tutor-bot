/**
 * Step definitions for e2e/features/006-grammar-topics.feature.
 * The fake topics live here; the fake API that serves them is in fixtures.ts.
 */
import { expect, type Page } from '@playwright/test'

import { EXAMPLISH, SAMPLESE, Given, Then, When, type FakeGrammarTopic } from './fixtures'

/** The fake set for Examplish at L1 (spec 006, Test scenarios). */
function examplishTopics(): FakeGrammarTopic[] {
  return [
    {
      id: 'g-1',
      title: 'Topic one',
      example: 'Example one',
      times_learned: 2,
      best_score: { correct: 8, total: 10 },
      passed: true,
    },
    {
      id: 'g-2',
      title: 'Topic two',
      example: 'Example two',
      times_learned: 1,
      best_score: { correct: 5, total: 10 },
      passed: false,
    },
    {
      id: 'g-3',
      title: 'Topic three',
      example: 'Example three',
      times_learned: 0,
      best_score: null,
      passed: false,
    },
  ]
}

/** The fake set for Samplese at S1: one topic, not started. */
function sampleseTopics(): FakeGrammarTopic[] {
  return [
    {
      id: 'g-s1',
      title: 'Samplese topic',
      example: 'Samplese example',
      times_learned: 0,
      best_score: null,
      passed: false,
    },
  ]
}

/** One topic card: an article named by the topic's title. */
function topic(page: Page, title: string) {
  return page.getByRole('main').getByRole('article', { name: title, exact: true })
}

function topicList(page: Page) {
  return page.getByRole('list', { name: 'Grammar topics' })
}

function comboBar(page: Page) {
  return page.getByRole('region', { name: 'Combination test' })
}

function comboAction(page: Page) {
  return page.getByTestId('combo-action')
}

/** The Examplish topic with this title, so a Given can change its progress. */
function examplishTopic(topics: FakeGrammarTopic[], title: string): FakeGrammarTopic {
  const found = topics.find((candidate) => candidate.title === title)
  if (!found) throw new Error(`No fake topic named ${title}`)
  return found
}

// --- Given ---------------------------------------------------------------

Given('the grammar topics on offer are the fake set', async ({ fakeApi }) => {
  fakeApi.grammarTopics = {
    [EXAMPLISH.code]: examplishTopics(),
    [SAMPLESE.code]: sampleseTopics(),
  }
})

Given('no grammar topics are on offer', async ({ fakeApi }) => {
  fakeApi.grammarTopics = {}
})

Given('no grammar topic on offer is passed', async ({ fakeApi }) => {
  for (const topics of Object.values(fakeApi.grammarTopics)) {
    for (const each of topics) each.passed = false
  }
})

Given('the grammar topics request fails once', async ({ fakeApi }) => {
  fakeApi.grammarFailuresLeft = 1
})

Given('the grammar topics request is slow', async ({ fakeApi }) => {
  fakeApi.slowGrammar = true
})

Given(
  '{string} has been learned {int}× with no test yet',
  async ({ fakeApi }, title: string, times: number) => {
    const found = examplishTopic(fakeApi.grammarTopics[EXAMPLISH.code] ?? [], title)
    found.times_learned = times
    found.best_score = null
  },
)

Given(
  '{string} has been tested {int}\\/{int} and passed without being learned',
  async ({ fakeApi }, title: string, correct: number, total: number) => {
    const found = examplishTopic(fakeApi.grammarTopics[EXAMPLISH.code] ?? [], title)
    found.times_learned = 0
    found.best_score = { correct, total }
    found.passed = true
  },
)

// --- When ----------------------------------------------------------------

When('the learner opens Grammar', async ({ page }) => {
  await page.goto('/grammar')
  await expect(page.getByRole('main').getByRole('heading', { level: 2 })).toBeVisible()
})

When('the learner ticks {string}', async ({ page }, title: string) => {
  await page.getByRole('checkbox', { name: `Include ${title} in combination test` }).check()
})

When('the learner starts the combination test', async ({ page }) => {
  await comboAction(page).click()
})

When('the learner picks {string} for {string}', async ({ page }, label: string, title: string) => {
  await topic(page, title).getByRole('link', { name: label, exact: true }).click()
})

// --- Then ----------------------------------------------------------------

Then('the topics listed are {string}', async ({ page }, titles: string) => {
  await expect(topicList(page).getByTestId('topic-title')).toHaveText(titles.split(', '))
})

Then('the {string} topic shows {string}', async ({ page }, title: string, text: string) => {
  await expect(topic(page, title)).toContainText(text)
})

Then('the {string} topic offers {string}', async ({ page }, title: string, label: string) => {
  await expect(topic(page, title).getByRole('link', { name: label, exact: true })).toBeVisible()
})

Then(
  'the combination test action reads {string} and is disabled',
  async ({ page }, label: string) => {
    await expect(comboAction(page)).toHaveText(label)
    await expect(comboAction(page)).toBeDisabled()
  },
)

Then('the combination test action reads {string}', async ({ page }, label: string) => {
  await expect(comboAction(page)).toHaveText(label)
  await expect(comboAction(page)).toBeEnabled()
})

Then('{string} is disabled', async ({ page }, label: string) => {
  await expect(page.getByRole('main').getByRole('button', { name: label })).toBeDisabled()
})

Then('only {string} is ticked', async ({ page }, title: string) => {
  const boxes = topicList(page).getByRole('checkbox')
  for (const box of await boxes.all()) {
    const name = await box.getAttribute('aria-label')
    const expected = name === `Include ${title} in combination test`
    await expect(box).toBeChecked({ checked: expected })
  }
})

Then('no topic is ticked', async ({ page }) => {
  await expect(topicList(page)).toBeVisible()
  for (const box of await topicList(page).getByRole('checkbox').all()) {
    await expect(box).not.toBeChecked()
  }
})

Then('the combination test bar is just above the mode tabs', async ({ page }) => {
  const bar = await comboBar(page).boundingBox()
  const tabs = await page.getByRole('navigation', { name: 'Practice mode' }).boundingBox()
  expect(bar).not.toBeNull()
  expect(tabs).not.toBeNull()
  if (!bar || !tabs) return
  const gap = tabs.y - (bar.y + bar.height)
  expect(gap).toBeGreaterThanOrEqual(0)
  expect(gap).toBeLessThan(40)
})

Then(
  'the combination test bar holds only "Select all passed", "Clear" and the combination test action',
  async ({ page }) => {
    const bar = comboBar(page)
    await expect(bar.getByRole('heading', { name: 'Combination test' })).toBeHidden()
    await expect(bar.getByText('Tick the topics to test together', { exact: false })).toBeHidden()
    const shown = bar.locator('button:visible, a:visible')
    await expect(shown).toHaveText(['Select all passed', 'Clear', 'Choose topics first'])
  },
)
