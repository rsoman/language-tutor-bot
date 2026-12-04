import styles from './authForm.module.css'
import { MIN_PASSWORD_LENGTH } from './authMessages'

type PasswordRulesProps = {
  password: string
  again: string
}

/** The password rules from the reset board, ticked as the learner types. */
export function PasswordRules({ password, again }: PasswordRulesProps) {
  // The board's "not a commonly used password" is left out: Neon Auth has no such check that we
  // could confirm (spec 012).
  const rules = [
    {
      text: `At least ${MIN_PASSWORD_LENGTH} characters`,
      met: password.length >= MIN_PASSWORD_LENGTH,
    },
    { text: 'Both passwords match', met: password !== '' && password === again },
  ]
  return (
    <ul className={styles.rules} aria-label="Password rules">
      {rules.map((rule) => (
        <li key={rule.text} className={rule.met ? styles.ruleMet : styles.rule}>
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.5"
            aria-hidden="true"
          >
            {rule.met ? <path d="M5 12l5 5 9-10" /> : <circle cx="12" cy="12" r="8" />}
          </svg>
          {rule.text}
          {rule.met && <span className="visually-hidden"> (done)</span>}
        </li>
      ))}
    </ul>
  )
}
