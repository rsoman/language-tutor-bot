import { useEffect, type ReactNode } from 'react'

import { Logo } from '../../components/Logo'
import { appName } from '../../config'
import styles from './AuthLayout.module.css'

type AuthLayoutProps = {
  title: string
  subtitle?: string
  children: ReactNode
}

/**
 * The frame of the sign-in screens (Login board). Desktop: a side panel and the form.
 * Tablet and phone: a centred card with the logo above the form, no panel (spec 012, D0004).
 * The panel names no language or level (rule 7).
 */
export function AuthLayout({ title, subtitle, children }: AuthLayoutProps) {
  useEffect(() => {
    document.title = `${title} · ${appName}`
  }, [title])

  return (
    <div className={styles.page}>
      <aside className={styles.panel}>
        <span className={styles.panelBrand}>
          <Logo size={48} />
          <span className={styles.panelName}>{appName}</span>
        </span>
        <p className={styles.tagline}>Speak a new language, one conversation at a time.</p>
        <p className={styles.panelText}>
          Practise real conversations, learn grammar topic by topic, and build your vocabulary.
        </p>
      </aside>
      <main className={styles.main}>
        <div className={styles.card}>
          <span className={styles.cardBrand}>
            <Logo size={36} />
            <span className={styles.cardName}>{appName}</span>
          </span>
          <h1 className={styles.title}>{title}</h1>
          {subtitle && <p className={styles.subtitle}>{subtitle}</p>}
          {children}
        </div>
      </main>
    </div>
  )
}
