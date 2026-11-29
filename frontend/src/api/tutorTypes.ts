// Hand-written Zod schemas for the tutor's output (spec 003) and word lookups (spec 004), the one exception to "API schemas
// are generated" (root CLAUDE.md, react.md). The owner writes these backend models by hand,
// together with the tutor logic, so they are not in the OpenAPI schema yet. This file mirrors
// the contracts in specs/003-conversation-chat.md and specs/004-word-help.md, and the client parses responses with it so a
// wrong shape is a failed request (react.md). When the owner's models land, delete this file
// and use the generated schemas like the others (`pnpm gen:api` shows any drift as type errors).
import { z } from 'zod'

/** Something the tutor says, in the target language, with an optional translation. */
export const TutorMessageSchema = z.object({
  text: z.string(),
  translation: z.string().nullable(),
})

/** A piece of the corrected sentence. Changed pieces are shown in bold (D0001). */
export const SegmentSchema = z.object({
  text: z.string(),
  changed: z.boolean(),
})

/** One feedback card on a learner message (D0001, D0002). Which fields are set depends on kind. */
export const FeedbackSchema = z.object({
  /** Unique among the cards of one turn, so each card has a stable React key. */
  id: z.string(),
  kind: z.enum(['grammar_error', 'new_word', 'known_word', 'unclear_word']),
  original: z.string().nullable(),
  replacement: z.string().nullable(),
  explanation: z.string().nullable(),
  corrected_sentence: z.array(SegmentSchema).nullable(),
})

/** POST /conversations answers with this. */
export const ConversationSchema = z.object({
  id: z.uuid(),
  opening: TutorMessageSchema,
})

/** POST /conversations/{id}/turns answers with this. */
export const TurnSchema = z.object({
  feedback: z.array(FeedbackSchema),
  reply: TutorMessageSchema,
})

/** One grammatical feature the language's profile declares, e.g. a plural (D0003). */
export const WordFeatureSchema = z.object({
  name: z.string(),
  value: z.string(),
})

/** GET /words/lookup answers with this: the best match, in the target language. */
export const WordSchema = z.object({
  headword: z.string(),
  part_of_speech: z.string(),
  features: z.array(WordFeatureSchema),
  // An example sentence in the target language, with its translation.
  example: TutorMessageSchema.nullable(),
})

export type TutorMessage = z.infer<typeof TutorMessageSchema>
export type Segment = z.infer<typeof SegmentSchema>
export type Feedback = z.infer<typeof FeedbackSchema>
export type Conversation = z.infer<typeof ConversationSchema>
export type Turn = z.infer<typeof TurnSchema>
export type WordFeature = z.infer<typeof WordFeatureSchema>
export type Word = z.infer<typeof WordSchema>
