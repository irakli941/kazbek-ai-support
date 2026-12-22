// The names on the mountain: the three stops, and the questions the visitor typed. Each stands on a
// pole over its light and stays there as the view moves.

import type { Lang } from "../core/answer";
import type { CameraPlace } from "../core/camera";
import type { Triple } from "../core/look";
import { hidden, inWindow, type Pane } from "../core/pick";
import type { Relief } from "../core/relief";
import type { Sign } from "../core/signs";
import { langOf, STOPS } from "../core/stops";
import { button, el, icon } from "./elements";

const WORDS_SHOW_MS = 5000;

interface Standing {
  readonly made: HTMLButtonElement;
  position: Triple;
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
  readonly #standing = new Map<string, Standing>();

  constructor(relief: Relief, press: (sign: Sign) => void) {
    this.#relief = relief;
    this.#press = press;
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

  readonly follow = (camera: CameraPlace, pane: Pane): void => {
    for (const { made, position } of this.#standing.values()) {
      const { x, y, ahead } = inWindow(camera, pane, position);
      made.classList.toggle("away", !ahead || hidden(this.#relief, camera, position));
      made.style.setProperty("--x", `${x.toFixed(1)}px`);
      made.style.setProperty("--y", `${y.toFixed(1)}px`);
    }
  };

  readonly #raise = (sign: Sign): Standing => {
    const kind = "stop" in sign.at ? `sign tier-${sign.at.stop}` : `sign typed${sign.replay ? " replayed" : ""}`;
    const standing = { made: button({ class: kind }, () => this.#press(sign)), position: sign.position };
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
