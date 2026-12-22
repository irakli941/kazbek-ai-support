// The talk with the order agent as the card shows it: what was said, the change it asks to
// confirm, and the refunds it asked the shop for.

import type { DeskScreen } from "../core/desk";
import type { DeskWords } from "../core/desk-words";
import { langOf } from "../core/stops";
import { button, el, icon } from "./elements";

export interface OrderDoes {
  readonly say: (text: string) => void;
  readonly confirm: (agree: boolean) => void;
  readonly retry: (how: NonNullable<DeskScreen["retry"]>) => void;
}

function question(asked: string, words: DeskWords, does: OrderDoes): HTMLElement {
  return el(
    "div",
    { class: "confirm", "data-key": "question", tabindex: -1 },
    el("h3", {}, words.confirmTitle),
    el("p", { lang: langOf(asked) }, asked),
    el("p", { class: "quiet" }, words.unasked),
    button({ class: "button", "data-key": "confirm" }, () => does.confirm(true), words.confirm),
    button({ class: "button quiet", "data-key": "leave" }, () => does.confirm(false), words.leave),
  );
}

function talk(screen: DeskScreen, words: DeskWords): HTMLElement {
  return el(
    "ol",
    { class: "talk" },
    ...screen.said.map((line) =>
      el(
        "li",
        { class: line.who, lang: langOf(line.text) },
        ...(line.who === "shop" ? [el("b", {}, words.shop)] : []),
        line.text,
      ),
    ),
  );
}

function refunds(screen: DeskScreen): HTMLElement {
  return el(
    "ul",
    { class: "refunds" },
    ...screen.rows.map((row) =>
      el("li", {}, icon("receipt"), el("b", {}, row.order), el("span", {}, row.status), el("strong", {}, row.amount)),
    ),
  );
}

export function orderTalk(screen: DeskScreen, words: DeskWords, does: OrderDoes): HTMLElement[] {
  const made: HTMLElement[] = [talk(screen, words)];
  if (screen.rows.length > 0) {
    made.push(refunds(screen));
  }
  if (screen.question) {
    made.push(question(screen.question, words, does));
  }
  if (screen.offers.length > 0) {
    const offer = (text: string, index: number): HTMLElement =>
      el(
        "li",
        {},
        button({ "data-key": `offer-${index}` }, () => does.say(text), text),
      );
    made.push(el("ul", { class: "offers" }, ...screen.offers.map(offer)));
  }
  if (screen.says) {
    made.push(el("p", { class: screen.retry ? "says-now" : "says-now waiting" }, screen.says));
  }
  const { retry } = screen;
  if (retry) {
    const name = retry === "restart" ? words.restart : words.retry;
    made.push(button({ class: "button quiet", "data-key": "retry" }, () => does.retry(retry), name));
  }
  return made;
}
