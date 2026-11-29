import type { GrammarTopic } from '../../api/client'

/** The progress line under a topic, built from the API's numbers (spec 006). */
export function progressLine(topic: Pick<GrammarTopic, 'times_learned' | 'best_score'>): string {
  const score = topic.best_score
  if (topic.times_learned === 0) {
    // A learner may take a test without the lesson first.
    if (!score) return 'Not started'
    return `Not learned yet · best test ${score.correct}/${score.total}`
  }
  const learned = `Learned ${topic.times_learned}×`
  if (!score) return `${learned} · no test yet`
  return `${learned} · best test ${score.correct}/${score.total}`
}
