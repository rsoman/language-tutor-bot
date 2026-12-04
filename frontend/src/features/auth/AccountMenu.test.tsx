import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { renderApp } from '../../test/renderApp'

describe('AccountMenu (spec 012)', () => {
  test('shows the signed-in email and a Log out item', async () => {
    const user = userEvent.setup()
    renderApp('/conversation')
    await user.click(await screen.findByRole('button', { name: 'Account' }))
    const menu = screen.getByRole('menu')
    expect(within(menu).getByText('learner@example.com')).toBeInTheDocument()
    expect(within(menu).getByRole('menuitem', { name: 'Log out' })).toHaveFocus()
  })

  test('Escape closes the menu and returns focus to the Account button', async () => {
    const user = userEvent.setup()
    renderApp('/conversation')
    const button = await screen.findByRole('button', { name: 'Account' })
    await user.click(button)
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    expect(button).toHaveFocus()
    expect(button).toHaveAttribute('aria-expanded', 'false')
  })
})
