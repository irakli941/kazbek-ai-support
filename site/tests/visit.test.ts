import { describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import {
  ARRIVING,
  checkQuestion,
  findAsked,
  formOf,
  type Happened,
  LONGEST_MESSAGE,
  LONGEST_QUESTION,
  needsAsking,
  type Visit,
  visitAfter,
} from "../src/core/visit";
import { seeded } from "./random";

const TOLD: Told = {
  kind: "answer",
  text: "Thirty days.",
  lang: "en",
  searched: "",
  how: "typed",
  passages: [],
  refuseBelow: 0.003,
  model: undefined,
  seconds: 1,
};

const PLACE = { position: [0, 5, 0] as const, known: true };

function told(question: string): Happened {
  return { kind: "told", question, told: TOLD, place: PLACE };
}

function asked(question: string): Happened {
  return { kind: "asked", question };
}

function all(visit: Visit, ...happened: Happened[]): Visit {
  return happened.reduce(visitAfter, visit);
}

describe("a question before it is sent", () => {
  it("loses the spaces around it", () => {
    expect(checkQuestion("  How long?\n")).toEqual({ ok: true, question: "How long?" });
  });

  it("is not sent when empty", () => {
    expect(checkQuestion(" \n\t ")).toEqual({ ok: false, why: "empty" });
  });

  it("is as long as the chatbot takes, counted as the chatbot counts", () => {
    expect(checkQuestion("ა".repeat(LONGEST_QUESTION)).ok).toBe(true);
    expect(checkQuestion("ა".repeat(LONGEST_QUESTION + 1))).toEqual({ ok: false, why: "long" });
    // Each of these is two units to the browser and one character to the chatbot.
    expect(checkQuestion("🏔".repeat(LONGEST_QUESTION)).ok).toBe(true);
  });
});

describe("a visit", () => {
  it("opens a question at once, and its answer fills the same card and light", () => {
    const waiting = all(ARRIVING, asked("How long?"));
    expect(waiting.open).toBe(0);
    expect(formOf(waiting.asked[0])).toBe("waiting");
    const answered = visitAfter(waiting, told("How long?"));
    expect(answered.open).toBe(0);
    expect(formOf(answered.asked[0])).toBe("answered");
  });

  it("lets a new press win, and a late answer still light its own light", () => {
    const two = all(ARRIVING, asked("first"), asked("second"), told("first"));
    expect(two.open).toBe(1);
    expect(two.asked.map(formOf)).toEqual(["answered", "waiting"]);
  });

  it("opens an answered question again without asking it again", () => {
    const answered = all(ARRIVING, asked("a"), told("a"), { kind: "closed" });
    expect(needsAsking(answered, "a")).toBe(false);
    const again = visitAfter(answered, asked("a"));
    expect(again.open).toBe(0);
    expect(again.asked).toEqual(answered.asked);
  });

  it("keeps a failed question unanswered, and asks it again when pressed", () => {
    const failed = all(ARRIVING, asked("a"), {
      kind: "failed",
      question: "a",
      failure: { kind: "limit", seconds: 840 },
    });
    expect(formOf(findAsked(failed, "a"))).toBe("waiting");
    expect(needsAsking(failed, "a")).toBe(true);
    expect(visitAfter(failed, asked("a")).asked).toEqual([{ question: "a", reply: { kind: "waiting" } }]);
  });

  it("shows the order agent in the same card, and an answer that comes meanwhile stays behind it", () => {
    const order = all(ARRIVING, asked("a"), { kind: "order" }, told("a"));
    expect(order.open).toBe("order");
    expect(formOf(order.asked[0])).toBe("answered");
  });

  it("ignores a reply nobody is waiting for", () => {
    expect(visitAfter(ARRIVING, told("late")).asked).toEqual([]);
    const answered = all(ARRIVING, asked("a"), told("a"));
    const late: Happened = { kind: "failed", question: "a", failure: { kind: "late" } };
    expect(visitAfter(answered, late).asked).toEqual(answered.asked);
  });
});

describe("a visit, whatever happens in whatever order", () => {
  it("has each question once, never loses an answer, and never opens what isn't there", () => {
    const random = seeded(77);
    const some = (): string => `q${Math.floor(random() * 12)}`;
    const kinds: (() => Happened)[] = [
      () => asked(some()),
      () => told(some()),
      () => ({ kind: "failed", question: some(), failure: { kind: "no-model" } }),
      () => ({ kind: "order" }),
      () => ({ kind: "stop", stop: "alpine" }),
      () => ({ kind: "closed" }),
    ];
    let visit: Visit = ARRIVING;
    let answers = 0;
    for (let i = 0; i < 2000; i++) {
      const pick = kinds[Math.floor(random() * kinds.length)] ?? kinds[0];
      visit = visitAfter(visit, pick?.() ?? { kind: "closed" });
      expect(new Set(visit.asked.map(({ question }) => question)).size).toBe(visit.asked.length);
      const now = visit.asked.filter(({ reply }) => reply.kind === "told").length;
      expect(now).toBeGreaterThanOrEqual(answers);
      answers = now;
      expect(typeof visit.open !== "number" || visit.open in visit.asked).toBe(true);
    }
    expect(answers).toBe(12);
  });
});

describe("a message to the order agent", () => {
  it("may be as long as the agent takes, which is more than the chatbot does", () => {
    expect(checkQuestion("a".repeat(LONGEST_MESSAGE), LONGEST_MESSAGE).ok).toBe(true);
    expect(checkQuestion("a".repeat(LONGEST_MESSAGE + 1), LONGEST_MESSAGE).ok).toBe(false);
  });
});
