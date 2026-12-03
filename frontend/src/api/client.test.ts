import { http, HttpResponse } from 'msw'

import { EXAMPLISH } from '../test/fakeLanguages'
import { server } from '../test/server'
import { fetchLanguages, fetchScenarios, setApiAuth } from './client'

describe('fetchLanguages', () => {
  test('returns the languages when the response has the right shape', async () => {
    server.use(http.get('*/api/languages', () => HttpResponse.json([EXAMPLISH])))
    await expect(fetchLanguages()).resolves.toEqual([EXAMPLISH])
  })

  test('rejects a response with the wrong shape', async () => {
    server.use(
      http.get('*/api/languages', () => HttpResponse.json([{ code: 'xx', levels: 'not a list' }])),
    )
    await expect(fetchLanguages()).rejects.toThrow()
  })

  test('rejects a level without a whole-number rank', async () => {
    const broken = { ...EXAMPLISH, levels: [{ code: 'L1', rank: 1.5 }] }
    server.use(http.get('*/api/languages', () => HttpResponse.json([broken])))
    await expect(fetchLanguages()).rejects.toThrow()
  })

  test('rejects a failed request', async () => {
    server.use(http.get('*/api/languages', () => new HttpResponse(null, { status: 500 })))
    await expect(fetchLanguages()).rejects.toThrow('500')
  })
})

// Spec 012: API calls carry the sign-in token, and a 401 waits for the learner to log in again.
describe('signed-in API calls', () => {
  afterEach(() => setApiAuth(null))

  test('sends the token as a Bearer header', async () => {
    let header: string | null = null
    server.use(
      http.get('*/api/scenarios', ({ request }) => {
        header = request.headers.get('Authorization')
        return HttpResponse.json([])
      }),
    )
    setApiAuth({
      getToken: () => Promise.resolve('token-1'),
      onUnauthorized: () => Promise.resolve(false),
    })
    await fetchScenarios('xx', 'L1')
    expect(header).toBe('Bearer token-1')
  })

  test('sends no Authorization header when there is no token', async () => {
    let header: string | null = 'unset'
    server.use(
      http.get('*/api/scenarios', ({ request }) => {
        header = request.headers.get('Authorization')
        return HttpResponse.json([])
      }),
    )
    setApiAuth({
      getToken: () => Promise.resolve(null),
      onUnauthorized: () => Promise.resolve(false),
    })
    await fetchScenarios('xx', 'L1')
    expect(header).toBeNull()
  })

  test('after a 401 and the same learner logging in again, the request is sent once more', async () => {
    let calls = 0
    server.use(
      http.get('*/api/scenarios', ({ request }) => {
        calls += 1
        if (request.headers.get('Authorization') !== 'Bearer fresh') {
          return HttpResponse.json({ detail: 'Not signed in' }, { status: 401 })
        }
        return HttpResponse.json([])
      }),
    )
    let token = 'old'
    const onUnauthorized = vi.fn(() => {
      token = 'fresh'
      return Promise.resolve(true)
    })
    setApiAuth({ getToken: () => Promise.resolve(token), onUnauthorized })
    await expect(fetchScenarios('xx', 'L1')).resolves.toEqual([])
    expect(onUnauthorized).toHaveBeenCalledTimes(1)
    expect(calls).toBe(2)
  })

  test('a 401 is not sent again when the learner did not log in as the same person', async () => {
    server.use(
      http.get('*/api/scenarios', () =>
        HttpResponse.json({ detail: 'Not signed in' }, { status: 401 }),
      ),
    )
    setApiAuth({
      getToken: () => Promise.resolve('old'),
      onUnauthorized: () => Promise.resolve(false),
    })
    await expect(fetchScenarios('xx', 'L1')).rejects.toThrow('401')
  })
})
