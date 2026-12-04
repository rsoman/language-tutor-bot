import { useId } from 'react'

import styles from './authForm.module.css'

type EmailFieldProps = {
  value: string
  onChange: (value: string) => void
}

/** The email input shared by every sign-in form. Email only (spec 012). */
export function EmailField({ value, onChange }: EmailFieldProps) {
  const id = useId()
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        Email
      </label>
      <input
        id={id}
        className={styles.input}
        type="email"
        autoComplete="username"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  )
}
