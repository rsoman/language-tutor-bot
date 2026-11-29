import type { Language, Scenario } from '../../api/client'

type Level = Language['levels'][number]

export type ScenarioGroups = {
  recommended: Scenario[]
  atLevel: Scenario[]
  stretch: Scenario[]
  /** The next level up, by rank, or null at the highest level. */
  stretchLevel: string | null
  doneCount: number
}

/** The language's next level up from this one by rank (spec 002), or null at the top. */
function nextLevelUp(level: string, levels: Level[]): string | null {
  const current = levels.find((candidate) => candidate.code === level)
  if (!current) return null
  const higher = levels.filter((candidate) => candidate.rank > current.rank)
  const sorted = [...higher].sort((first, second) => first.rank - second.rank)
  return sorted[0]?.code ?? null
}

/**
 * Splits the flat list from the API into the page's sections. "Stretch" is only the next level
 * up (spec 005), so scenarios at any other level are dropped, and a lower level is never
 * called a stretch even if the server sends one.
 */
export function groupScenarios(
  scenarios: Scenario[],
  level: string,
  levels: Level[],
): ScenarioGroups {
  const stretchLevel = nextLevelUp(level, levels)
  const atLevel = scenarios.filter((scenario) => scenario.level === level)
  const stretch = scenarios.filter((scenario) => scenario.level === stretchLevel)
  return {
    recommended: atLevel.filter((scenario) => scenario.recommended),
    atLevel,
    stretch,
    stretchLevel,
    doneCount: atLevel.filter((scenario) => scenario.done).length,
  }
}
