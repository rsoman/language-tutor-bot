// Conversation ids are UUIDs (spec 003). Tests number their conversations, so this builds a
// valid UUID (version 4, RFC 9562 variant) that ends in that number.
export function conversationId(number: number): string {
  return `00000000-0000-4000-8000-${String(number).padStart(12, '0')}`
}
