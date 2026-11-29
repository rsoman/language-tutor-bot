import { useEffect } from 'react'

import { appName } from '../../config'
import { LanguagePrompt } from '../language/LanguagePrompt'
import { useLanguageChoice } from '../language/LanguageChoiceContext'
import { ScenarioChooser } from './ScenarioChooser'
import styles from './ScenarioPage.module.css'

/** "Choose a scenario": the page behind the scenario chip (spec 005). */
export function ScenarioPage() {
  const { choice } = useLanguageChoice()

  useEffect(() => {
    document.title = `Choose a scenario · ${appName}`
  }, [])

  if (!choice) {
    return (
      <section className={styles.panel} aria-labelledby="scenario-heading">
        <h1 id="scenario-heading" className={styles.heading}>
          Choose a scenario
        </h1>
        <LanguagePrompt />
      </section>
    )
  }
  return <ScenarioChooser language={choice.language} level={choice.level} />
}
