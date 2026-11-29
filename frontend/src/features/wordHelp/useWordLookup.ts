import { useMutation } from '@tanstack/react-query'

import { ApiError, lookupWord, type Word } from '../../api/client'

export type Lookup =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'found'; word: Word }
  | { status: 'notFound'; query: string }
  | { status: 'failed'; query: string }

/**
 * Looks up one word at a time for word help (spec 004), through TanStack Query (react.md).
 * The input is trimmed, and an empty input sends nothing. The mutation's state follows only its
 * latest call, so a slow answer for an earlier word never replaces a newer one.
 */
export function useWordLookup(languageCode: string, level: string) {
  const mutation = useMutation({
    mutationFn: (query: string) => lookupWord(languageCode, level, query),
  })

  function run(input: string) {
    const word = input.trim()
    if (word === '') return
    mutation.mutate(word)
  }

  return { lookup: toLookup(mutation), run }
}

type LookupMutation = {
  status: 'idle' | 'pending' | 'success' | 'error'
  data: Word | undefined
  error: Error | null
  variables: string | undefined
}

/** The mutation's state as the panel shows it: a 404 is "no match", any other error a failure. */
function toLookup({ status, data, error, variables }: LookupMutation): Lookup {
  const query = variables ?? ''
  if (status === 'pending') return { status: 'loading' }
  if (status === 'success' && data) return { status: 'found', word: data }
  if (status === 'error') {
    const notFound = error instanceof ApiError && error.status === 404
    return notFound ? { status: 'notFound', query } : { status: 'failed', query }
  }
  return { status: 'idle' }
}
