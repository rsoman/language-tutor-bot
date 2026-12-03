import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'

import { conversationId } from '../../test/conversationIds'
import { fakeAuth } from '../../test/fakeAuth'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'
import { saveChoice } from '../language/languageStorage'

/** The conversation start answers 401 until the learner has a fresh token. */
function expireSession() {
  server.use(
    http.post('*/api/conversations', ({ request }) => {
      if (request.headers.get('Authorization') !== 'Bearer fresh-token') {
        return HttpResponse.json({ detail: 'Not signed in' }, { status: 401 })
      }
      return HttpResponse.json(
        { id: conversationId(1), opening: { text: 'Fake opening', translation: null } },
        { status: 201 },
      )
    }),
  )
  fakeAuth.token = 'old-token'
}

function popup() {
  return screen.findByRole('dialog', { name: 'Your session has ended' })
}

describe('SessionExpiredDialog (spec 012)', () => {
  beforeEach(() => saveChoice({ code: 'xx', level: 'L1', levels: { xx: 'L1' } }))

  test('a 401 opens the popup with the email filled in', async () => {
    expireSession()
    renderApp('/conversation')
    const dialog = await popup()
    expect(within(dialog).getByRole('textbox', { name: 'Email' })).toHaveValue(
      'learner@example.com',
    )
    const password = within(dialog).getByLabelText('Password', { exact: true })
    await waitFor(() => expect(password).toHaveFocus())
  })

  test('Escape does not close it', async () => {
    expireSession()
    const user = userEvent.setup()
    renderApp('/conversation')
    await popup()
    await user.keyboard('{Escape}')
    expect(screen.getByRole('dialog', { name: 'Your session has ended' })).toBeInTheDocument()
  })

  test('the screen behind is inert while it is open', async () => {
    expireSession()
    renderApp('/conversation')
    await popup()
    expect(screen.queryByRole('navigation', { name: 'Practice mode' })).not.toBeInTheDocument()
  })

  test('logging in again as the same learner closes it and sends the request again', async () => {
    expireSession()
    const user = userEvent.setup()
    renderApp('/conversation')
    const dialog = await popup()

    fakeAuth.token = 'fresh-token'
    await user.type(within(dialog).getByLabelText('Password', { exact: true }), 'correct-horse-1')
    await user.click(within(dialog).getByRole('button', { name: 'Log in' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(await screen.findByText('Fake opening')).toBeInTheDocument()
  })

  test('a wrong password keeps it open with the general message', async () => {
    expireSession()
    const user = userEvent.setup()
    renderApp('/conversation')
    const dialog = await popup()

    await user.type(within(dialog).getByLabelText('Password', { exact: true }), 'wrong-password')
    await user.click(within(dialog).getByRole('button', { name: 'Log in' }))

    expect(await within(dialog).findByText('Email or password is incorrect.')).toBeInTheDocument()
  })
})
