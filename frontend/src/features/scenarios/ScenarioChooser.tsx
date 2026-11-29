import { Link, useNavigate } from 'react-router'

import type { Language, Scenario } from '../../api/client'
import { useConversation } from '../conversation/ConversationContext'
import { groupScenarios } from './groupScenarios'
import { conversationPath } from './paths'
import styles from './ScenarioPage.module.css'
import { ScenarioSection } from './ScenarioSection'
import { useScenarios } from './useScenarios'

type ScenarioChooserProps = { language: Language; level: string }

/** The scenario page once a language is chosen: the sections of cards to pick from. */
export function ScenarioChooser({ language, level }: ScenarioChooserProps) {
  const scenarios = useScenarios(language.code, level)
  const { chooseScenario } = useConversation()
  const navigate = useNavigate()

  function pick(scenario: Scenario | null) {
    chooseScenario(language.code, level, scenario)
    void navigate(conversationPath)
  }

  const groups = scenarios.data ? groupScenarios(scenarios.data, level, language.levels) : null
  const hasLevelScenarios = groups !== null && groups.atLevel.length > 0

  return (
    <section className={styles.page} aria-labelledby="scenario-heading">
      <div className={styles.topBar}>
        <Link to={conversationPath} className={styles.back}>
          <span aria-hidden="true" className={styles.arrow}>
            ←
          </span>
          Back to conversation
        </Link>
        <button type="button" className={styles.free} onClick={() => pick(null)}>
          Free conversation
        </button>
      </div>

      <div className={styles.titleRow}>
        <h1 id="scenario-heading" className={styles.heading}>
          Choose a scenario
        </h1>
        {groups && hasLevelScenarios && (
          <p className={styles.progress}>
            {`${groups.doneCount} of ${groups.atLevel.length} ${level} scenarios done`}
          </p>
        )}
      </div>

      {scenarios.isPending && <p className={styles.status}>Loading scenarios…</p>}
      {scenarios.isError && (
        <div className={styles.status}>
          <p>Couldn't load scenarios.</p>
          <button type="button" className={styles.retry} onClick={() => void scenarios.refetch()}>
            Try again
          </button>
        </div>
      )}

      {groups && !hasLevelScenarios && (
        <p className={styles.status}>{`No scenarios for ${level} yet.`}</p>
      )}
      {groups && (
        <>
          <ScenarioSection
            heading="Recommended next"
            scenarios={groups.recommended}
            variant="recommended"
            languageCode={language.code}
            onPick={pick}
          />
          <ScenarioSection
            heading={`All ${level} scenarios`}
            scenarios={groups.atLevel}
            variant="level"
            languageCode={language.code}
            onPick={pick}
          />
          {/* Spec 005: the stretch level name comes from the scenarios, not the level system. */}
          {groups.stretch[0] && (
            <ScenarioSection
              heading={`Stretch · ${groups.stretch[0].level}`}
              note="A step up. The tutor keeps its replies simple and gives more hints."
              scenarios={groups.stretch}
              variant="stretch"
              languageCode={language.code}
              onPick={pick}
            />
          )}
        </>
      )}
    </section>
  )
}
