// One visitor's questions, for as long as the page is open. Every change goes through
// `visitAfter`, so what the page shows always follows from what happened.

import type { Told } from "./answer";
import type { Form, LightPlace } from "./lights";
import { MOST_LIT } from "./replay";
import { ORDER_STOP, type Ready, STOP_IDS, type StopId, stopOf } from "./stops";

// The chatbot takes a question of 1 to 500 characters.
export const LONGEST_QUESTION = 500;
// The order agent takes more.
export const LONGEST_MESSAGE = 2000;

export type Checked =
  { readonly ok: true; readonly question: string } | { readonly ok: false; readonly why: "empty" | "long" };

export function checkQuestion(typed: string, longest = LONGEST_QUESTION): Checked {
  const question = typed.trim();
  if (question === "") {
    return { ok: false, why: "empty" };
  }
  // Counted as the chatbot counts: by character, where a flag or a face is one or two, not four.
  if ([...question].length > longest) {
    return { ok: false, why: "long" };
  }
  return { ok: true, question };
}

export type Failure =
  // The demo's limit is reached; it opens again in this many seconds.
  | { readonly kind: "limit"; readonly seconds: number }
  | { readonly kind: "no-model" }
  | { readonly kind: "unreachable" }
  | { readonly kind: "late" }
  | { readonly kind: "broken"; readonly why: string };

export type Reply =
  | { readonly kind: "waiting" }
  | { readonly kind: "told"; readonly told: Told; readonly place: LightPlace }
  | { readonly kind: "failed"; readonly failure: Failure };

export interface Asked {
  readonly question: string;
  readonly reply: Reply;
  // Played by the page while nobody asked, from the saved answers.
  readonly replay?: true;
}

export interface Visit {
  // Oldest first, each question once. Its place in this list is its name everywhere else.
  readonly asked: readonly Asked[];
  // What the card shows: one of the questions, the order agent, a stop's questions, or nothing.
  readonly open: number | "order" | StopId | undefined;
  // The highest stop the visitor has been to.
  readonly reached: StopId | undefined;
}

export const ARRIVING: Visit = { asked: [], open: undefined, reached: undefined };

export type Happened =
  | { readonly kind: "asked"; readonly question: string }
  | { readonly kind: "told"; readonly question: string; readonly told: Told; readonly place: LightPlace }
  | { readonly kind: "failed"; readonly question: string; readonly failure: Failure }
  | { readonly kind: "replayed"; readonly question: string; readonly told: Told; readonly place: LightPlace }
  | { readonly kind: "order" }
  | { readonly kind: "stop"; readonly stop: StopId }
  | { readonly kind: "closed" };

export function findAsked(visit: Visit, question: string): Asked | undefined {
  return visit.asked.find((asked) => asked.question === question);
}

// A question that is answered or on its way isn't sent again.
export function needsAsking(visit: Visit, question: string): boolean {
  const { kind } = findAsked(visit, question)?.reply ?? { kind: "failed" };
  return kind === "failed";
}

function replied(visit: Visit, question: string, reply: Reply): Visit {
  return {
    ...visit,
    asked: visit.asked.map((asked) =>
      asked.question === question && asked.reply.kind === "waiting" ? { ...asked, reply } : asked,
    ),
  };
}

function asking(visit: Visit, question: string): Visit {
  const at = visit.asked.findIndex((asked) => asked.question === question);
  if (at === -1) {
    return { ...visit, asked: [...visit.asked, { question, reply: { kind: "waiting" } }], open: visit.asked.length };
  }
  if (!needsAsking(visit, question)) {
    // Asked by the visitor, a replayed question becomes theirs and stays.
    const { reply } = visit.asked[at] ?? { reply: { kind: "waiting" } };
    return { ...visit, asked: visit.asked.with(at, { question, reply }), open: at };
  }
  return { ...visit, asked: visit.asked.with(at, { question, reply: { kind: "waiting" } }), open: at };
}

// A replayed question joins the lights without opening, and the oldest replay that isn't open leaves
// when there are too many. A question already on the mountain isn't played again.
function replayed(visit: Visit, question: string, reply: Reply): Visit {
  if (findAsked(visit, question)) {
    return visit;
  }
  const asked: readonly Asked[] = [...visit.asked, { question, reply, replay: true }];
  const replays = asked.flatMap((each, index) => (each.replay && index !== visit.open ? [index] : []));
  const [leaving] = replays.length > MOST_LIT ? replays : [];
  if (leaving === undefined) {
    return { ...visit, asked };
  }
  const { open } = visit;
  return {
    ...visit,
    asked: asked.toSpliced(leaving, 1),
    open: typeof open === "number" && open > leaving ? open - 1 : open,
  };
}

function higher(reached: StopId | undefined, stop: StopId): StopId {
  return reached && STOP_IDS.indexOf(reached) > STOP_IDS.indexOf(stop) ? reached : stop;
}

export function visitAfter(visit: Visit, happened: Happened): Visit {
  switch (happened.kind) {
    case "asked":
      return asking(visit, happened.question);
    case "told":
      return replied(visit, happened.question, { kind: "told", told: happened.told, place: happened.place });
    case "failed":
      return replied(visit, happened.question, { kind: "failed", failure: happened.failure });
    case "replayed":
      return replayed(visit, happened.question, { kind: "told", told: happened.told, place: happened.place });
    case "order":
      return { ...visit, open: "order" };
    case "stop":
      return { ...visit, open: happened.stop, reached: higher(visit.reached, happened.stop) };
    case "closed":
      return { ...visit, open: undefined };
    default:
      return happened satisfies never;
  }
}

export function formOf(asked: Asked | undefined): Form {
  if (asked?.reply.kind !== "told") {
    return "waiting";
  }
  return asked.reply.place.known ? "answered" : "unknown";
}

// The stop whose card is open: its questions, or the answer to one of them.
export function openStop({ open, asked }: Visit): StopId | undefined {
  if (typeof open === "number") {
    return stopOf(asked[open]?.question ?? "");
  }
  return open === "order" ? ORDER_STOP : open;
}

// How a stop's question went, in whichever language it was asked.
export function formOfReady(visit: Visit, { asks, words }: Ready, isRefunded: boolean): Form {
  if (asks === "order") {
    return isRefunded ? "answered" : "waiting";
  }
  const [form = "waiting"] = [words.en, words.ka]
    .map((question) => formOf(findAsked(visit, question)))
    .filter((each) => each !== "waiting");
  return form;
}
