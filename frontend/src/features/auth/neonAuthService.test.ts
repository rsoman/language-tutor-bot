// The Neon Auth adapter, with the SDK replaced by a stub: no test reaches Neon (testing.md).
import { AuthFailure } from './authService'
import { createNeonAuthService } from './neonAuthService'

const adapter = {
  getSession: vi.fn(),
  signIn: { email: vi.fn(), social: vi.fn() },
  signUp: { email: vi.fn() },
  signOut: vi.fn(),
  requestPasswordReset: vi.fn(),
  resetPassword: vi.fn(),
}
vi.mock('@neon/auth', () => ({
  createAuthClient: () => adapter,
}))

const service = createNeonAuthService('https://auth.example.test')

async function failureOf(promise: Promise<unknown>): Promise<AuthFailure> {
  try {
    await promise
  } catch (error) {
    if (error instanceof AuthFailure) return error
  }
  throw new Error('expected an AuthFailure')
}

describe('createNeonAuthService', () => {
  test('signIn returns the email of the signed-in user', async () => {
    adapter.signIn.email.mockResolvedValue({ data: { user: { email: 'learner@example.com' } } })
    await expect(service.signIn('learner@example.com', 'pw')).resolves.toEqual({
      email: 'learner@example.com',
    })
  })

  test('a wrong password becomes invalid-credentials', async () => {
    adapter.signIn.email.mockResolvedValue({
      error: { status: 401, code: 'INVALID_EMAIL_OR_PASSWORD', message: 'Invalid' },
    })
    expect((await failureOf(service.signIn('a@example.com', 'pw'))).kind).toBe(
      'invalid-credentials',
    )
  })

  test('a server error becomes unavailable', async () => {
    adapter.signIn.email.mockResolvedValue({ error: { status: 503, message: 'Down' } })
    expect((await failureOf(service.signIn('a@example.com', 'pw'))).kind).toBe('unavailable')
  })

  test('a network error becomes unavailable', async () => {
    adapter.signIn.email.mockRejectedValue(new TypeError('fetch failed'))
    expect((await failureOf(service.signIn('a@example.com', 'pw'))).kind).toBe('unavailable')
  })

  test('an expired reset token becomes invalid-token', async () => {
    adapter.resetPassword.mockResolvedValue({
      error: { status: 400, code: 'INVALID_TOKEN', message: 'Invalid token' },
    })
    expect((await failureOf(service.resetPassword('t', 'new-password'))).kind).toBe('invalid-token')
  })

  test("another refusal keeps the service's message", async () => {
    adapter.signUp.email.mockResolvedValue({
      error: { status: 422, code: 'USER_ALREADY_EXISTS', message: 'User already exists.' },
    })
    const failure = await failureOf(service.signUp('a@example.com', 'a-new-pass-9'))
    expect(failure.kind).toBe('rejected')
    expect(failure.message).toBe('User already exists.')
  })

  test('sign-up sends the part before @ as the name Neon Auth requires', async () => {
    adapter.signUp.email.mockResolvedValue({ data: { user: { email: 'new@example.com' } } })
    await service.signUp('new@example.com', 'a-new-pass-9')
    expect(adapter.signUp.email).toHaveBeenCalledWith({
      email: 'new@example.com',
      password: 'a-new-pass-9',
      name: 'new',
    })
  })

  test('currentUser is null without a session', async () => {
    adapter.getSession.mockResolvedValue({ data: null })
    await expect(service.currentUser()).resolves.toBeNull()
  })

  test('getToken is the JWT in the session', async () => {
    adapter.getSession.mockResolvedValue({ data: { session: { token: 'jwt-1' } } })
    await expect(service.getToken()).resolves.toBe('jwt-1')
  })

  test('getToken is null when the SDK cannot reach Neon', async () => {
    adapter.getSession.mockRejectedValue(new TypeError('fetch failed'))
    await expect(service.getToken()).resolves.toBeNull()
  })
})
