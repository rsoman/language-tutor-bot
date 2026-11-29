import { SCENE_ONE, SCENE_THREE, SCENE_TWO } from '../../test/fakeScenarios'
import { groupScenarios } from './groupScenarios'

const LEVELS = [
  { code: 'L1', rank: 1 },
  { code: 'L2', rank: 2 },
  { code: 'L3', rank: 3 },
]

describe('groupScenarios', () => {
  test('only the next level up is a stretch', () => {
    const atThree = { ...SCENE_THREE, id: 's-4', title: 'Scene four', level: 'L3' }
    const groups = groupScenarios([SCENE_ONE, SCENE_THREE, atThree], 'L1', LEVELS)
    expect(groups.stretch.map((scenario) => scenario.title)).toEqual(['Scene three'])
    expect(groups.stretchLevel).toBe('L2')
  })

  test('a lower level is never a stretch', () => {
    const groups = groupScenarios([SCENE_ONE, SCENE_THREE], 'L2', LEVELS)
    expect(groups.atLevel.map((scenario) => scenario.title)).toEqual(['Scene three'])
    expect(groups.stretch).toEqual([])
  })

  test('the highest level has no stretch', () => {
    const atThree = { ...SCENE_THREE, level: 'L3' }
    const groups = groupScenarios([SCENE_THREE, atThree], 'L3', LEVELS)
    expect(groups.stretch).toEqual([])
  })

  test('counts the done scenarios at the level', () => {
    const groups = groupScenarios([SCENE_ONE, SCENE_TWO, SCENE_THREE], 'L1', LEVELS)
    expect(groups.doneCount).toBe(1)
    expect(groups.recommended.map((scenario) => scenario.title)).toEqual(['Scene one'])
  })
})
