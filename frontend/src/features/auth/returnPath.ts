import type { Location } from 'react-router'

import { modes } from '../modes/modes'

/** The screen a signed-out learner first asked for, kept by RequireAuth (spec 012). */
export type ReturnState = { from?: string } | null

export function returnPathFrom(location: Location): string {
  const from = (location.state as ReturnState)?.from
  // Only a path on this site: "//host" would leave it, for example as Google's callback.
  if (typeof from !== 'string' || !from.startsWith('/') || from.startsWith('//')) {
    return modes[0].path
  }
  return from
}

/** A full address, which Google needs to send the learner back to. */
export function fullAddress(path: string): string {
  const address = new URL(path, window.location.origin)
  // A second guard: browsers read a backslash as a slash, so a path like "/\\host" can still
  // point to another site. Check where the address really points.
  if (address.origin !== window.location.origin) {
    return new URL(modes[0].path, window.location.origin).toString()
  }
  return address.toString()
}
