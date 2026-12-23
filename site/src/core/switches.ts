// What the public page does live. A part is switched on here once it is tested live (ADR 0005);
// `?ask` switches all of them on, for testing, and asks the chatbot even for the stops' questions.
import type { Words } from "./words";

export interface Switches {
  // Typing a question of one's own. The stops and Replay keep their saved answers.
  readonly chat: boolean;
  // The refund at Alpine, with the order agent.
  readonly agent: boolean;
  // Today's numbers and other visitors' lights.
  readonly live: boolean;
  // Every answer from the chatbot, none saved.
  readonly testing: boolean;
}

// All three were tested live on 22 Dec 2026, the refund in English and Georgian.
export const PUBLIC: Omit<Switches, "testing"> = { chat: true, agent: true, live: true };

export function switchesFor(search: string): Switches {
  const testing = new URLSearchParams(search).has("ask");
  return testing ? { chat: true, agent: true, live: true, testing } : { ...PUBLIC, testing };
}

// The intro says which answers are saved and which are live.
export function underFor(
  switches: Switches,
  words: Pick<Words, "under" | "underSaved" | "underTyping" | "underRefund">,
): string {
  if (switches.testing) {
    return words.under;
  }
  if (switches.chat) {
    return switches.agent ? words.underRefund : words.underTyping;
  }
  return words.underSaved;
}
