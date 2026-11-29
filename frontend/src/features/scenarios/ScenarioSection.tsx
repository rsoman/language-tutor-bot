import { useId } from 'react'

import type { Scenario } from '../../api/client'
import { ScenarioCard, type CardVariant } from './ScenarioCard'
import styles from './ScenarioPage.module.css'

type ScenarioSectionProps = {
  heading: string
  note?: string
  scenarios: Scenario[]
  variant: CardVariant
  /** The target language's code, for the `lang` of each card's native title. */
  languageCode: string
  onPick: (scenario: Scenario) => void
}

/** One titled list of cards. Left out when it has no scenarios. */
export function ScenarioSection({
  heading,
  note,
  scenarios,
  variant,
  languageCode,
  onPick,
}: ScenarioSectionProps) {
  const headingId = useId()
  if (scenarios.length === 0) return null
  return (
    <section className={styles.section} aria-labelledby={headingId}>
      <h2 id={headingId} className={styles.sectionHeading}>
        {heading}
      </h2>
      {note && <p className={styles.note}>{note}</p>}
      <ul className={styles.list} data-variant={variant}>
        {scenarios.map((scenario) => (
          <li key={scenario.id}>
            <ScenarioCard
              scenario={scenario}
              variant={variant}
              languageCode={languageCode}
              onPick={onPick}
            />
          </li>
        ))}
      </ul>
    </section>
  )
}
