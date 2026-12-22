// The card of one stop: what customers ask there, and the way on to the stop above it.

import type { Lang } from "../core/answer";
import type { Form } from "../core/lights";
import { nextStop, type Ready, STOPS, type StopId } from "../core/stops";
import type { Words } from "../core/words";
import { cardHead } from "./answer-card";
import { button, el, icon } from "./elements";

export interface StopShown {
  readonly stop: StopId;
  readonly questions: readonly { readonly ready: Ready; readonly form: Form }[];
}

export interface StopDoes {
  readonly press: (ready: Ready) => void;
  readonly goTo: (stop: StopId) => void;
  readonly close: () => void;
}

export function stopCard({ stop, questions }: StopShown, lang: Lang, words: Words, does: StopDoes): HTMLElement {
  const { name, place } = STOPS[stop];
  const title = el("div", {}, el("h2", {}, name[lang]), el("p", { class: "about" }, place[lang]));
  const rows = questions.map(({ ready, form }, index) => {
    const mark = form === "waiting" ? icon("up") : el("i", { class: form });
    return el(
      "li",
      {},
      button(
        { class: "question", "data-key": `question-${index}` },
        () => does.press(ready),
        el("span", {}, ready.words[lang]),
        mark,
      ),
    );
  });
  const made = el(
    "article",
    { class: `stop-open tier-${stop}` },
    cardHead(title, words.close, does.close),
    el("ul", {}, ...rows),
  );
  const next = nextStop(stop);
  if (next) {
    made.append(
      button({ class: "button quiet", "data-key": "next" }, () => does.goTo(next), words.onTo(STOPS[next].name[lang])),
    );
  }
  return made;
}
