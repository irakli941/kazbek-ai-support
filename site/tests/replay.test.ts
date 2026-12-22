import { readFile } from "node:fs/promises";
import { describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import {
  AFTER_VISITOR,
  dueQuestion,
  FIRST_AFTER,
  MOST_LIT,
  playedOne,
  REPLAYED,
  startReplay,
  stirred,
} from "../src/core/replay";
import { signsOf } from "../src/core/signs";
import { stopOf } from "../src/core/stops";
import { ARRIVING, type Happened, type Visit, visitAfter } from "../src/core/visit";
import { parseTold } from "../src/services/chatbot";

const TOLD: Told = {
  kind: "answer",
  text: "July to September.",
  lang: "en",
  searched: "",
  how: "typed",
  passages: [],
  refuseBelow: 0.003,
  model: undefined,
  seconds: 1,
};
const PLACE = { position: [0, 5, 0] as const, known: true };
const PLACES = { trail: [0, 0, 0], alpine: [1, 0, 0], summit: [2, 0, 0] } as const;

const replayed = (question: string): Happened => ({ kind: "replayed", question, told: TOLD, place: PLACE });
const all = (visit: Visit, ...happened: Happened[]): Visit => happened.reduce(visitAfter, visit);

describe("when Replay plays", () => {
  it("waits for quiet, then plays one every few seconds, round the list in the page's language", () => {
    const start = startReplay(10);
    expect(dueQuestion(start, 10 + FIRST_AFTER - 0.1, false, "en")).toBeUndefined();
    expect(dueQuestion(start, 10 + FIRST_AFTER, false, "ka")).toBe(REPLAYED.ka[0]);
    let replay = start;
    for (const question of [...REPLAYED.en, REPLAYED.en[0]]) {
      expect(dueQuestion(replay, replay.due, false, "en")).toBe(question);
      replay = playedOne(replay, replay.due);
      expect(dueQuestion(replay, replay.due - 0.1, false, "en")).toBeUndefined();
    }
  });

  it("never while a card is open", () => {
    expect(dueQuestion(startReplay(0), 1000, true, "en")).toBeUndefined();
  });

  it("waits longer after the visitor does something, and a later stir never brings it nearer", () => {
    const after = stirred(startReplay(0), 50);
    expect(after.due).toBe(50 + AFTER_VISITOR);
    expect(stirred({ ...after, due: 500 }, 60).due).toBe(500);
  });
});

describe("replayed lights", () => {
  it("stand on the mountain, marked, without opening the card", () => {
    const visit = all(ARRIVING, replayed("When?"));
    expect(visit.open).toBeUndefined();
    expect(
      signsOf(visit, PLACES)
        .filter(({ replay }) => replay)
        .map(({ key }) => key),
    ).toEqual(["asked:When?"]);
  });

  it(`keep at most ${MOST_LIT}: the oldest one that isn't open goes, and the open one keeps its card`, () => {
    const questions = Array.from({ length: MOST_LIT + 3 }, (_, index) => `q${index}`);
    const opened = all(ARRIVING, replayed("q0"), replayed("q1"), { kind: "asked", question: "q1" });
    expect(opened.open).toBe(1);
    const later = all(opened, ...questions.slice(2).map(replayed));
    const left = later.asked.map(({ question }) => question);
    expect(left).toHaveLength(MOST_LIT + 1);
    expect(left).toContain("q1");
    expect(left.at(-1)).toBe(questions.at(-1));
    expect(later.asked[later.open as number]?.question).toBe("q1");
  });

  it("never play a question the visitor already has, and leave the visitor's own questions alone", () => {
    const own = all(ARRIVING, { kind: "asked", question: "mine" }, { kind: "closed" });
    const after = all(own, replayed("mine"), ...Array.from({ length: 9 }, (_, index) => replayed(`r${index}`)));
    expect(after.asked[0]).toEqual({ question: "mine", reply: { kind: "waiting" } });
    expect(after.asked.filter(({ replay }) => replay)).toHaveLength(MOST_LIT);
  });
});

describe("the replayed questions", () => {
  it("have a saved answer in their language, and none is a stop's question", async () => {
    const saved = JSON.parse(await readFile(new URL("../public/saved/answers.json", import.meta.url), "utf8"));
    for (const lang of ["en", "ka"] as const) {
      expect(REPLAYED[lang].length).toBeGreaterThan(5);
      for (const question of REPLAYED[lang]) {
        expect([question, parseTold(saved[question]).lang, stopOf(question)]).toEqual([question, lang, undefined]);
      }
    }
  });
});

describe("a replayed question the visitor asks", () => {
  it("becomes theirs: no longer marked, and never leaves", () => {
    const visit = all(ARRIVING, replayed("helmet?"), { kind: "asked", question: "helmet?" }, { kind: "closed" });
    expect(visit.asked[0]).toEqual({ question: "helmet?", reply: { kind: "told", told: TOLD, place: PLACE } });
    const later = all(visit, ...Array.from({ length: 9 }, (_, index) => replayed(`r${index}`)));
    expect(later.asked[0]?.question).toBe("helmet?");
  });
});
