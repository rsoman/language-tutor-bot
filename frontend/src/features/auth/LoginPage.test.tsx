import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { fakeAuth } from '../../test/fakeAuth'
import { renderApp } from '../../test/renderApp'

// Spec 012: the login screen. The full flows are BDD scenarios in e2e/features/012-login-screens.feature.
describe('LoginPage', () => {
  test('a signed-out learner asking for a mode sees the login screen, then the mode', async () => {
    fakeAuth.signedInEmail = null
    const user = userEvent.setup()
    renderApp('/grammar')

    expect(await screen.findByRole('heading', { name: 'Log in', level: 1 })).toBeInTheDocument()
    await user.type(screen.getByRole('textbox', { name: 'Email' }), 'learner@example.com')
    await user.type(screen.getByLabelText('Password', { exact: true }), 'correct-horse-1')
    await user.click(screen.getByRole('button', { name: 'Log in' }))

    const tabs = await screen.findByRole('navigation', { name: 'Practice mode' })
    expect(within(tabs).getByRole('link', { name: 'Grammar' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  test('a wrong password keeps the learner on the form with one message', async () => {
    fakeAuth.signedInEmail = null
    const user = userEvent.setup()
    renderApp('/login')

    await user.type(await screen.findByRole('textbox', { name: 'Email' }), 'learner@example.com')
    await user.type(screen.getByLabelText('Password', { exact: true }), 'wrong-password')
    await user.click(screen.getByRole('button', { name: 'Log in' }))

    expect(await screen.findByText('Email or password is incorrect.')).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Email' })).toHaveValue('learner@example.com')
  })

  test('Show password reveals what was typed, and Hide hides it again', async () => {
    fakeAuth.signedInEmail = null
    const user = userEvent.setup()
    renderApp('/login')

    const password = await screen.findByLabelText('Password', { exact: true })
    expect(password).toHaveAttribute('type', 'password')
    const toggle = screen.getByRole('button', { name: 'Show password' })
    await user.click(toggle)
    expect(password).toHaveAttribute('type', 'text')
    expect(toggle).toHaveAttribute('aria-pressed', 'true')
    await user.click(toggle)
    expect(password).toHaveAttribute('type', 'password')
  })

  test('the login screen names no language or level (rule 7)', async () => {
    fakeAuth.signedInEmail = null
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Log in', level: 1 })
    expect(document.body).not.toHaveTextContent(/Examplish|Samplese/)
  })
})
