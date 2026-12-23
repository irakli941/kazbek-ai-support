// The language of the last visit, kept in their own browser and nowhere else.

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
