import { useRef, useState } from 'react'

import { ApiError, lookupWord, type Word } from '../../api/client'

export type Lookup =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'found'; word: Word }
  | { status: 'notFound'; query: string }
  | { status: 'failed'; query: string }

/**
 * Looks up one word at a time for word help (spec 004). The input is trimmed, and an empty
 * input sends nothing. A slow answer for an earlier word never replaces a newer one.
 */
export function useWordLookup(languageCode: string, level: string) {
  const [lookup, setLookup] = useState<Lookup>({ status: 'idle' })
  // Counts lookups, so a slow answer for an earlier word cannot replace the newest one.
  const latestLookup = useRef(0)

  async function run(input: string) {
    const word = input.trim()
    if (word === '') return
    latestLookup.current += 1
    const request = latestLookup.current
    setLookup({ status: 'loading' })
    try {
      const found = await lookupWord(languageCode, level, word)
      if (request === latestLookup.current) setLookup({ status: 'found', word: found })
    } catch (error) {
      if (request !== latestLookup.current) return
      const notFound = error instanceof ApiError && error.status === 404
      setLookup(notFound ? { status: 'notFound', query: word } : { status: 'failed', query: word })
    }
  }

  return { lookup, run }
}
