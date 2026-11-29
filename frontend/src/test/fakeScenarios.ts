// Made-up scenarios for component and axe tests: one recommended, one done, one a level up,
// so every card style shows. The BDD steps keep their own set, named in spec 005.
import type { Scenario } from '../api/client'

export const SCENE_ONE: Scenario = {
  id: 's-1',
  title: 'Scene one',
  native_title: 'Scene one native',
  topics: 'Topic one',
  level: 'L1',
  recommended: true,
  done: false,
  last_result: null,
}

export const SCENE_TWO: Scenario = {
  id: 's-2',
  title: 'Scene two',
  native_title: 'Scene two native',
  topics: 'Topic two',
  level: 'L1',
  recommended: false,
  done: true,
  last_result: 'Last time: 1 correction',
}

export const SCENE_THREE: Scenario = {
  id: 's-3',
  title: 'Scene three',
  native_title: 'Scene three native',
  topics: 'Topic three',
  level: 'L2',
  recommended: false,
  done: false,
  last_result: null,
}
