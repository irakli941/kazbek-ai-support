// The names on the mountain: the three stops, and the questions the visitor typed. Each stands on a
// pole over its light and stays there as the view moves.

import type { Lang } from "../core/answer";
import type { CameraPlace } from "../core/camera";
import { type Box, liftClear, pushClear } from "../core/clear";
import type { Triple } from "../core/look";
import { hidden, inWindow, type Pane } from "../core/pick";
import type { Relief } from "../core/relief";
import type { Sign } from "../core/signs";
import { langOf, STOPS } from "../core/stops";
import { button, el, icon } from "./elements";

const WORDS_SHOW_MS = 5000;
// The typed questions whose words can be read now, as in signs.css.
const WORDS_SHOWN = '.typed:is(.pointed, .fresh, [aria-pressed="true"], :focus-visible):not(.away)';
// The two whose pole lies flat, so they can go to the right.
const LOWER_STOPS = ".tier-trail, .tier-alpine";
// Seconds for a sign to cover about two thirds of the way to a clear place.
const CLEARS_IN = 0.09;

export interface Following {
  // Seconds since the last frame.
  readonly step: number;
  // The visitor asked for less motion.
  readonly calm: boolean;
  // Where the open card begins, or the window ends.
  readonly edge: number;
}

interface Standing {
  readonly made: HTMLButtonElement;
  position: Triple;
  // How much further along its pole it stands, in pixels. Undefined while its words don't show.
  further: number | undefined;
}

function wordsOf(made: HTMLElement): DOMRect {
  return (made.firstElementChild ?? made).getBoundingClientRect();
}

// The words as they would lie at the sign's usual place.
function usualPlace({ made }: Standing, way: "up" | "right"): Box {
  const { left, right, top, bottom } = wordsOf(made);
  const further = Number.parseFloat(made.style.getPropertyValue("--further")) || 0;
  return way === "up"
    ? { left, right, top: top + further, bottom: bottom + further }
    : { left: left - further, right: right - further, top, bottom };
}

function goTo(standing: Standing, goal: number, share: number): void {
  const from = standing.further ?? goal;
  standing.further = from + (goal - from) * share;
  standing.made.style.setProperty("--further", `${standing.further.toFixed(1)}px`);
}

function lettering({ at, replay }: Sign, lang: Lang, replayWord: string): HTMLElement {
  if ("question" in at) {
    const words = el("span", { lang: langOf(at.question) }, at.question);
    return replay ? el("span", {}, el("small", { class: "replay-mark" }, replayWord), words) : words;
  }
  const { name, place } = STOPS[at.stop];
  return el("span", {}, el("b", {}, name[lang]), el("small", {}, place[lang]), icon("up"));
}

export class Signs {
  readonly element = el("nav", { class: "signs" });
  readonly #relief: Relief;
  readonly #press: (sign: Sign) => void;
  // The page's own words, which no name may cover.
  readonly #page: HTMLElement;
  readonly #standing = new Map<string, Standing>();

  constructor(relief: Relief, press: (sign: Sign) => void, page: HTMLElement) {
    this.#relief = relief;
    this.#press = press;
    this.#page = page;
  }

  readonly write = (signs: readonly Sign[], lang: Lang, name: string, replayWord: string): void => {
    this.element.setAttribute("aria-label", name);
    const keys = new Set(signs.map(({ key }) => key));
    for (const [key, { made }] of this.#standing) {
      if (!keys.has(key)) {
        made.remove();
        this.#standing.delete(key);
      }
    }
    for (const sign of signs) {
      const standing = this.#standing.get(sign.key) ?? this.#raise(sign);
      standing.position = sign.position;
      standing.made.setAttribute("aria-pressed", String(sign.chosen));
      standing.made.replaceChildren(lettering(sign, lang, replayWord));
    }
  };

  // Shows the words of the light under the pointer.
  readonly point = (key: string | undefined): void => {
    for (const [own, { made }] of this.#standing) {
      made.classList.toggle("pointed", own === key);
    }
  };

  readonly of = (key: string): HTMLElement | undefined => this.#standing.get(key)?.made;

  readonly follow = (camera: CameraPlace, pane: Pane, following: Following): void => {
    for (const { made, position } of this.#standing.values()) {
      const { x, y, ahead } = inWindow(camera, pane, position);
      made.classList.toggle("away", !ahead || hidden(this.#relief, camera, position));
      made.style.setProperty("--x", `${x.toFixed(1)}px`);
      made.style.setProperty("--y", `${y.toFixed(1)}px`);
    }
    this.#keepClear(following);
  };

  readonly #keepClear = ({ step, calm, edge }: Following): void => {
    const share = calm ? 1 : 1 - Math.exp(-step / CLEARS_IN);
    const all = [...this.#standing.values()];
    const stops = all.filter(({ made }) => !made.matches(".typed, .away"));
    const page = this.#page.getBoundingClientRect();
    for (const standing of stops.filter(({ made }) => made.matches(LOWER_STOPS))) {
      const others = stops.filter((other) => other !== standing).map(({ made }) => wordsOf(made));
      const push = pushClear(usualPlace(standing, "right"), page, others, edge);
      standing.made.classList.toggle("crowded", push === undefined);
      goTo(standing, push ?? 0, share);
    }
    const names = stops.filter(({ made }) => !made.matches(".crowded")).map(({ made }) => wordsOf(made));
    const taken: Box[] = [page, ...names];
    for (const standing of all.filter(({ made }) => made.matches(".typed"))) {
      if (standing.made.matches(WORDS_SHOWN)) {
        const words = usualPlace(standing, "up");
        const lift = liftClear(words, taken);
        taken.push({ ...words, top: words.top - lift, bottom: words.bottom - lift });
        goTo(standing, lift, share);
      } else {
        standing.further = undefined;
      }
    }
  };

  readonly #raise = (sign: Sign): Standing => {
    const kind = "stop" in sign.at ? `sign tier-${sign.at.stop}` : `sign typed${sign.replay ? " replayed" : ""}`;
    const standing = {
      made: button({ class: kind }, () => this.#press(sign)),
      position: sign.position,
      further: undefined,
    };
    // A replayed question shows its words for a moment, so a visitor sees what it was.
    if (sign.replay) {
      standing.made.classList.add("fresh");
      setTimeout(() => standing.made.classList.remove("fresh"), WORDS_SHOW_MS);
    }
    this.#standing.set(sign.key, standing);
    this.element.append(standing.made);
    return standing;
  };
}
