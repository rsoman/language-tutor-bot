import { AuthFailure } from './authService'
import { checkLogin, checkNewPassword, maskEmail, messageFor } from './authMessages'

describe('messageFor (spec 012)', () => {
  test('wrong email or password gets one general message', () => {
    expect(messageFor(new AuthFailure('invalid-credentials', 'x'))).toBe(
      'Email or password is incorrect.',
    )
  })

  test('an unreachable service asks the learner to try again', () => {
    expect(messageFor(new AuthFailure('unavailable', 'x'))).toBe(
      "Couldn't reach the sign-in service. Try again.",
    )
  })

  test('an expired reset link says so', () => {
    expect(messageFor(new AuthFailure('invalid-token', 'x'))).toBe(
      'This reset link has expired or was already used.',
    )
  })

  test("any other refusal shows the service's own message", () => {
    expect(messageFor(new AuthFailure('rejected', 'User already exists.'))).toBe(
      'User already exists.',
    )
  })

  test('an unexpected error counts as the service being unreachable', () => {
    expect(messageFor(new Error('boom'))).toBe("Couldn't reach the sign-in service. Try again.")
  })
})

describe('maskEmail', () => {
  test('keeps the first letter and the domain', () => {
    expect(maskEmail('learner@example.com')).toBe('l•••@example.com')
  })

  test('leaves something without an @ fully masked', () => {
    expect(maskEmail('nobody')).toBe('•••')
  })
})

describe('checkLogin', () => {
  test('an empty email or password asks for both', () => {
    expect(checkLogin('', 'secret')).toBe('Enter your email and password.')
    expect(checkLogin('learner@example.com', '')).toBe('Enter your email and password.')
  })

  test('a filled form passes', () => {
    expect(checkLogin('learner@example.com', 'secret')).toBeNull()
  })
})

describe('checkNewPassword', () => {
  test('fewer than 8 characters is refused', () => {
    expect(checkNewPassword('short1', 'short1')).toBe('Use at least 8 characters.')
  })

  test('two different passwords are refused', () => {
    expect(checkNewPassword('a-new-pass-9', 'a-new-pass-8')).toBe("Passwords don't match.")
  })

  test('8 matching characters pass', () => {
    expect(checkNewPassword('12345678', '12345678')).toBeNull()
  })
})
