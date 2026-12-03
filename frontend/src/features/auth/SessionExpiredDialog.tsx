import { useEffect, useId, useRef } from 'react'

import { keepFocusInside } from '../../components/focusTrap'
import type { AuthService, AuthUser } from './authService'
import { LoginForm } from './LoginForm'
import styles from './SessionExpiredDialog.module.css'

type SessionExpiredDialogProps = {
  service: AuthService
  /** The learner who was signed in, filled in for them. */
  email: string
  onLoggedIn: (user: AuthUser) => void
}

/**
 * The sign-in popup shown over the current screen when the session ends (spec 012).
 * It has no close button and Escape does nothing: the screen behind cannot work signed out.
 */
export function SessionExpiredDialog({ service, email, onLoggedIn }: SessionExpiredDialogProps) {
  const titleId = useId()
  const dialogRef = useRef<HTMLDivElement>(null)

  // Tab and Shift+Tab stay inside, as in the language picker. Escape is swallowed so nothing
  // behind (such as the word help panel) reacts to it.
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        event.preventDefault()
        event.stopImmediatePropagation()
      }
      if (event.key === 'Tab' && dialogRef.current) keepFocusInside(dialogRef.current, event)
    }
    document.addEventListener('keydown', onKeyDown, { capture: true })
    return () => document.removeEventListener('keydown', onKeyDown, { capture: true })
  }, [])

  return (
    <div className={styles.backdrop}>
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={styles.dialog}
      >
        <h2 id={titleId} className={styles.title}>
          Your session has ended
        </h2>
        <p className={styles.text}>Log in again to carry on where you left off.</p>
        <LoginForm
          service={service}
          initialEmail={email}
          googleReturnTo={window.location.href}
          onLoggedIn={onLoggedIn}
          inPopup
        />
      </div>
    </div>
  )
}
