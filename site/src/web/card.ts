// The one card: a stop's questions, the answer to one, or the order agent. It keeps what the
// visitor opened in it.

import type { Lang } from "../core/answer";
import { cardOf, type Extras, NO_EXTRAS } from "../core/screen";
import { STOPS, type StopId } from "../core/stops";
import type { Asked } from "../core/visit";
import type { Words } from "../core/words";
import { ask } from "../services/chatbot";
import { answerCard } from "./answer-card";
import { button, el, icon, keepingFocus } from "./elements";
import type { OrderErrand } from "./errand";
import { type StopDoes, type StopShown, stopCard } from "./stop-card";

export interface CardParts extends StopDoes {
  readonly errand: OrderErrand;
  readonly lang: () => Lang;
  readonly words: () => Words;
  readonly send: (question: string) => void;
}

export type Open = Asked | StopShown | "order";

export class Card {
  readonly element = el("aside", { class: "card", tabindex: -1 });
  // What a screen reader says when something changes.
  readonly news = el("p", { class: "unseen", role: "status" });
  readonly #parts: CardParts;
  readonly #back = button({ class: "back" }, () => this.#goBack());
  readonly #inside = el("div", { class: "card-inside" });
  // Answers that have been on the page, so they don't write themselves out again.
  readonly #seen = new Set<string>();
  #open: Open | undefined;
  // The stop whose questions the open card goes back to.
  #from: StopId | undefined;
  #extras: Extras = NO_EXTRAS;
  #stop: { readonly says: string; readonly made: HTMLElement } | undefined;

  constructor(parts: CardParts) {
    this.#parts = parts;
    this.element.append(this.#back, this.#inside);
  }

  // A closed card keeps its words while it slides away.
  readonly show = (open: Open | undefined, from: StopId | undefined): void => {
    const before = this.#name();
    this.#open = open;
    if (this.#name() !== before) {
      this.#extras = NO_EXTRAS;
      this.#inside.scrollTo({ top: 0 });
    }
    if (!open) {
      return;
    }
    this.#from = open !== "order" && "stop" in open ? undefined : from;
    this.#writeBack();
    if (open === "order") {
      this.#writeOrder();
    } else if ("stop" in open) {
      this.#writeStop(open);
    } else {
      this.#writeAnswer(open);
    }
  };

  readonly holdsFocus = (): boolean => this.element.contains(document.activeElement);
  readonly focus = (): void => this.element.focus({ preventScroll: true });

  readonly #asked = (): Asked | undefined =>
    typeof this.#open === "object" && "question" in this.#open ? this.#open : undefined;

  readonly #name = (): string | undefined =>
    typeof this.#open === "object" && "stop" in this.#open
      ? `stop:${this.#open.stop}`
      : (this.#asked()?.question ?? this.#open?.toString());

  readonly #goBack = (): void => {
    if (this.#from) {
      this.#parts.goTo(this.#from);
    }
  };

  readonly #writeBack = (): void => {
    this.#back.hidden = this.#from === undefined;
    if (this.#from) {
      const name = STOPS[this.#from].name[this.#parts.lang()];
      this.#back.setAttribute("aria-label", this.#parts.words().backTo(name));
      this.#back.replaceChildren(icon("go"), name);
    }
  };

  // Written again only when it says something new, so a press on it is never lost.
  readonly #writeStop = (open: StopShown): void => {
    const lang = this.#parts.lang();
    const says = JSON.stringify([open, lang]);
    if (this.#stop?.says !== says || !this.#inside.contains(this.#stop.made)) {
      this.#stop = { says, made: stopCard(open, lang, this.#parts.words(), this.#parts) };
      this.#put(this.#stop.made);
    }
    this.#say("");
  };

  readonly #writeOrder = (): void => {
    const { errand } = this.#parts;
    if (this.#inside.firstElementChild !== errand.card) {
      this.#inside.replaceChildren(errand.card);
    }
    this.#say(errand.news());
  };

  readonly #put = (made: HTMLElement): void => {
    const key = document.activeElement?.getAttribute("data-key") ?? "";
    const scrolled = this.#inside.scrollTop;
    keepingFocus(
      [this.#inside],
      () => this.#inside.replaceChildren(made),
      () =>
        made.querySelector<HTMLElement>(`[data-key="${key}"]`) ??
        made.querySelector<HTMLElement>("[data-key=without]") ??
        this.element,
    );
    this.#inside.scrollTo({ top: scrolled });
  };

  readonly #writeAnswer = (open: Asked): void => {
    const shown = cardOf(open, this.#extras, this.#parts.words());
    const arriving = shown.answer !== undefined && !this.#seen.has(open.question);
    if (arriving) {
      this.#seen.add(open.question);
    }
    this.#put(answerCard(shown, this.#parts.words(), this.#does, arriving));
    const text = shown.answer?.pieces.map((piece) => (piece.kind === "text" ? piece.text : "")).join("");
    this.#say(shown.says || (text ?? ""));
  };

  readonly #say = (line: string): void => {
    if (this.news.textContent !== line) {
      this.news.textContent = line;
    }
  };

  readonly #more = (extras: Extras): void => {
    this.#extras = extras;
    this.show(this.#open, this.#from);
  };

  readonly #withOpen = (act: (question: string) => void): void => {
    const asked = this.#asked();
    if (asked) {
      act(asked.question);
    }
  };

  readonly #does = {
    close: (): void => this.#parts.close(),
    retry: (): void => this.#withOpen(this.#parts.send),
    toggleWhy: (): void => this.#more({ whyOpen: !this.#extras.whyOpen, without: undefined }),
    leaveOut: (id: string): void =>
      this.#withOpen((question) => {
        this.#askWithout(question, id).catch(reportError);
      }),
  };

  readonly #askWithout = async (question: string, id: string): Promise<void> => {
    const waiting = { id, kind: "waiting" } as const;
    this.#more({ ...this.#extras, without: waiting });
    const asked = await ask({ question, without: id });
    // The visitor may have closed the card or opened another answer meanwhile.
    if (this.#extras.without !== waiting) {
      return;
    }
    if (asked.kind === "told" || asked.kind === "gone") {
      this.#more({ ...this.#extras, without: { id, ...asked } });
    } else {
      this.#more({ ...this.#extras, without: { id, kind: "failed", failure: asked } });
    }
  };
}
