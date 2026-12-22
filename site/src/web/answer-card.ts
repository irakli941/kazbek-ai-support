// The card of one question: the answer with its source marks, and "Why this answer".

import type { Piece } from "../core/pieces";
import type { AnswerShown, CardShown, WhyRow, WhyShown } from "../core/screen";
import type { Words } from "../core/words";
import { button, el } from "./elements";

export interface AnswerDoes {
  readonly toggleWhy: () => void;
  readonly leaveOut: (id: string) => void;
  readonly retry: () => void;
  readonly close: () => void;
}

const WORD = /\S+\s*/gu;

function written(pieces: readonly Piece[], lang: string, arriving = false): HTMLElement {
  const parts = pieces.flatMap((piece) =>
    piece.kind === "source"
      ? [el("sup", { class: "source" }, String(piece.number))]
      : (piece.text.match(WORD) ?? [piece.text]).map((word) => el("span", {}, word)),
  );
  const made = el("p", { class: arriving ? "says arriving" : "says", lang }, ...parts);
  // Every word knows its turn, so a long answer takes as long to arrive as a short one (answer.css).
  for (const [index, part] of parts.entries()) {
    part.style.setProperty("--turn", String(index / parts.length));
  }
  made.addEventListener("click", () => made.classList.remove("arriving"));
  return made;
}

function row(found: WhyRow, words: Words, does: AnswerDoes): HTMLElement {
  const bar = el("i");
  bar.style.setProperty("--share", String(found.share));
  const made = el(
    "li",
    found.mark === undefined ? {} : { class: "cited" },
    el("span", { class: "source" }, found.mark === undefined ? "" : String(found.mark)),
    el("span", { lang: found.lang }, found.title),
    el("span", { class: "score" }, found.score),
    bar,
  );
  if (found.canLeaveOut) {
    made.append(
      button({ class: "link leave-out", "data-key": found.id }, () => does.leaveOut(found.id), words.leaveOut),
    );
  }
  return made;
}

function why(shown: WhyShown, words: Words, does: AnswerDoes): HTMLElement {
  const made = el(
    "div",
    { class: "why" },
    el("p", {}, shown.searched),
    el("ol", {}, ...shown.rows.map((found) => row(found, words, does))),
    el("p", {}, shown.foot),
  );
  if (shown.without) {
    const { heading, lang, pieces, says } = shown.without;
    made.append(
      el(
        "div",
        { class: "without", "data-key": "without", tabindex: -1 },
        el("h3", {}, heading),
        pieces.length > 0 ? written(pieces, lang) : el("p", {}, says),
      ),
    );
  }
  return made;
}

function answer(shown: AnswerShown, words: Words, does: AnswerDoes, arriving: boolean): HTMLElement[] {
  const parts = [
    written(shown.pieces, shown.lang, arriving),
    el(
      "p",
      { class: "small" },
      button({ class: "link", "data-key": "why", "aria-expanded": String(shown.why.open) }, does.toggleWhy, words.why),
      el("span", {}, shown.small),
    ),
  ];
  return shown.why.open ? [...parts, why(shown.why, words, does)] : parts;
}

export function cardHead(title: HTMLElement, close: string, does: () => void): HTMLElement {
  return el("header", {}, title, button({ class: "close", "data-key": "close", "aria-label": close }, does, "×"));
}

// `arriving` is true the first time an answer shows: then it writes itself out.
export function answerCard(shown: CardShown, words: Words, does: AnswerDoes, arriving: boolean): HTMLElement {
  const title = el(
    "h2",
    { lang: shown.questionLang },
    ...(shown.replay ? [el("small", { class: "replay-mark" }, words.replay)] : []),
    shown.question,
  );
  const made = el("article", { class: "answer-open" }, cardHead(title, words.close, does.close));
  if (shown.answer) {
    made.append(...answer(shown.answer, words, does, arriving));
    return made;
  }
  made.append(el("p", { class: shown.canRetry ? "says-now" : "says-now waiting" }, shown.says));
  if (shown.canRetry) {
    made.append(button({ class: "button quiet", "data-key": "retry" }, does.retry, words.retry));
  }
  return made;
}
