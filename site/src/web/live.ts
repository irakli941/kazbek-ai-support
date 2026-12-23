// The row of today's numbers under the page's words, and the other visitors' lights it hands to
// the mountain. It asks once a minute while the page is shown.

import { type Fit, placeLight } from "../core/lights";
import { dollars, hasNews, keyOf, othersAt, ownPages, type Today } from "../core/live";
import type { Relief } from "../core/relief";
import type { Visit } from "../core/visit";
import type { Words } from "../core/words";
import { askToday } from "../services/live";
import "./live.css";
import { el } from "./elements";
import type { OnMountain } from "./on-mountain";

const EVERY_MS = 60_000;

export interface LiveParts {
  readonly relief: Relief;
  readonly on: Pick<OnMountain, "places" | "showOthers">;
  readonly visit: Visit;
}

export class LiveRow {
  readonly element = el("dl", { class: "live", hidden: "" });
  readonly #parts: () => LiveParts;
  // The lights already there when the page first heard: none of them can be the visitor's.
  #before: ReadonlySet<string> | undefined;
  #today: Today | undefined;
  #words: Words["live"] | undefined;
  #askedAt = Number.NEGATIVE_INFINITY;

  constructor(parts: () => LiveParts) {
    this.#parts = parts;
  }

  readonly start = (): void => {
    this.#ask().catch(reportError);
    setInterval(() => this.#ask().catch(reportError), EVERY_MS);
    document.addEventListener("visibilitychange", () => this.#ask().catch(reportError));
  };

  readonly write = (words: Words["live"]): void => {
    this.#words = words;
    this.#draw();
  };

  readonly #ask = async (): Promise<void> => {
    // A hidden tab doesn't ask; back in sight, it asks unless it asked this minute.
    if (document.hidden || performance.now() - this.#askedAt < EVERY_MS - 1000) {
      return;
    }
    this.#askedAt = performance.now();
    const heard = await askToday();
    this.#today = heard === "later" ? this.#today : heard;
    this.#before ??= this.#today && new Set(this.#today.lights.map(keyOf));
    this.#draw();
  };

  readonly #draw = (): void => {
    const today = this.#today;
    const words = this.#words;
    const { relief, on, visit } = this.#parts();
    const place = (fit: Fit, seed: string) => placeLight(relief, fit, seed, Object.values(on.places)).position;
    on.showOthers(today ? othersAt(today, place, { pages: ownPages(visit), before: this.#before ?? new Set() }) : []);
    this.element.hidden = !(today && words && hasNews(today));
    if (!(today && words)) {
      return;
    }
    this.element.setAttribute("aria-label", words.row);
    const mark = el("span", { class: "other-mark", "aria-hidden": "true" });
    const figure = (value: string, label: string, ...before: HTMLElement[]): HTMLElement =>
      el("div", {}, el("dt", {}, ...before, label), el("dd", {}, value));
    this.element.replaceChildren(
      figure(String(today.answered), words.answered, mark),
      figure(String(today.refunds), words.refunds),
      figure(String(today.stopped), words.stopped),
      figure(dollars(today.dollars), words.spent),
    );
  };
}
