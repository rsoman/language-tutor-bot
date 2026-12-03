/**
 * Shared fixtures for the BDD steps.
 *
 * `fakeApi` replaces the backend: every request to /api/languages is answered by
 * page.route() from the data below, so the tests never need FastAPI running and never
 * depend on a real language. Steps can change the data mid-scenario, for example to
 * stop offering a language before a reload.
 */
import { expect } from '@playwright/test'
import { test as base, createBdd } from 'playwright-bdd'

import { conversationId } from '../../src/test/conversationIds'
import { installFakeAuth, signedInFakeAuth, type FakeAuth } from './fakeAuth'

export type FakeLevel = { code: string; rank: number }

export type FakeLanguage = {
  code: string
  name: string
  native_name: string
  level_system: string
  levels: FakeLevel[]
}

export const EXAMPLISH: FakeLanguage = {
  code: 'xx',
  name: 'Examplish',
  native_name: 'Exemplar',
  level_system: 'TEST',
  levels: [
    { code: 'L1', rank: 1 },
    { code: 'L2', rank: 2 },
  ],
}

export const SAMPLESE: FakeLanguage = {
  code: 'yy',
  name: 'Samplese',
  native_name: 'Samplo',
  level_system: 'TEST',
  levels: [{ code: 'S1', rank: 1 }],
}

export type FakeTutorMessage = { text: string; translation: string | null }

export type FakeSegment = { text: string; changed: boolean }

export type FakeFeedback = {
  id: string
  kind: 'grammar_error' | 'new_word' | 'known_word' | 'unclear_word'
  original: string | null
  replacement: string | null
  explanation: string | null
  corrected_sentence: FakeSegment[] | null
}

export type FakeWord = {
  headword: string
  part_of_speech: string
  features: { name: string; value: string }[]
  example: FakeTutorMessage | null
}

export type FakeScenario = {
  id: string
  title: string
  native_title: string
  topics: string
  level: string
  recommended: boolean
  done: boolean
  last_result: string | null
}

export type FakeGrammarTopic = {
  id: string
  title: string
  example: string
  times_learned: number
  best_score: { correct: number; total: number } | null
  passed: boolean
}

export type FakeApi = {
  languages: FakeLanguage[]
  /** How many of the next /api/languages requests should fail with a 500. */
  failuresLeft: number
  /** What POST /api/conversations answers with. */
  opening: FakeTutorMessage
  /** What the next POST /api/conversations/{id}/turns answers with. */
  reply: FakeTutorMessage
  feedback: FakeFeedback[]
  /** How many of the next turn requests should fail with a 500. */
  turnFailuresLeft: number
  /** How many of the next POST /api/conversations requests should fail with a 500. */
  startFailuresLeft: number
  /** When true, POST /api/conversations does not answer until the scenario ends. */
  slowStart: boolean
  /** When true, turn requests do not answer until the scenario ends. */
  slowReply: boolean
  /** The message of every turn request the fake tutor received, oldest first. */
  receivedMessages: string[]
  /** Word lookups: query -> word. Anything else answers 404. */
  dictionary: Record<string, FakeWord>
  /** The scenarios /api/scenarios answers with, whatever the level. */
  scenarios: FakeScenario[]
  /** Answers for one level only, in place of `scenarios`. */
  scenariosByLevel: Record<string, FakeScenario[]>
  /** How many of the next /api/scenarios requests should fail with a 500. */
  scenarioFailuresLeft: number
  /** When true, /api/scenarios does not answer until the scenario ends. */
  slowScenarios: boolean
  /** The scenario_id of every POST /api/conversations, in order (null for none). */
  conversationScenarios: (string | null)[]
  /** How many of the next word lookups should fail with a 500. */
  lookupFailuresLeft: number
  /** Queries whose lookup is held until a later lookup has answered (or the scenario ends). */
  slowQueries: string[]
  /** The query of every word lookup the fake dictionary received, oldest first. */
  receivedQueries: string[]
  /** The queries the fake dictionary has answered, in the order it answered them. */
  answeredQueries: string[]
  /** Grammar topics by language code. A language not listed has none. */
  grammarTopics: Record<string, FakeGrammarTopic[]>
  /** How many of the next grammar topics requests should fail with a 500. */
  grammarFailuresLeft: number
  /** When true, grammar topics requests do not answer until the scenario ends. */
  slowGrammar: boolean
  /** When true, /api/languages answers with JSON of the wrong shape. */
  wrongShape: boolean
  /** When true, /api/languages does not answer until the scenario ends. */
  slow: boolean
}

export const test = base.extend<{ fakeApi: FakeApi; fakeAuth: FakeAuth }>({
  // auto: true installs the fake backend in every scenario, even one whose steps never
  // mention it, so no test can reach a real API by accident.
  fakeApi: [
    async ({ page }, use) => {
      const api: FakeApi = {
        languages: [EXAMPLISH, SAMPLESE],
        failuresLeft: 0,
        opening: { text: 'Default opening', translation: null },
        reply: { text: 'Default reply', translation: null },
        feedback: [],
        turnFailuresLeft: 0,
        startFailuresLeft: 0,
        slowStart: false,
        slowReply: false,
        receivedMessages: [],
        dictionary: {},
        scenarios: [],
        scenariosByLevel: {},
        scenarioFailuresLeft: 0,
        slowScenarios: false,
        conversationScenarios: [],
        lookupFailuresLeft: 0,
        slowQueries: [],
        receivedQueries: [],
        answeredQueries: [],
        grammarTopics: {},
        grammarFailuresLeft: 0,
        slowGrammar: false,
        wrongShape: false,
        slow: false,
      }
      // A slow request is held until the scenario ends, then released.
      let releaseSlow: () => void = () => {}
      const slowDone = new Promise<void>((resolve) => {
        releaseSlow = resolve
      })
      let conversationCount = 0
      await page.route('**/api/languages', async (route) => {
        if (api.slow) {
          await slowDone
          await route.abort().catch(() => {})
          return
        }
        if (api.failuresLeft > 0) {
          api.failuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        if (api.wrongShape) {
          await route.fulfill({ json: [{ code: 'xx', levels: 'not a list' }] })
          return
        }
        await route.fulfill({ json: api.languages })
      })
      await page.route('**/api/conversations', async (route) => {
        if (api.slowStart) {
          await slowDone
          await route.abort().catch(() => {})
          return
        }
        if (api.startFailuresLeft > 0) {
          api.startFailuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        conversationCount += 1
        const body = route.request().postDataJSON() as { scenario_id?: string | null }
        api.conversationScenarios.push(body.scenario_id ?? null)
        await route.fulfill({
          status: 201,
          json: { id: conversationId(conversationCount), opening: api.opening },
        })
      })
      await page.route('**/api/conversations/*/turns', async (route) => {
        const body = route.request().postDataJSON() as { message: string }
        api.receivedMessages.push(body.message)
        // Failures come first, so "fail once" and "slow" combine: the first turn fails at once,
        // the next ones hang.
        if (api.turnFailuresLeft > 0) {
          api.turnFailuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        if (api.slowReply) {
          await slowDone
          await route.abort().catch(() => {})
          return
        }
        await route.fulfill({ json: { feedback: api.feedback, reply: api.reply } })
      })
      // A slow lookup waits for the next lookup to answer, so its answer arrives late.
      let releaseHeldLookups: () => void = () => {}
      let nextLookupAnswered = new Promise<void>((resolve) => {
        releaseHeldLookups = resolve
      })
      await page.route('**/api/words/lookup?*', async (route) => {
        const query = new URL(route.request().url()).searchParams.get('query') ?? ''
        api.receivedQueries.push(query)
        if (api.lookupFailuresLeft > 0) {
          api.lookupFailuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        if (api.slowQueries.includes(query)) {
          const released = await Promise.race([
            nextLookupAnswered.then(() => true),
            slowDone.then(() => false),
          ])
          if (!released) {
            await route.abort().catch(() => {})
            return
          }
        }
        const word = api.dictionary[query]
        if (word) {
          await route.fulfill({ json: word })
        } else {
          await route.fulfill({ status: 404, json: { detail: 'No match' } })
        }
        api.answeredQueries.push(query)
        releaseHeldLookups()
        nextLookupAnswered = new Promise<void>((resolve) => {
          releaseHeldLookups = resolve
        })
      })
      await page.route('**/api/scenarios?*', async (route) => {
        if (api.slowScenarios) {
          await slowDone
          await route.abort().catch(() => {})
          return
        }
        if (api.scenarioFailuresLeft > 0) {
          api.scenarioFailuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        const level = new URL(route.request().url()).searchParams.get('level') ?? ''
        await route.fulfill({ json: api.scenariosByLevel[level] ?? api.scenarios })
      })
      await page.route('**/api/grammar/topics?*', async (route) => {
        if (api.slowGrammar) {
          await slowDone
          await route.abort().catch(() => {})
          return
        }
        if (api.grammarFailuresLeft > 0) {
          api.grammarFailuresLeft -= 1
          await route.fulfill({ status: 500, body: 'fake failure' })
          return
        }
        const language = new URL(route.request().url()).searchParams.get('language') ?? ''
        await route.fulfill({ json: api.grammarTopics[language] ?? [] })
      })
      await use(api)
      releaseSlow()
    },
    { auto: true },
  ],
  // Spec 012: every scenario starts signed in as learner@example.com, so scenarios written
  // before sign-in existed run unchanged. Depends on fakeApi so its /api guard runs first.
  fakeAuth: [
    async ({ page, fakeApi }, use) => {
      expect(fakeApi).toBeDefined()
      const auth = signedInFakeAuth()
      let endScenario: () => void = () => {}
      const scenarioEnded = new Promise<void>((resolve) => {
        endScenario = resolve
      })
      await installFakeAuth(page, auth, scenarioEnded)
      await use(auth)
      endScenario()
    },
    { auto: true },
  ],
})

export const { Given, When, Then } = createBdd(test)
