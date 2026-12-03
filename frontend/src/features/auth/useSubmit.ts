import { useRef, useState } from 'react'

import { messageFor } from './authMessages'

/**
 * Runs one sign-in service call for a form: one request at a time, so a double click sends
 * one request (spec 012), and a failure becomes the form's message.
 */
export function useSubmit() {
  const running = useRef(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(call: () => Promise<void>) {
    if (running.current) return
    running.current = true
    setBusy(true)
    setError(null)
    try {
      await call()
    } catch (failure) {
      setError(messageFor(failure))
    } finally {
      running.current = false
      setBusy(false)
    }
  }

  return { busy, error, setError, submit }
}
