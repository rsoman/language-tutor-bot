// The conversation's state and the reducer that changes it. Kept free of React and fetch,
// so each change is easy to read and to test. The reducer is pure: item ids come in the
// actions, made by the provider.
import type { Feedback, TutorMessage } from '../../api/client'

export type TutorItem = { id: string; role: 'tutor'; message: TutorMessage }

export type LearnerItem = {
  id: string
  role: 'learner'
  text: string
  status: 'sending' | 'sent' | 'failed'
  feedback: Feedback[]
}

export type ChatItem = TutorItem | LearnerItem

export type ConversationState = {
  /** Which language and level this conversation is for, e.g. "xx:L1". */
  key: string | null
  status: 'idle' | 'starting' | 'failed' | 'ready'
  conversationId: string | null
  items: ChatItem[]
}

export type ConversationAction =
  | { type: 'start'; key: string }
  | {
      type: 'started'
      key: string
      conversationId: string
      openingId: string
      opening: TutorMessage
    }
  | { type: 'startFailed'; key: string }
  | { type: 'send'; key: string; itemId: string; text: string }
  | { type: 'resend'; key: string; itemId: string }
  | {
      type: 'replied'
      key: string
      conversationId: string
      itemId: string
      replyId: string
      feedback: Feedback[]
      reply: TutorMessage
    }
  | { type: 'sendFailed'; key: string; conversationId: string; itemId: string }

export const initialState: ConversationState = {
  key: null,
  status: 'idle',
  conversationId: null,
  items: [],
}

function updateLearner(
  items: ChatItem[],
  itemId: string,
  change: Partial<Omit<LearnerItem, 'id' | 'role'>>,
): ChatItem[] {
  return items.map((item) =>
    item.id === itemId && item.role === 'learner' ? { ...item, ...change } : item,
  )
}

export function conversationReducer(
  state: ConversationState,
  action: ConversationAction,
): ConversationState {
  // A starting action resets everything. Any other action for an old conversation
  // (the learner switched language while a request was in flight) is ignored.
  if (action.type === 'start') {
    return { key: action.key, status: 'starting', conversationId: null, items: [] }
  }
  if (action.key !== state.key) return state
  // The same language and level can come back as a new conversation while a reply is in
  // flight, so an answer to a turn must also belong to the current conversation id.
  if (
    (action.type === 'replied' || action.type === 'sendFailed') &&
    action.conversationId !== state.conversationId
  ) {
    return state
  }

  switch (action.type) {
    case 'started':
      return {
        ...state,
        status: 'ready',
        conversationId: action.conversationId,
        items: [{ id: action.openingId, role: 'tutor', message: action.opening }],
      }
    case 'startFailed':
      return { ...state, status: 'failed' }
    case 'send':
      return {
        ...state,
        items: [
          ...state.items,
          {
            id: action.itemId,
            role: 'learner',
            text: action.text,
            status: 'sending',
            feedback: [],
          },
        ],
      }
    case 'resend':
      return { ...state, items: updateLearner(state.items, action.itemId, { status: 'sending' }) }
    case 'replied':
      return {
        ...state,
        items: [
          ...updateLearner(state.items, action.itemId, {
            status: 'sent',
            feedback: action.feedback,
          }),
          { id: action.replyId, role: 'tutor', message: action.reply },
        ],
      }
    case 'sendFailed':
      return { ...state, items: updateLearner(state.items, action.itemId, { status: 'failed' }) }
  }
}
