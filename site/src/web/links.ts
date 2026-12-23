// The top corner: the site's two pages and the language. It stands in index.html, so it is there
// before the mountain is, and at the same place as on the test results (quality's index.html).

import type { Lang } from "../core/answer";
import { isLang, startingLang } from "../core/lang";
import { lastSeen } from "../core/pages";
import { remember, remembered } from "./remembered";

const SAYS = {
  en: { mountain: "Mountain", results: "Test results", pages: "Pages", language: "Language" },
  ka: { mountain: "მთა", results: "შედეგები", pages: "გვერდები", language: "ენა" },
} as const satisfies Record<Lang, unknown>;

export interface Links {
  readonly lang: () => Lang;
  // Called with each new language.
  readonly onSpeak: (heard: (lang: Lang) => void) => void;
}

interface Corner {
  readonly pages: HTMLElement;
  readonly mountain: HTMLElement;
  readonly results: HTMLAnchorElement;
  readonly languages: HTMLElement;
}

function write({ pages, mountain, results, languages }: Corner, lang: Lang): void {
  const says = SAYS[lang];
  document.documentElement.lang = lang;
  pages.setAttribute("aria-label", says.pages);
  mountain.textContent = says.mountain;
  results.textContent = says.results;
  // The search part only: the rest is in index.html.
  results.search = `?lang=${lang}`;
  languages.setAttribute("aria-label", says.language);
  for (const choice of languages.querySelectorAll("button")) {
    choice.setAttribute("aria-pressed", String(choice.lang === lang));
  }
}

// Without the browser's Navigation API the link just opens the page.
function goBackTo(event: MouseEvent, page: URL): void {
  if (event.metaKey || event.ctrlKey || event.shiftKey || !("navigation" in globalThis)) {
    return;
  }
  const { navigation } = globalThis;
  const seen = lastSeen(navigation.entries(), navigation.currentEntry?.index ?? -1, page);
  if (seen) {
    event.preventDefault();
    navigation.traverseTo(seen.key);
  }
}

export function startLinks(corner: Corner): Links {
  const [visit] = performance.getEntriesByType("navigation");
  const isNew = !(visit instanceof PerformanceNavigationTiming) || visit.type === "navigate";
  const asked = new URLSearchParams(location.search).get("lang");
  let lang = startingLang({ asked, remembered: remembered(), isNew }, navigator.languages);
  // Also when it came from the address, so the test results open and return in the same one.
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
  corner.results.addEventListener("click", (event) => goBackTo(event, new URL(corner.results.href)));
  // Back from the test results the page is as it was left, but the language may have changed there.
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
