import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'

import { useAuth } from './AuthContext'
import styles from './authForm.module.css'
import { AuthLayout } from './AuthLayout'
import { checkNewPassword } from './authMessages'
import { FormError } from './FormError'
import { PasswordField } from './PasswordField'
import { PasswordRules } from './PasswordRules'
import { useSubmit } from './useSubmit'

const EXPIRED = 'This reset link has expired or was already used.'

/**
 * /reset-password, the page the emailed link opens (spec 012). Neon Auth adds ?token=..., or
 * ?error=INVALID_TOKEN when the link is no good.
 */
export function ResetPasswordPage() {
  const { service } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const linkBroken = token === null || searchParams.has('error')
  const [password, setPassword] = useState('')
  const [again, setAgain] = useState('')
  const { busy, error, setError, submit } = useSubmit()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const problem = checkNewPassword(password, again)
    if (problem) {
      setError(problem)
      return
    }
    if (linkBroken) {
      setError(EXPIRED)
      return
    }
    void submit(async () => {
      await service.resetPassword(token, password)
      const notice = 'Your new password is saved. Log in with it.'
      void navigate('/login', { replace: true, state: { notice } })
    })
  }

  const showNewLink = error === EXPIRED

  return (
    <AuthLayout title="Set a new password">
      <form className={styles.form} noValidate onSubmit={handleSubmit}>
        <PasswordField
          label="New password"
          value={password}
          onChange={setPassword}
          autoComplete="new-password"
        />
        <PasswordField
          label="Re-enter new password"
          value={again}
          onChange={setAgain}
          autoComplete="new-password"
        />
        <PasswordRules password={password} again={again} />
        <FormError message={error} />
        {showNewLink && (
          <p className={styles.footer}>
            <Link to="/forgot-password" className={styles.link}>
              Ask for a new link
            </Link>
          </p>
        )}
        <button type="submit" className={styles.primary} disabled={busy}>
          {busy ? 'Saving…' : 'Save new password'}
        </button>
      </form>
      <p className={styles.footer}>
        <Link to="/login" className={styles.link}>
          Back to log in
        </Link>
      </p>
    </AuthLayout>
  )
}
