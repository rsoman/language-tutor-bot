import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { useAuth } from './AuthContext'
import styles from './authForm.module.css'
import { AuthLayout } from './AuthLayout'
import { maskEmail } from './authMessages'
import { EmailField } from './EmailField'
import { FormError } from './FormError'
import { fullAddress } from './returnPath'
import { useSubmit } from './useSubmit'

/** /forgot-password (spec 012, ForgotPassword board): ask for a reset link by email. */
export function ForgotPasswordPage() {
  const { service } = useAuth()
  const [email, setEmail] = useState('')
  const [sentTo, setSentTo] = useState<string | null>(null)
  const { busy, error, setError, submit } = useSubmit()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const trimmedEmail = email.trim()
    if (trimmedEmail === '') {
      setError('Enter your email.')
      return
    }
    void submit(async () => {
      await service.requestPasswordReset(trimmedEmail, fullAddress('/reset-password'))
      setSentTo(trimmedEmail)
    })
  }

  if (sentTo) {
    // The same words whether or not the email has an account, so nobody learns which.
    return (
      <AuthLayout title="Check your email">
        <p className={styles.notice}>
          {`If an account exists for ${maskEmail(sentTo)}, we've sent a link to reset your password. It expires in 1 hour.`}
        </p>
        <p className={styles.footer}>
          <Link to="/login" className={styles.link}>
            Back to log in
          </Link>
        </p>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout
      title="Forgot password?"
      subtitle="Enter your email and we'll send you a link to set a new password."
    >
      <form className={styles.form} noValidate onSubmit={handleSubmit}>
        <EmailField value={email} onChange={setEmail} />
        <FormError message={error} />
        <button type="submit" className={styles.primary} disabled={busy}>
          {busy ? 'Sending…' : 'Send reset link'}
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
