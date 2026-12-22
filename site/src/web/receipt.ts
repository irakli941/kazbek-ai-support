// The refund as a paper receipt. The visitor is the shop here, and signs with a swipe: the ink
// follows the finger. A plain button does the same for a keyboard and a screen reader.

import markUrl from "../../../store/brand/mark-black.svg";
import type { Refund } from "../core/desk";
import type { DeskWords } from "../core/desk-words";
import { share, signs } from "../core/swipe";
import { button, el, icon, svg } from "./elements";

export interface ReceiptDoes {
  readonly approve: () => void;
  readonly decline: () => void;
}

const HANDLE_PX = 40;
// The speed of letting go is measured over this last moment.
const RECENT_MS = 80;
// A name nobody can read, in one stroke.
const INK =
  "M6 34c10-22 20-30 22-22s-14 30-8 30 14-26 20-26-6 22 0 22 10-20 16-20-4 18 2 18 12-28 20-30-8 32-2 30 10-16 18-16 0 14 8 14 14-12 24-14 22 8 44 2";

interface Point {
  readonly x: number;
  readonly at: number;
}

function speedOf(points: readonly Point[], now: number): number {
  const recent = points.filter((point) => now - point.at <= RECENT_MS);
  const [first] = recent;
  const last = recent.at(-1);
  return first && last && last.at > first.at ? (last.x - first.x) / (last.at - first.at) : 0;
}

function track(words: DeskWords, paper: HTMLElement, signed: () => void): HTMLElement {
  const handle = el("i", {}, icon("go"));
  const made = el("div", { class: "swipe", "aria-hidden": "true" }, el("span", {}, words.receipt.swipe), handle);
  let from: number | undefined;
  let points: Point[] = [];
  const length = (): number => made.clientWidth - HANDLE_PX - 8;
  const show = (part: number): void => paper.style.setProperty("--signed", String(part));
  made.addEventListener("pointerdown", (event) => {
    if (from !== undefined || !event.isPrimary || event.button !== 0) {
      return;
    }
    from = event.clientX;
    points = [{ x: event.clientX, at: event.timeStamp }];
    made.setPointerCapture(event.pointerId);
    paper.classList.add("signing");
  });
  made.addEventListener("pointermove", (event) => {
    if (from !== undefined && event.isPrimary) {
      points = [...points.slice(-20), { x: event.clientX, at: event.timeStamp }];
      show(share({ at: event.clientX - from, length: length() }));
    }
  });
  const letGo = (event: PointerEvent, counts: boolean): void => {
    if (from === undefined || !event.isPrimary) {
      return;
    }
    const swipe = { at: event.clientX - from, length: length(), speed: speedOf(points, event.timeStamp) };
    from = undefined;
    paper.classList.remove("signing");
    const done = counts && signs(swipe);
    show(done ? 1 : 0);
    if (done) {
      signed();
    }
  };
  made.addEventListener("pointerup", (event) => letGo(event, true));
  made.addEventListener("pointercancel", (event) => letGo(event, false));
  return made;
}

export function receipt(refund: Refund, words: DeskWords, does: ReceiptDoes): HTMLElement {
  const says = words.receipt;
  const row = (name: string, value: string, kind = ""): HTMLElement =>
    el("div", { class: kind }, el("dt", {}, name), el("dd", {}, value));
  const paper = el("section", { class: "receipt paper", "aria-label": says.title, tabindex: -1 });
  // Signed once: whatever is pressed after that does nothing.
  const once = (decide: () => void) => (): void => {
    if (!paper.classList.contains("decided")) {
      paper.classList.add("decided");
      decide();
    }
  };
  const approve = once(does.approve);
  const signature = svg(
    "svg",
    { viewBox: "0 0 190 48", class: "ink", "aria-hidden": "true" },
    svg("path", { d: INK, pathLength: 1 }),
  );
  paper.append(
    el("header", {}, el("img", { src: markUrl, alt: "" }), el("h2", {}, says.title)),
    el("p", {}, says.role),
    el(
      "dl",
      {},
      row(says.order, refund.order),
      row(says.why, says.cause[refund.why]),
      row(says.back, refund.amount, "sum"),
    ),
    signature,
    track(words, paper, approve),
    el(
      "footer",
      {},
      button(
        { class: "link" },
        () => {
          paper.style.setProperty("--signed", "1");
          approve();
        },
        says.approve,
      ),
      button({ class: "link" }, once(does.decline), says.decline),
    ),
    el("small", {}, says.demo),
  );
  return paper;
}
