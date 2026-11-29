import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'

import { saveChoice } from '../language/languageStorage'
import { SCENE_ONE, SCENE_THREE, SCENE_TWO } from '../../test/fakeScenarios'
import { renderApp } from '../../test/renderApp'
import { server } from '../../test/server'

function openScenarioPage() {
  saveChoice({ code: 'xx', level: 'L1', levels: { xx: 'L1' } })
  return renderApp('/conversation/scenarios')
}

function offerScenarios(scenarios: unknown[]) {
  server.use(http.get('*/api/scenarios', () => HttpResponse.json(scenarios)))
}

/** Changes the level through the language picker in the header. */
async function changeLevel(user: ReturnType<typeof userEvent.setup>, level: string) {
  await user.click(screen.getByRole('button', { name: /Examplish/ }))
  await user.click(screen.getByRole('radio', { name: level }))
  await user.click(screen.getByRole('button', { name: 'Done' }))
}

describe('ScenarioPage', () => {
  test('says it is loading', async () => {
    server.use(
      http.get('*/api/scenarios', async () => {
        await delay('infinite')
        return HttpResponse.json([])
      }),
    )
    openScenarioPage()
    expect(await screen.findByText('Loading scenarios…')).toBeInTheDocument()
  })

  test('a failed load offers Try again', async () => {
    server.use(http.get('*/api/scenarios', () => new HttpResponse(null, { status: 500 })))
    openScenarioPage()
    expect(await screen.findByText("Couldn't load scenarios.")).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })

  test('leaves out the stretch section when every scenario is at the learner level', async () => {
    openScenarioPage()
    expect(await screen.findByRole('region', { name: 'All L1 scenarios' })).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: /^Stretch/ })).not.toBeInTheDocument()
  })

  test("a card's target-language title carries the language code", async () => {
    openScenarioPage()
    const region = await screen.findByRole('region', { name: 'All L1 scenarios' })
    expect(within(region).getByText('Scene one native')).toHaveAttribute('lang', 'xx')
  })

  test('a done card offers Practise again, a card not done shows its topics', async () => {
    offerScenarios([SCENE_ONE, SCENE_TWO])
    openScenarioPage()
    const region = await screen.findByRole('region', { name: 'All L1 scenarios' })
    const done = within(region).getByRole('button', { name: /^Scene two/ })
    const notDone = within(region).getByRole('button', { name: /^Scene one/ })
    expect(done).toHaveTextContent('Practise again')
    expect(done).not.toHaveTextContent('Topic two')
    expect(notDone).toHaveTextContent('Topic one')
    expect(notDone).not.toHaveTextContent('Practise again')
  })

  test('the stretch section carries its note', async () => {
    offerScenarios([SCENE_ONE, SCENE_THREE])
    openScenarioPage()
    const region = await screen.findByRole('region', { name: 'Stretch · L2' })
    expect(
      within(region).getByText(
        'A step up. The tutor keeps its replies simple and gives more hints.',
      ),
    ).toBeInTheDocument()
  })

  test('with no scenarios at the level it says so and hides the count', async () => {
    offerScenarios([SCENE_THREE])
    openScenarioPage()
    expect(await screen.findByText('No scenarios for L1 yet.')).toBeInTheDocument()
    expect(screen.queryByText(/L1 scenarios done$/)).not.toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Stretch · L2' })).toBeInTheDocument()
  })

  test('"Back to conversation" goes to the conversation', async () => {
    const user = userEvent.setup()
    openScenarioPage()
    await user.click(await screen.findByRole('link', { name: 'Back to conversation' }))
    expect(await screen.findByRole('textbox', { name: 'Message' })).toBeInTheDocument()
  })

  test('the scenario is cleared when the level changes', async () => {
    const user = userEvent.setup()
    openScenarioPage()
    const region = await screen.findByRole('region', { name: 'All L1 scenarios' })
    await user.click(within(region).getByRole('button', { name: /^Scene one/ }))
    expect(
      await screen.findByRole('link', { name: 'Scenario: Scene one · Change' }),
    ).toBeInTheDocument()

    await changeLevel(user, 'L2')
    expect(
      await screen.findByRole('link', { name: 'Free conversation · Choose a scenario' }),
    ).toBeInTheDocument()
  })

  test('a level change made in another mode clears the scenario too', async () => {
    const user = userEvent.setup()
    openScenarioPage()
    const region = await screen.findByRole('region', { name: 'All L1 scenarios' })
    await user.click(within(region).getByRole('button', { name: /^Scene one/ }))
    await screen.findByRole('link', { name: 'Scenario: Scene one · Change' })

    await user.click(screen.getByRole('link', { name: 'Grammar' }))
    await changeLevel(user, 'L2')
    await changeLevel(user, 'L1')
    await user.click(screen.getByRole('link', { name: 'Conversation' }))
    expect(
      await screen.findByRole('link', { name: 'Free conversation · Choose a scenario' }),
    ).toBeInTheDocument()
  })
})
