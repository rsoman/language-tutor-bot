// A small fetch wrapper for the backend API.
// The Zod schemas in generated/schemas.ts come from the backend's OpenAPI schema
// (`pnpm gen:api`, ADR 0004). Never edit them by hand. Responses with a generated schema are
// parsed with it, so a response with the wrong shape fails like any other failed request.
// Exception: the tutor's output and word lookup schemas are hand-written in tutorTypes.ts until the owner's
// backend models exist. They are parsed the same way.
import type { z } from 'zod'

import {
  LanguagesLanguagesGetResponse,
  ListScenariosScenariosGetResponse,
  ListTopicsGrammarTopicsGetResponse,
  LookupWordWordsLookupGetQueryParams,
} from './generated/schemas'
import {
  ConversationSchema,
  TurnSchema,
  WordSchema,
  type Conversation,
  type Turn,
  type Word,
} from './tutorTypes'

export type { Conversation, Feedback, Segment, TutorMessage, Turn, Word } from './tutorTypes'

export type Language = z.infer<typeof LanguagesLanguagesGetResponse>[number]
export type Scenario = z.infer<typeof ListScenariosScenariosGetResponse>[number]
export type GrammarTopic = z.infer<typeof ListTopicsGrammarTopicsGetResponse>[number]

/** An API error that keeps the HTTP status, so callers can tell "not found" from a failure. */
export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

// In development Vite forwards /api/* to the FastAPI app (see vite.config.ts).
function apiUrl(path: string): string {
  return new URL(`/api${path}`, window.location.origin).toString()
}

async function getJson(path: string): Promise<unknown> {
  const response = await fetch(apiUrl(path))
  if (!response.ok) {
    throw new ApiError(`GET ${path} failed with status ${response.status}`, response.status)
  }
  return response.json()
}

async function postJson(path: string, body: unknown): Promise<unknown> {
  const response = await fetch(apiUrl(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    throw new ApiError(`POST ${path} failed with status ${response.status}`, response.status)
  }
  return response.json()
}

export async function fetchLanguages(): Promise<Language[]> {
  return LanguagesLanguagesGetResponse.parse(await getJson('/languages'))
}

export async function startConversation(
  language: string,
  level: string,
  scenarioId: string | null = null,
): Promise<Conversation> {
  const body = { language, level, scenario_id: scenarioId }
  return ConversationSchema.parse(await postJson('/conversations', body))
}

export async function sendTurn(conversationId: string, message: string): Promise<Turn> {
  const path = `/conversations/${encodeURIComponent(conversationId)}/turns`
  return TurnSchema.parse(await postJson(path, { message }))
}

export async function lookupWord(language: string, level: string, query: string): Promise<Word> {
  // The generated schema holds the backend's limits, so a request it would reject is not sent.
  const checked = LookupWordWordsLookupGetQueryParams.parse({ language, level, query })
  const params = new URLSearchParams(checked)
  return WordSchema.parse(await getJson(`/words/lookup?${params.toString()}`))
}

export async function fetchScenarios(language: string, level: string): Promise<Scenario[]> {
  const params = new URLSearchParams({ language, level })
  return ListScenariosScenariosGetResponse.parse(await getJson(`/scenarios?${params.toString()}`))
}

export async function fetchGrammarTopics(language: string, level: string): Promise<GrammarTopic[]> {
  const params = new URLSearchParams({ language, level })
  return ListTopicsGrammarTopicsGetResponse.parse(
    await getJson(`/grammar/topics?${params.toString()}`),
  )
}
