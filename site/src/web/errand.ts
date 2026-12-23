// The order agent in the card, and the refund to sign.

import type { Lang } from "../core/answer";
import { deskScreen, type Errand, NO_ERRAND, news, paperFor, settled, unsent } from "../core/desk";
import { DESK_WORDS, type DeskWords } from "../core/desk-words";
import { checkQuestion, LONGEST_MESSAGE } from "../core/visit";
import { WORDS } from "../core/words";
import type { Desk } from "../services/desk";
import { DeskError } from "../services/desk-error";
import { cardHead } from "./answer-card";
import { createField, nameField } from "./ask-bar";
import { el, keepingFocus } from "./elements";
import { orderTalk } from "./order-card";
import { receipt } from "./receipt";

const LOOK_AGAIN_MS = 1000;
// After this long the card says that the agent is still at it.
const SLOW_AFTER_MS = 8000;
// How long a signed receipt stays, so the signature is seen.
const SIGNED_STAYS_MS = 1400;

export interface ErrandParts {
  readonly desk: Desk;
  readonly lang: () => Lang;
  // The words on the light, which the visitor says by pressing it.
  readonly opening: () => string;
  readonly close: () => void;
  // Something new is known.
  readonly changed: () => void;
}

export class OrderErrand {
  readonly card = el("article", { class: "answer-open order-open" });
  readonly receipt = el("div", { class: "receipt-place" });
  readonly #parts: ErrandParts;
  readonly #head = el("div");
  readonly #talk = el("div", { class: "talk-place", tabindex: -1 });
  readonly #field = createField((typed) => this.#typed(typed));
  #errand: Errand = NO_ERRAND;
  // Counts the steps. A look that a later step has overtaken says nothing new.
  #step = 0;
  #timer: ReturnType<typeof setTimeout> | undefined;
  #slow: ReturnType<typeof setTimeout> | undefined;
  // The last thing the talk was scrolled to.
  #newest = "";
  // The refund whose paper is on the page, and the language it is written in.
  #paper = "";

  constructor(parts: ErrandParts) {
    this.#parts = parts;
    this.#field.input.maxLength = LONGEST_MESSAGE;
    this.card.append(this.#head, this.#talk, this.#field.form);
  }

  readonly news = (): string => news(this.#errand, this.#words());
  readonly isSettled = (): boolean => settled(this.#errand);

  // Pressing the light a second time goes on where the talk stopped.
  readonly begin = (): void => {
    this.write();
    if (!(this.#errand.chat || this.#errand.sending)) {
      this.#start();
    }
  };

  readonly write = (): void => {
    const words = this.#words();
    const screen = deskScreen(this.#errand, words);
    const title = el("div", {}, el("h2", {}, words.title), el("p", { class: "about" }, words.about));
    keepingFocus(
      [this.#head],
      () => this.#head.replaceChildren(cardHead(title, words.close, this.#parts.close)),
      () => this.#head.querySelector("button"),
    );
    const held = document.activeElement?.getAttribute("data-key");
    const does = { say: this.#offer, confirm: this.#confirm, retry: this.#retry };
    const scrolled = this.#talk.scrollTop;
    keepingFocus(
      [this.#talk],
      () => this.#talk.replaceChildren(...orderTalk(screen, words, does)),
      () =>
        this.#talk.querySelector<HTMLElement>(`[data-key="${held}"]`) ??
        this.#talk.querySelector<HTMLElement>("[data-key=question]") ??
        // Not the field: on a phone that would bring up the keys over the talk.
        this.#talk,
    );
    this.#talk.scrollTo({ top: scrolled });
    nameField(this.#field, words.placeholder, words.fieldLabel, WORDS[this.#parts.lang()].send);
    this.#field.submit.disabled = screen.busy;
    this.#writeReceipt();
  };

  readonly #words = (): DeskWords => DESK_WORDS[this.#parts.lang()];

  // Looks before it speaks: after a lost reply the words may have arrived, and they are said once.
  readonly #start = (): void => {
    const { desk, lang, opening } = this.#parts;
    this.#do(async () => !unsent(await desk.look(lang())) || desk.say(opening(), lang())).catch(reportError);
  };

  readonly #typed = (typed: string): void => {
    const checked = checkQuestion(typed, LONGEST_MESSAGE);
    if (checked.ok) {
      this.#say(checked.question).then((taken) => {
        if (taken) {
          this.#field.input.value = "";
        }
      }, reportError);
    }
  };

  readonly #say = (text: string): Promise<boolean> => this.#do(() => this.#parts.desk.say(text, this.#parts.lang()));

  readonly #offer = (text: string): void => {
    this.#say(text).catch(reportError);
  };

  readonly #confirm = (agree: boolean): void => {
    this.#do(() => this.#parts.desk.confirm(agree, this.#parts.lang())).catch(reportError);
  };

  readonly #retry = (how: "look" | "again" | "restart"): void => {
    if (how === "again") {
      this.#do(() => this.#parts.desk.again(this.#parts.lang())).catch(reportError);
      return;
    }
    if (how === "restart") {
      this.#parts.desk.forget();
      this.#errand = NO_ERRAND;
    }
    this.#start();
  };

  readonly #writeReceipt = (): void => {
    const refund = paperFor(this.#errand, this.#paper !== "");
    const written = refund ? `${refund.id} ${this.#parts.lang()}` : "";
    if (written === this.#paper) {
      return;
    }
    this.#paper = written;
    if (!refund) {
      this.#takeAway();
      return;
    }
    const decide = (approve: boolean) => (): void => {
      this.#do(() => this.#parts.desk.decide(refund.id, approve)).then((done) => {
        // The paper comes back to be signed again if the signature didn't arrive.
        this.#paper = done ? this.#paper : "";
        this.#writeReceipt();
      }, reportError);
    };
    const paper = receipt(refund, this.#words(), { approve: decide(true), decline: decide(false) });
    this.receipt.replaceChildren(paper);
    // Whoever got here with the keyboard goes on from the paper, not from its button: a key still
    // held down must not sign it.
    if (this.card.contains(document.activeElement)) {
      paper.focus({ preventScroll: true });
    }
  };

  readonly #takeAway = (): void => {
    const { firstElementChild: signed } = this.receipt;
    if (this.receipt.contains(document.activeElement)) {
      this.#talk.focus({ preventScroll: true });
    }
    signed?.classList.add("leaving");
    // A signature that didn't arrive isn't left to be seen.
    setTimeout(() => signed?.remove(), this.#errand.trouble ? 0 : SIGNED_STAYS_MS);
  };

  readonly #set = (change: Partial<Errand>): void => {
    this.#errand = { ...this.#errand, ...change };
    this.write();
    this.#showNewest();
    this.#parts.changed();
  };

  // Only when there is something new, so a visitor who reads further up stays there.
  readonly #showNewest = (): void => {
    const { says, question, said } = deskScreen(this.#errand, this.#words());
    const newest = JSON.stringify([says, question, said.length]);
    if (newest !== this.#newest) {
      this.#talk.scrollTo({ top: this.#talk.scrollHeight });
    }
    this.#newest = newest;
  };

  // One step at a time, and after each the agent's own account of where things stand. Gives back
  // whether the step was taken, even when the look after it fails.
  readonly #do = async (step: () => Promise<unknown>): Promise<boolean> => {
    if (this.#errand.sending) {
      return false;
    }
    clearTimeout(this.#timer);
    this.#step += 1;
    clearTimeout(this.#slow);
    this.#slow = setTimeout(() => {
      if (deskScreen(this.#errand, this.#words()).busy) {
        this.#set({ isSlow: true });
      }
    }, SLOW_AFTER_MS);
    this.#set({ sending: true, trouble: undefined, isSlow: false });
    let taken = false;
    try {
      taken = (await step()) !== false;
    } catch (error) {
      this.#failed(error);
      return false;
    }
    await this.#look();
    return taken;
  };

  readonly #look = async (): Promise<void> => {
    const step = this.#step;
    try {
      const chat = await this.#parts.desk.look(this.#parts.lang());
      if (step !== this.#step) {
        return;
      }
      // Building the talk again for nothing could swallow a press on it.
      if (this.#errand.sending || JSON.stringify(chat) !== JSON.stringify(this.#errand.chat)) {
        this.#set({ chat, sending: false, trouble: undefined });
      }
      if (chat.state === "working") {
        this.#timer = setTimeout(() => this.#look().catch(reportError), LOOK_AGAIN_MS);
      }
    } catch (error) {
      if (step === this.#step) {
        this.#failed(error);
      }
    }
  };

  readonly #failed = (error: unknown): void => {
    if (!(error instanceof DeskError)) {
      reportError(error);
    }
    const trouble = error instanceof DeskError ? error.trouble : ({ kind: "broken", why: "" } as const);
    this.#set({ sending: false, trouble });
  };
}
