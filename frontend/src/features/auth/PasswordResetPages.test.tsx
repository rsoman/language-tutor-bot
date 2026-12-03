import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { fakeAuth, VALID_RESET_TOKEN } from '../../test/fakeAuth'
import { renderApp } from '../../test/renderApp'

async function setNewPassword(password: string, again = password) {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('New password', { exact: true }), password)
  await user.type(screen.getByLabelText('Re-enter new password', { exact: true }), again)
  await user.click(screen.getByRole('button', { name: 'Save new password' }))
}

// Spec 012: asking for a reset link, and the page the link opens.
describe('ForgotPasswordPage', () => {
  beforeEach(() => {
    fakeAuth.signedInEmail = null
  })

  test('says a link was sent, with the email masked', async () => {
    const user = userEvent.setup()
    renderApp('/forgot-password')
    await user.type(await screen.findByRole('textbox', { name: 'Email' }), ' learner@example.com ')
    await user.click(screen.getByRole('button', { name: 'Send reset link' }))
    expect(
      await screen.findByText(
        "If an account exists for l•••@example.com, we've sent a link to reset your password. It expires in 1 hour.",
      ),
    ).toBeInTheDocument()
  })

  test('an empty email sends nothing', async () => {
    const user = userEvent.setup()
    renderApp('/forgot-password')
    await user.click(await screen.findByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByText('Enter your email.')).toBeInTheDocument()
  })
})

describe('ResetPasswordPage', () => {
  beforeEach(() => {
    fakeAuth.signedInEmail = null
  })

  test('a valid link saves the password and goes to the login screen', async () => {
    renderApp(`/reset-password?token=${VALID_RESET_TOKEN}`)
    await setNewPassword('brand-new-pass-7')
    expect(await screen.findByRole('heading', { name: 'Log in', level: 1 })).toBeInTheDocument()
    expect(screen.getByText('Your new password is saved. Log in with it.')).toBeInTheDocument()
    expect(fakeAuth.accounts['learner@example.com']).toBe('brand-new-pass-7')
  })

  test('an expired link asks for a new one', async () => {
    renderApp('/reset-password?token=expired-token')
    await setNewPassword('brand-new-pass-7')
    expect(
      await screen.findByText('This reset link has expired or was already used.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ask for a new link' })).toHaveAttribute(
      'href',
      '/forgot-password',
    )
  })

  test('a link that Neon Auth marked as bad is refused without a request', async () => {
    renderApp('/reset-password?error=INVALID_TOKEN')
    await setNewPassword('brand-new-pass-7')
    expect(
      await screen.findByText('This reset link has expired or was already used.'),
    ).toBeInTheDocument()
  })

  test('passwords that do not match are not sent', async () => {
    renderApp(`/reset-password?token=${VALID_RESET_TOKEN}`)
    await setNewPassword('brand-new-pass-7', 'brand-new-pass-8')
    expect(await screen.findByText("Passwords don't match.")).toBeInTheDocument()
    expect(fakeAuth.accounts['learner@example.com']).toBe('correct-horse-1')
  })
})
