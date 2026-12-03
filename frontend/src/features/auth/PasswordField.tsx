import { useEffect, useId, useRef, useState } from 'react'

import styles from './authForm.module.css'

type PasswordFieldProps = {
  label: string
  value: string
  onChange: (value: string) => void
  autoComplete: 'current-password' | 'new-password'
  /** Put the cursor here on mount: the session popup does, so the learner just types (spec 012). */
  focusOnMount?: boolean
}

/** A password input with a Show or Hide button (Login board). */
export function PasswordField({
  label,
  value,
  onChange,
  autoComplete,
  focusOnMount = false,
}: PasswordFieldProps) {
  const id = useId()
  const [shown, setShown] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (focusOnMount) inputRef.current?.focus()
  }, [focusOnMount])
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <div className={styles.passwordBox}>
        <input
          ref={inputRef}
          id={id}
          className={styles.input}
          type={shown ? 'text' : 'password'}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          autoComplete={autoComplete}
        />
        <button
          type="button"
          className={styles.toggle}
          aria-label={`Show ${label.toLowerCase()}`}
          aria-pressed={shown}
          onClick={() => setShown((current) => !current)}
        >
          {shown ? 'Hide' : 'Show'}
        </button>
      </div>
    </div>
  )
}
