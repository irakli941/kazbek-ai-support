// The talk with the order agent and the refund it asks for, and what the page shows of it.

import type { Lang } from "./answer";
import type { DeskWords } from "./desk-words";
import { langOf } from "./stops";

export interface Refund {
  readonly id: number;
  readonly order: string;
  readonly amount: string;
  readonly why: "cancelled" | "returned";
  readonly status: "waiting" | "paid" | "declined";
}

export interface Said {
  readonly who: "customer" | "agent" | "shop";
  readonly text: string;
}

// The agent's own account of the chat, asked for again after every step.
export interface Chat {
  readonly state: "ready" | "working" | "failed";
  // The change the customer has to confirm, in the agent's words.
  readonly question: string | undefined;
  readonly said: readonly Said[];
  readonly refunds: readonly Refund[];
}

export type Trouble =
  | { readonly kind: "unreachable" }
  // The visit is gone: the program was started anew, or the file is too old.
  | { readonly kind: "ended" }
  // The demo's limit is reached; it opens again in this many seconds.
  | { readonly kind: "limit"; readonly seconds: number }
  | { readonly kind: "broken"; readonly why: string };

export interface Errand {
  // Something was pressed and the agent hasn't taken it yet.
  readonly sending: boolean;
  readonly chat: Chat | undefined;
  readonly trouble: Trouble | undefined;
  // It has been at it for longer than a visitor waits without wondering.
  readonly isSlow: boolean;
}

export const NO_ERRAND: Errand = {
  sending: false,
  chat: undefined,
  trouble: undefined,
  isSlow: false,
};

export interface RefundRow {
  readonly order: string;
  readonly amount: string;
  readonly status: string;
}

export interface DeskScreen {
  readonly rows: readonly RefundRow[];
  readonly said: readonly Said[];
  readonly question: string | undefined;
  // One line on what is going on, or what went wrong.
  readonly says: string;
  readonly retry: "look" | "again" | "restart" | undefined;
  // What else to ask, once the agent has answered and nothing waits for the visitor.
  readonly offers: readonly string[];
  readonly busy: boolean;
}

export function waitingRefund({ chat }: Errand): Refund | undefined {
  return chat?.refunds.find((refund) => refund.status === "waiting");
}

// The refund whose paper lies on the page. On a phone the paper covers the talk, so it gives way to
// what went wrong, and a try after that brings it back only once the agent has answered.
export function paperFor(errand: Errand, lies: boolean): Refund | undefined {
  return errand.trouble || (errand.sending && !lies) ? undefined : waitingRefund(errand);
}

function isBusy({ chat, sending }: Errand): boolean {
  return sending || chat?.state === "working";
}

function saysNow(errand: Errand, words: DeskWords): Pick<DeskScreen, "says" | "retry"> {
  const { chat, trouble, isSlow } = errand;
  if (trouble) {
    return { says: words.trouble(trouble), retry: trouble.kind === "ended" ? "restart" : "look" };
  }
  if (chat?.state === "failed") {
    return { says: words.failed, retry: "again" };
  }
  const working = isSlow ? words.stillWorking : words.working;
  return { says: isBusy(errand) ? working : "", retry: undefined };
}

// Whether the visitor's first words still have to be sent: the agent has heard nothing yet.
export function unsent(chat: Chat): boolean {
  return chat.state === "ready" && chat.said.length === 0;
}

// Signed or declined, the talk came to its end.
export function settled({ chat }: Errand): boolean {
  return chat?.refunds.some((refund) => refund.status !== "waiting") ?? false;
}

// The visitor's yes, in the language of the question: the agent goes on in the language it hears.
const YES: Readonly<Record<Lang, string>> = { en: "Yes", ka: "დიახ" };

const BETWEEN_SENTENCES = /(?<=[.!?])\s+/u;
const ORDER = /NO-\d+/gu;

// The yes to a question about exactly one order. To "Which one?" and "Anything else?" it is no answer.
function yesTo(last: Said | undefined): string | undefined {
  const asked = last?.who === "agent" ? last.text.trim().split(BETWEEN_SENTENCES).at(-1) : undefined;
  const orders = new Set(asked?.match(ORDER));
  return asked?.endsWith("?") && orders.size === 1 ? YES[langOf(asked)] : undefined;
}

function offersNow(errand: Errand, words: DeskWords): readonly string[] {
  const said = errand.chat?.said ?? [];
  const already = new Set(said.map((line) => line.text));
  const yes = settled(errand) ? undefined : yesTo(said.at(-1));
  return [...(yes ? [yes] : []), ...words.offers.filter((offer) => !already.has(offer))];
}

export function deskScreen(errand: Errand, words: DeskWords): DeskScreen {
  const { chat } = errand;
  const now = saysNow(errand, words);
  const busy = isBusy(errand);
  const question = chat?.state === "ready" ? chat.question : undefined;
  const said = chat?.said ?? [];
  const idle = !(busy || now.retry || question || waitingRefund(errand)) && said.length > 0;
  return {
    rows: (chat?.refunds ?? []).map(({ order, amount, status }) => ({ order, amount, status: words.refund[status] })),
    said,
    question,
    ...now,
    offers: idle ? offersNow(errand, words) : [],
    busy,
  };
}

// The one thing that is new, for whoever hears the page instead of seeing it.
export function news(errand: Errand, words: DeskWords): string {
  const { says, question, said } = deskScreen(errand, words);
  if (says || question) {
    return says || question || "";
  }
  const refund = waitingRefund(errand);
  if (refund) {
    return `${words.receipt.title}, ${refund.amount}`;
  }
  const last = said.at(-1);
  return last && last.who !== "customer" ? last.text : "";
}
