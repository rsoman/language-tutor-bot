import type { Location } from 'react-router'

import { fullAddress, returnPathFrom } from './returnPath'

function locationWith(state: unknown): Location {
  return { pathname: '/login', search: '', hash: '', state, key: 'k' }
}

describe('returnPathFrom (spec 012)', () => {
  test('returns the screen the learner first asked for', () => {
    expect(returnPathFrom(locationWith({ from: '/grammar?x=1' }))).toBe('/grammar?x=1')
  })

  test('falls back to the first mode without one', () => {
    expect(returnPathFrom(locationWith(null))).toBe('/conversation')
  })

  test('never returns an address on another site', () => {
    expect(returnPathFrom(locationWith({ from: '//evil.example/x' }))).toBe('/conversation')
    expect(returnPathFrom(locationWith({ from: 'https://evil.example/' }))).toBe('/conversation')
  })
})

describe('fullAddress', () => {
  test('makes a path on this site a full address', () => {
    expect(fullAddress('/grammar')).toBe(`${window.location.origin}/grammar`)
  })

  test('never points to another site', () => {
    expect(fullAddress('/\\evil.example/x')).toBe(`${window.location.origin}/conversation`)
  })
})
