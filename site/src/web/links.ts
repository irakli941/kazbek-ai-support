// The top corner: the test numbers and the language.

import type { Lang } from "../core/answer";
import type { Words } from "../core/words";
import { button, el } from "./elements";

const LANGS: Readonly<Record<Lang, string>> = { en: "English", ka: "ქართული" };
// The test results are static pages beside this one, made by the quality part.
const DASHBOARD = `${import.meta.env.BASE_URL}dashboard/`;

export interface Links {
  readonly element: HTMLElement;
  readonly write: (lang: Lang, words: Words) => void;
}

export function createLinks(speak: (lang: Lang) => void): Links {
  const results = el("a", { class: "link" });
  const choices = (["en", "ka"] as const).map((lang) => button({ lang }, () => speak(lang), LANGS[lang]));
  const languages = el("div", { class: "choices", role: "group" }, ...choices);
  return {
    element: el("nav", { class: "links" }, results, languages),
    write: (lang, words) => {
      results.textContent = words.results;
      results.href = `${DASHBOARD}?lang=${lang}`;
      languages.setAttribute("aria-label", words.language);
      for (const choice of choices) {
        choice.setAttribute("aria-pressed", String(choice.lang === lang));
      }
    },
  };
}
