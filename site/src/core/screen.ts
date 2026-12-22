// What the card says about a question, worked out in one place: the answer or what went wrong,
// and its "Why this answer". web/ only puts it on the page.

import type { FoundPassage, Lang, Told } from "./answer";
import { pageOf } from "./lights";
import { type Piece, pieces } from "./pieces";
import { langOf } from "./stops";
import type { Asked, Failure } from "./visit";
import type { Words } from "./words";

// The same question asked again without one passage, to see what the answer owes to it.
export type Without = { readonly id: string } & (
  | { readonly kind: "waiting" }
  | { readonly kind: "told"; readonly told: Told }
  // The passage is no longer among the found ones, so there is nothing to compare.
  | { readonly kind: "gone" }
  | { readonly kind: "failed"; readonly failure: Failure }
);

// What the visitor has opened inside the card.
export interface Extras {
  readonly whyOpen: boolean;
  readonly without: Without | undefined;
}

export const NO_EXTRAS: Extras = { whyOpen: false, without: undefined };

export interface WhyRow {
  readonly id: string;
  // Its number in the answer, when the answer cites it.
  readonly mark: number | undefined;
  readonly title: string;
  readonly lang: Lang;
  readonly score: string;
  // The score as a share of the bar's length.
  readonly share: number;
  readonly canLeaveOut: boolean;
}

export interface WithoutShown {
  readonly heading: string;
  readonly lang: Lang;
  readonly pieces: readonly Piece[];
  readonly says: string;
}

export interface WhyShown {
  readonly open: boolean;
  readonly searched: string;
  readonly rows: readonly WhyRow[];
  readonly foot: string;
  readonly without: WithoutShown | undefined;
}

export interface AnswerShown {
  readonly lang: Lang;
  readonly pieces: readonly Piece[];
  readonly small: string;
  readonly why: WhyShown;
}

export interface CardShown {
  readonly question: string;
  readonly replay: boolean;
  readonly questionLang: Lang;
  // One line while there is no answer: that it is on its way, or what went wrong.
  readonly says: string;
  readonly canRetry: boolean;
  readonly answer: AnswerShown | undefined;
}

function citedPages(passages: readonly FoundPassage[]): number {
  return new Set(passages.filter((passage) => passage.cited !== undefined).map((passage) => pageOf(passage.id))).size;
}

function withoutShown(told: Told, without: Without, words: Words): WithoutShown {
  const title = told.passages.find((passage) => passage.id === without.id)?.title ?? without.id;
  const shown = { heading: words.without(title), lang: told.lang, pieces: [], says: "" };
  switch (without.kind) {
    case "waiting":
      return { ...shown, says: words.waiting };
    case "told":
      return { ...shown, lang: without.told.lang, pieces: pieces(without.told.text) };
    case "gone":
      return { ...shown, says: words.gone };
    case "failed":
      return { ...shown, says: words.failure(without.failure) };
    default:
      return without satisfies never;
  }
}

function whyShown(told: Told, extras: Extras, words: Words): WhyShown {
  const waiting = extras.without?.kind === "waiting";
  return {
    open: extras.whyOpen,
    searched: words.searched(told.searched, told.how),
    rows: told.passages.map((passage) => ({
      id: passage.id,
      mark: passage.cited,
      title: passage.title,
      lang: passage.lang,
      score: passage.score.toFixed(2),
      share: Math.min(1, Math.max(0, passage.score)),
      canLeaveOut: passage.cited !== undefined && !waiting,
    })),
    foot: told.model ? words.model(told.model) : words.refused(told.refuseBelow),
    without: extras.without ? withoutShown(told, extras.without, words) : undefined,
  };
}

function answerShown(told: Told, extras: Extras, words: Words): AnswerShown {
  return {
    lang: told.lang,
    pieces: pieces(told.text),
    small: told.model ? words.cost(citedPages(told.passages), told) : "",
    why: whyShown(told, extras, words),
  };
}

export function cardOf({ question, reply, replay }: Asked, extras: Extras, words: Words): CardShown {
  const shown = {
    question,
    replay: replay === true,
    questionLang: langOf(question),
    says: "",
    canRetry: false,
    answer: undefined,
  };
  switch (reply.kind) {
    case "waiting":
      return { ...shown, says: words.waiting };
    case "failed":
      return { ...shown, says: words.failure(reply.failure), canRetry: true };
    case "told":
      return { ...shown, answer: answerShown(reply.told, extras, words) };
    default:
      return reply satisfies never;
  }
}
