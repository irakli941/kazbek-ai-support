// The language of the last visit and the place on the page, kept in their own browser and nowhere else.

import type { Lang } from "../core/answer";

const REMEMBERED = "kazbek-lang";

export function remembered(): string | null {
  try {
    return localStorage.getItem(REMEMBERED);
  } catch {
    // A browser that keeps nothing between visits.
    return null;
  }
}

export function remember(lang: Lang): void {
  try {
    localStorage.setItem(REMEMBERED, lang);
  } catch {
    // Nothing is lost but the memory of the choice.
  }
}

// Where the page stood when this tab left it. The browser's own history state, written on the way out,
// doesn't outlive a reload.
const STOOD = "kazbek-stood";

export function placeKept(): number {
  try {
    return Number(sessionStorage.getItem(STOOD));
  } catch {
    return 0;
  }
}

export function keepPlace(down: number): void {
  try {
    sessionStorage.setItem(STOOD, String(down));
  } catch {
    // A reload then starts at the top.
  }
}
