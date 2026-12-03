import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { fakeAuth } from '../../test/fakeAuth'
import { renderApp } from '../../test/renderApp'

async function fillSignup(email: string, password: string, again: string) {
  const user = userEvent.setup()
  await user.type(await screen.findByRole('textbox', { name: 'Email' }), email)
  await user.type(screen.getByLabelText('Password', { exact: true }), password)
  await user.type(screen.getByLabelText('Re-enter password', { exact: true }), again)
  await user.click(screen.getByRole('button', { name: 'Create account' }))
}

// Spec 012: sign-up. The full flows are BDD scenarios in e2e/features/012-login-screens.feature.
describe('SignupPage', () => {
  beforeEach(() => {
    fakeAuth.signedInEmail = null
  })

  test('creating an account signs the learner in', async () => {
    renderApp('/signup')
    await fillSignup('new@example.com', 'a-new-pass-9', 'a-new-pass-9')
    const tabs = await screen.findByRole('navigation', { name: 'Practice mode' })
    expect(within(tabs).getByRole('link', { name: 'Conversation' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  test('passwords that do not match are not sent', async () => {
    renderApp('/signup')
    await fillSignup('new@example.com', 'a-new-pass-9', 'a-new-pass-8')
    expect(await screen.findByText("Passwords don't match.")).toBeInTheDocument()
    expect(fakeAuth.signUpRequests).toBe(0)
  })

  test('a password shorter than 8 characters is not sent', async () => {
    renderApp('/signup')
    await fillSignup('new@example.com', 'short1', 'short1')
    expect(await screen.findByText('Use at least 8 characters.')).toBeInTheDocument()
    expect(fakeAuth.signUpRequests).toBe(0)
  })

  test("an email with an account shows the service's message", async () => {
    renderApp('/signup')
    await fillSignup('learner@example.com', 'a-new-pass-9', 'a-new-pass-9')
    expect(await screen.findByText('User already exists.')).toBeInTheDocument()
  })

  test('the password rules are ticked as the learner types', async () => {
    const user = userEvent.setup()
    renderApp('/signup')
    const rules = await screen.findByRole('list', { name: 'Password rules' })
    expect(within(rules).queryByText('(done)', { exact: false })).not.toBeInTheDocument()
    await user.type(screen.getByLabelText('Password', { exact: true }), '12345678')
    await user.type(screen.getByLabelText('Re-enter password', { exact: true }), '12345678')
    expect(within(rules).getAllByText('(done)', { exact: false })).toHaveLength(2)
  })

  test('a Google sign-in that cannot start says the service is unreachable', async () => {
    const user = userEvent.setup()
    renderApp('/signup')
    await user.click(await screen.findByRole('button', { name: 'Continue with Google' }))
    expect(
      await screen.findByText("Couldn't reach the sign-in service. Try again."),
    ).toBeInTheDocument()
  })
})
