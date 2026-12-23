// Scrolling down from the mountain into the test results: what the page does at each height.

import { follow, nightDown, type Place, placeAt, shareDown, wordsDown } from "../core/descent";
import { keepPlace, placeKept } from "./remembered";
import type { Results } from "./results";

interface Parts {
  readonly results: Results;
  readonly night: HTMLElement;
  // The first screen's own words.
  readonly opening: HTMLElement;
  // The corner's two links.
  readonly mountain: HTMLElement;
  readonly toResults: HTMLElement;
}

// A smaller move of the page than this is not a change of direction.
const TURNS = 6;
// The top corner of a phone leaves with the results' first lines.
const PAST = 40;
const LATER_VISITS: readonly NavigationTimingType[] = ["reload", "back_forward"];

function markCurrent(link: HTMLElement, isCurrent: boolean): void {
  if (isCurrent) {
    link.setAttribute("aria-current", "true");
  } else {
    link.removeAttribute("aria-current");
  }
}

// Goes there, or as far as the page is long, until it is long enough: the results come bit by bit, and a
// table that was open is closed now. Whoever moves or presses something stays where that takes them.
function goWhenLong(down: number): void {
  const page = document.documentElement;
  const over = new AbortController();
  const grown = new ResizeObserver(() => {
    scrollTo({ top: down, behavior: "instant" });
    if (page.scrollHeight >= down + innerHeight) {
      over.abort();
    }
  });
  over.signal.addEventListener("abort", () => grown.disconnect());
  for (const kind of ["wheel", "touchstart", "pointerdown", "keydown"]) {
    addEventListener(kind, () => over.abort(), { signal: over.signal, passive: true });
  }
  grown.observe(document.body);
}

// The page doesn't scroll while a field on it has the focus (descent.css), and a phone's own way to close
// the keyboard leaves the focus there.
function leaveFieldOnTouch(): void {
  const leave = ({ type, target }: Event): void => {
    const field = document.querySelector<HTMLElement>(".bar input:focus");
    const isOnField = target instanceof Element && target.closest(".bar form") !== null;
    if (type === "touchmove" || !isOnField) {
      field?.blur();
    }
  };
  addEventListener("touchstart", leave, { passive: true });
  addEventListener("touchmove", leave, { passive: true });
}

export class Descent {
  readonly #parts: Parts;
  // How much of the way down is done, as the mountain shows it.
  share = 0;
  place: Place = "mountain";
  #before = 0;
  #isDriven = false;
  #isAsked = false;

  constructor(parts: Parts) {
    this.#parts = parts;
    addEventListener("scroll", this.#scrolled, { passive: true });
    for (const kind of ["pointerenter", "focus", "touchstart"]) {
      parts.toResults.addEventListener(kind, this.#load, { passive: true });
    }
    if (matchMedia("(pointer: coarse)").matches) {
      leaveFieldOnTouch();
    }
    this.#returnToPlace();
    // An address or a click may have led down before this program was here to see it.
    if (scrollY > 0 || location.hash === "#results") {
      this.#load();
      this.#scrolled();
    }
  }

  // Once a frame, before the mountain is drawn. Says whether any of the mountain is in sight.
  readonly frame = (seconds: number, calm: boolean): boolean => {
    this.#isDriven = true;
    this.share = follow(this.share, this.#goal(), seconds, calm);
    this.#show(this.share);
    return !this.#parts.results.coversAll;
  };

  readonly #show = (share: number): void => {
    this.#parts.night.style.opacity = String(nightDown(share));
    this.#parts.opening.style.opacity = String(wordsDown(share));
  };

  readonly #goal = (): number => shareDown(scrollY, this.#parts.results.top);

  readonly #load = (): void => {
    if (!this.#isAsked) {
      this.#isAsked = true;
      this.#parts.results.load().then(this.#mark, reportError);
    }
  };

  readonly #scrolled = (): void => {
    if (scrollY > 0) {
      this.#load();
    }
    this.#mark();
    // Without a moving mountain nothing asks for frames.
    if (!this.#isDriven) {
      this.#show(this.#goal());
    }
    const { classList } = document.body;
    classList.toggle("past", scrollY > this.#parts.results.top + PAST);
    if (Math.abs(scrollY - this.#before) >= TURNS) {
      classList.toggle("rising", scrollY < this.#before);
      this.#before = scrollY;
    }
  };

  readonly #mark = (): void => {
    const { results, mountain, toResults } = this.#parts;
    this.place = placeAt(this.#goal());
    const isThere = this.place === "results";
    results.here(isThere);
    document.body.classList.toggle("away", this.place !== "mountain");
    markCurrent(mountain, !isThere);
    markCurrent(toResults, isThere);
  };

  // The browser puts a reloaded page back where it was, but the results aren't there yet to scroll to.
  readonly #returnToPlace = (): void => {
    addEventListener("pagehide", () => keepPlace(scrollY));
    const [visit] = performance.getEntriesByType("navigation");
    const down = placeKept();
    if (visit instanceof PerformanceNavigationTiming && LATER_VISITS.includes(visit.type) && down > 0) {
      this.#load();
      goWhenLong(down);
    }
  };
}
