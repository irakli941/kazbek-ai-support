// Asking on the mountain: three stops on the way up have questions ready, a field takes any other,
// and one card at the side shows them all. The order agent opens in the same card.

import "./asking.css";
import type { Lang } from "../core/answer";
import { type Form, placeLight } from "../core/lights";
import { dueQuestion, playedOne, type Replay, startReplay, stirred } from "../core/replay";
import { layWay, type Way } from "../core/route";
import { type Sign, signsOf } from "../core/signs";
import { langOf, REFUND, type Ready, STOPS, type StopId } from "../core/stops";
import { type Switches, underFor } from "../core/switches";
import { type View, viewOf } from "../core/view";
import {
  ARRIVING,
  checkQuestion,
  findAsked,
  formOf,
  formOfReady,
  type Happened,
  needsAsking,
  openStop,
  type Visit,
  visitAfter,
} from "../core/visit";
import { WORDS, type Words } from "../core/words";
import { answerFromSaved, ask, savedTold } from "../services/chatbot";
import { Desk } from "../services/desk";
import { loadRoute } from "../services/route-file";
import { AskBar } from "./ask-bar";
import { Card, type Open } from "./card";
import { el } from "./elements";
import { OrderErrand } from "./errand";
import type { Links } from "./links";
import { LiveRow } from "./live";
import { type Lit, type MountainParts, OnMountain } from "./on-mountain";
import { Room } from "./room";
import type { StopShown } from "./stop-card";

export interface AskingParts extends MountainParts {
  readonly credit: HTMLElement;
  readonly opening: HTMLElement;
  readonly links: Links;
  readonly switches: Switches;
}

export async function startAsking(parts: AskingParts): Promise<Asking> {
  if (!parts.switches.testing) {
    answerFromSaved(parts.switches.chat);
  }
  const route = await loadRoute();
  const { text, url } = route.credit;
  parts.credit.append(el("a", { href: url, rel: "noreferrer" }, text));
  return new Asking(parts, layWay(parts.relief, route));
}

export class Asking {
  readonly #parts: AskingParts;
  readonly #on: OnMountain;
  readonly #bar: AskBar;
  readonly #errand: OrderErrand;
  readonly #desk = new Desk();
  readonly #card: Card;
  readonly #room: Room;
  #lang: Lang;
  #visit: Visit = ARRIVING;
  #hasAgent = false;
  #replay: Replay;
  readonly #live = new LiveRow(() => ({ relief: this.#parts.relief, on: this.#on, visit: this.#visit }));

  constructor(parts: AskingParts, way: Way) {
    this.#parts = parts;
    this.#replay = startReplay(parts.showing.seconds);
    this.#lang = parts.links.lang();
    parts.links.onSpeak(this.#speak);
    this.#bar = new AskBar(parts.credit, this.#typed);
    this.#on = new OnMountain(parts, way, this.#pick, this.#bar.element);
    this.#bar.element.querySelector(".under")?.after(this.#live.element);
    this.#errand = new OrderErrand({
      desk: this.#desk,
      lang: () => this.#lang,
      opening: () => REFUND.words[this.#lang],
      close: () => this.#close(),
      changed: () => this.#write(),
    });
    this.#card = new Card({
      errand: this.#errand,
      lang: () => this.#lang,
      words: () => this.#words(),
      send: (question) => this.#send(question),
      press: (ready) => this.#press(ready),
      goTo: (stop) => this.#goToStop(stop),
      close: () => this.#close(),
    });
    const { element, news } = this.#card;
    this.#room = new Room(parts.stage, parts.mountain, element);
    parts.opening.append(this.#bar.element);
    // Before the test results, so the keyboard reaches them first.
    parts.opening.before(this.#on.element);
    parts.opening.after(element, this.#errand.receipt, news);
    document.body.classList.add("asking");
    this.#listen();
    this.#write();
    // Nothing can be typed: the field and "Ask again without it" are hidden.
    document.body.classList.toggle("saved", !parts.switches.chat);
    this.#findAgent().catch(reportError);
    if (parts.switches.live) {
      this.#live.start();
    }
  }

  // Once a frame, after the view has moved.
  readonly frame = (step: number, calm: boolean): void => {
    this.#playIfDue();
    const edge = this.#room.frame({
      isOpen: this.#visit.open !== undefined,
      down: this.#parts.showing.down,
      step,
      calm,
    });
    this.#on.frame(this.#visit.reached, { step, calm, edge });
  };

  readonly #playIfDue = (): void => {
    const now = this.#parts.showing.seconds;
    const isBusy = this.#visit.open !== undefined || this.#parts.descent.place !== "mountain";
    const question = dueQuestion(this.#replay, now, isBusy, this.#lang);
    if (question !== undefined) {
      this.#replay = playedOne(this.#replay, now);
      this.#play(question, this.#replay).catch(reportError);
    }
  };

  readonly #play = async (question: string, playing: Replay): Promise<void> => {
    const told = await savedTold(question);
    // The answers can take a while the first time; by then the visitor may have done something.
    const isStill = this.#replay === playing && this.#visit.open === undefined && langOf(question) === this.#lang;
    // A light leaving from under the pointer or the keyboard would lose the visitor's place.
    const isHeld = document.querySelector(".sign.replayed:is(.pointed, :focus)") !== null;
    if (told && isStill && !isHeld) {
      const place = placeLight(this.#parts.relief, told, question, Object.values(this.#on.places));
      this.#happen({ kind: "replayed", question, told, place });
    }
  };

  readonly #listen = (): void => {
    for (const kind of ["pointerdown", "pointermove", "keydown", "wheel", "focusin"]) {
      document.addEventListener(kind, () => {
        this.#replay = stirred(this.#replay, this.#parts.showing.seconds);
      });
    }
    document.addEventListener("keydown", (event) => {
      // Among the test results Escape closes what is open there.
      if (event.key === "Escape" && this.#parts.descent.place === "mountain") {
        this.#close();
      }
    });
  };

  // The refund shows only where there is an agent to ask. One that didn't answer yet is looked for
  // again at each stop.
  readonly #findAgent = async (): Promise<void> => {
    this.#hasAgent ||= this.#parts.switches.agent && (await this.#desk.isThere());
    this.#write();
  };

  readonly #words = (): Words => WORDS[this.#lang];

  readonly #shownAt = (stop: StopId): StopShown => ({
    stop,
    questions: STOPS[stop].questions
      .filter(({ asks }) => this.#hasAgent || asks === "shop")
      .map((ready) => ({ ready, form: formOfReady(this.#visit, ready, this.#errand.isSettled()) })),
  });

  readonly #open = (): Open | undefined => {
    const { open, asked } = this.#visit;
    if (typeof open === "number") {
      return asked[open];
    }
    return open === undefined || open === "order" ? open : this.#shownAt(open);
  };

  readonly #lit = (): readonly Lit[] =>
    signsOf(this.#visit, this.#on.places).map((sign) => ({ ...sign, form: this.#formOf(sign) }));

  readonly #pick = ({ at }: Sign): void => {
    if ("stop" in at) {
      this.#goToStop(at.stop);
    } else {
      this.#send(at.question);
      this.#card.focus();
    }
  };

  readonly #goToStop = (stop: StopId): void => {
    this.#happen({ kind: "stop", stop });
    this.#findAgent().catch(reportError);
    this.#card.focus();
  };

  readonly #press = ({ asks, words }: Ready): void => {
    if (asks === "order") {
      this.#happen({ kind: "order" });
      this.#errand.begin();
    } else {
      this.#send(words[this.#lang]);
    }
    this.#card.focus();
  };

  readonly #typed = (typed: string): void => {
    const checked = checkQuestion(typed);
    this.#bar.say(!checked.ok && checked.why === "long" ? this.#words().tooLong : "");
    if (checked.ok) {
      this.#bar.clear();
      this.#send(checked.question);
    }
  };

  readonly #send = (question: string): void => {
    const asks = needsAsking(this.#visit, question);
    this.#happen({ kind: "asked", question });
    if (asks) {
      this.#ask(question).catch(reportError);
    }
  };

  readonly #ask = async (question: string): Promise<void> => {
    const asked = await ask({ question });
    if (asked.kind === "told") {
      const place = placeLight(this.#parts.relief, asked.told, question, Object.values(this.#on.places));
      this.#happen({ kind: "told", question, told: asked.told, place });
      return;
    }
    // Only a question that leaves a passage out can be answered "gone".
    this.#happen({ kind: "failed", question, failure: asked.kind === "gone" ? { kind: "no-model" } : asked });
  };

  readonly #happen = (happened: Happened): void => {
    const { open } = this.#visit;
    this.#visit = visitAfter(this.#visit, happened);
    this.#write();
    // A typed question has no light to go to until its answer is here.
    const isAnswered =
      happened.kind === "told" && typeof open === "number" && this.#visit.asked[open]?.question === happened.question;
    if (this.#visit.open !== open || isAnswered) {
      const light = this.#lit().find(({ chosen }) => chosen);
      this.#goTo(viewOf(openStop(this.#visit), light?.position));
    }
  };

  readonly #goTo = (view: View): void => {
    const { showing } = this.#parts;
    showing.heading = view;
    showing.framing = view.frame;
    showing.still = this.#visit.open !== undefined;
  };

  readonly #close = (): void => {
    if (this.#visit.open === undefined) {
      return;
    }
    const chosen = this.#lit().find((each) => each.chosen);
    const held = this.#card.holdsFocus() || this.#errand.receipt.contains(document.activeElement);
    this.#happen({ kind: "closed" });
    const sign = chosen && this.#on.nameOf(chosen.key);
    if (held && sign) {
      sign.focus({ preventScroll: true });
    } else if (held) {
      this.#bar.focus();
    }
  };

  readonly #speak = (lang: Lang): void => {
    this.#lang = lang;
    this.#errand.write();
    this.#write();
  };

  readonly #write = (): void => {
    const words = this.#words();
    this.#parts.stage.setAttribute("aria-label", words.stage);
    this.#bar.write(words, underFor(this.#parts.switches, words));
    this.#live.write(words.live);
    this.#on.write(this.#lit(), this.#lang, words.stops, words.replay);
    document.body.classList.toggle("has-card", this.#visit.open !== undefined);
    document.body.classList.toggle("has-order", this.#visit.open === "order");
    this.#card.show(this.#open(), openStop(this.#visit));
  };

  // A stop's light is answered when all its questions are.
  readonly #formOf = ({ at }: Sign): Form => {
    if ("question" in at) {
      return formOf(findAsked(this.#visit, at.question));
    }
    return this.#shownAt(at.stop).questions.every(({ form }) => form !== "waiting") ? "answered" : "waiting";
  };
}
