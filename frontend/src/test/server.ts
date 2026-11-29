// A fake backend for Vitest, built with MSW (Mock Service Worker). It answers fetch()
// calls in Node, so component tests never reach a real API. Tests can override a
// handler with server.use(...).
import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

import { EXAMPLISH, SAMPLESE } from './fakeLanguages'
import { SCENE_ONE } from './fakeScenarios'
import { conversationId } from './conversationIds'

export const server = setupServer(
  http.get('*/api/languages', () => HttpResponse.json([EXAMPLISH, SAMPLESE])),
  http.post('*/api/conversations', () =>
    HttpResponse.json(
      {
        id: conversationId(1),
        opening: { text: 'Fake opening', translation: 'Fake opening translation' },
      },
      { status: 201 },
    ),
  ),
  http.get('*/api/scenarios', () => HttpResponse.json([SCENE_ONE])),
  http.post('*/api/conversations/:id/turns', () =>
    HttpResponse.json({ feedback: [], reply: { text: 'Fake reply', translation: null } }),
  ),
)
