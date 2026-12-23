// The top corner: the way to the mountain and to the test results, and the language. It stands in index.html, so it is there
// before the mountain is, and at the same place as on the test results (quality's index.html).

import type { Lang } from "../core/answer";
import { isLang, startingLang } from "../core/lang";
import { icon } from "./elements";
import { remember, remembered } from "./remembered";

const SAYS = {
  en: {
    mountain: "Mountain",
    results: "Test results",
    pages: "Pages",
    language: "Language",
    below: "See the test results",
    missing: "The test results didn't load here. Open their own page",
  },
  ka: {
    mountain: "მთა",
    results: "შედეგები",
    pages: "გვერდები",
    language: "ენა",
    below: "ნახეთ შედეგები",
    missing: "შედეგები აქ ვერ ჩაიტვირთა. გახსენით ცალკე გვერდზე",
  },
} as const satisfies Record<Lang, unknown>;

export interface Links {
  readonly lang: () => Lang;
  // Called with each new language.
  readonly onSpeak: (heard: (lang: Lang) => void) => void;
}

interface Corner {
  readonly pages: HTMLElement;
  readonly mountain: HTMLElement;
  readonly results: HTMLElement;
  // The line at the foot of the first screen, which leads down.
  readonly below: HTMLElement;
  // Stands where the test results would, when they didn't load.
  readonly missing: HTMLElement;
  readonly languages: HTMLElement;
}

function write({ pages, mountain, results, below, missing, languages }: Corner, lang: Lang): void {
  const says = SAYS[lang];
  document.documentElement.lang = lang;
  pages.setAttribute("aria-label", says.pages);
  mountain.textContent = says.mountain;
  results.textContent = says.results;
  below.replaceChildren(says.below, icon("up"));
  missing.textContent = says.missing;
  languages.setAttribute("aria-label", says.language);
  for (const choice of languages.querySelectorAll("button")) {
    choice.setAttribute("aria-pressed", String(choice.lang === lang));
  }
}

export function startLinks(corner: Corner): Links {
  const [visit] = performance.getEntriesByType("navigation");
  const isNew = !(visit instanceof PerformanceNavigationTiming) || visit.type === "navigate";
  const asked = new URLSearchParams(location.search).get("lang");
  let lang = startingLang({ asked, remembered: remembered(), isNew }, navigator.languages);
  // Also when it came from the address, so dashboard/ opens in the same one.
  remember(lang);
  let heard: ((lang: Lang) => void) | undefined;
  const speak = (next: Lang): void => {
    lang = next;
    write(corner, lang);
    heard?.(lang);
  };
  for (const choice of corner.languages.querySelectorAll("button")) {
    choice.addEventListener("click", () => {
      if (isLang(choice.lang)) {
        remember(choice.lang);
        speak(choice.lang);
      }
    });
  }
  // Back from dashboard/ the page is as it was left, but the language may have changed there.
  globalThis.addEventListener("pageshow", ({ persisted }) => {
    const chosen = remembered();
    if (persisted && isLang(chosen) && chosen !== lang) {
      speak(chosen);
    }
  });
  write(corner, lang);
  return {
    lang: () => lang,
    onSpeak: (listener) => {
      heard = listener;
    },
  };
}
