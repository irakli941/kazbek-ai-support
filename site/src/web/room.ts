// Moves the mountain out from under the words and the card.

import type { Mountain } from "./mountain";

// The narrowest window with room for the card beside the mountain (asking.css).
export const WIDE = matchMedia("(min-width: 900px)");
// Seconds for the picture to cover two thirds of its way.
const SETTLES = 0.45;
// In a narrow window the words are under the mountain: how far up it goes, in windows.
const UP = { closed: 0.14, open: 0.27 };

export class Room {
  readonly #stage: HTMLElement;
  readonly #mountain: Mountain;
  readonly #card: HTMLElement;
  #left = 0;
  #up = 0;
  #isShown = false;

  constructor(stage: HTMLElement, mountain: Mountain, card: HTMLElement) {
    this.#stage = stage;
    this.#mountain = mountain;
    this.#card = card;
  }

  readonly frame = (isOpen: boolean, step: number, calm: boolean): void => {
    // Until the mountain has taken the place of the still picture under it, both must match.
    this.#isShown ||= getComputedStyle(this.#stage).opacity === "1";
    if (!this.#isShown) {
      return;
    }
    const share = calm ? 1 : 1 - Math.exp(-step / SETTLES);
    const left = WIDE.matches && isOpen ? (innerWidth - this.#card.offsetLeft) / 2 : 0;
    const up = WIDE.matches ? 0 : innerHeight * (isOpen ? UP.open : UP.closed);
    this.#left += (left - this.#left) * share;
    this.#up += (up - this.#up) * share;
    this.#mountain.shift(this.#left, this.#up);
  };
}
