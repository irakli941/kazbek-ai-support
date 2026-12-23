import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import { startingLang } from "../src/core/lang";
import { pieces } from "../src/core/pieces";
import { cardOf, type Extras, NO_EXTRAS, type WhyShown } from "../src/core/screen";
import type { Asked } from "../src/core/visit";
import { WORDS } from "../src/core/words";
import { parseTold } from "../src/services/chatbot";

function saved(name: string): Told {
  return parseTold(JSON.parse(readFileSync(new URL(`replies/${name}.json`, import.meta.url), "utf8")));
}

function answered(question: string, told: Told): Asked {
  return { question, reply: { kind: "told", told, place: { position: [0, 5, 0], known: told.kind === "answer" } } };
}

const COST = /^\d pages?, \d+\.\d s/u;

describe("an answer in pieces", () => {
  it("keeps every word and turns each [n] into a source mark", () => {
    expect(pieces("Thirty days [1]. Sixty for members [12].")).toEqual([
      { kind: "text", text: "Thirty days " },
      { kind: "source", number: 1 },
      { kind: "text", text: ". Sixty for members " },
      { kind: "source", number: 12 },
      { kind: "text", text: "." },
    ]);
  });

  it("leaves other brackets as words", () => {
    expect(pieces("Sizes [S, M] and [123].")).toEqual([{ kind: "text", text: "Sizes [S, M] and [123]." }]);
  });

  it("is nothing for an empty answer", () => {
    expect(pieces("")).toEqual([]);
  });
});

describe("the language a visit starts in", () => {
  it("follows the address before anything else", () => {
    expect(startingLang({ asked: "ka", remembered: "en", isNew: true }, ["en-GB"])).toBe("ka");
  });

  it("then what was chosen before", () => {
    expect(startingLang({ asked: null, remembered: "en", isNew: true }, ["ka-GE"])).toBe("en");
  });

  it("puts the remembered one first on a reload and on the way back, and still falls back to the address", () => {
    expect(startingLang({ asked: "en", remembered: "ka", isNew: false }, ["en-GB"])).toBe("ka");
    expect(startingLang({ asked: "ka", remembered: null, isNew: false }, ["en-GB"])).toBe("ka");
  });

  it("then the browser, and English when the browser has no Georgian", () => {
    expect(startingLang({ asked: null, remembered: null, isNew: true }, ["de", "ka-GE"])).toBe("ka");
    expect(startingLang({ asked: "fr", remembered: "xx", isNew: true }, ["de"])).toBe("en");
  });
});

describe("the card of a question", () => {
  it("shows the question in its own language, and that the answer is on its way", () => {
    const shown = cardOf({ question: "რამდენ დღეში მოვა?", reply: { kind: "waiting" } }, NO_EXTRAS, WORDS.en);
    expect(shown).toMatchObject({ questionLang: "ka", says: WORDS.en.waiting, canRetry: false, answer: undefined });
  });

  it("shows an answer with its sources, what it cost and why", () => {
    const told = saved("returns-en");
    const { answer } = cardOf(answered("How many days?", told), { ...NO_EXTRAS, whyOpen: true }, WORDS.en);
    const sources = answer?.pieces.flatMap((piece) => (piece.kind === "source" ? [piece.number] : []));
    expect(sources).toEqual([1, 1, 2, 3]);
    expect(answer?.small).toMatch(COST);
    expect(answer?.why.open).toBe(true);
    expect(answer?.why.rows).toHaveLength(told.passages.length);
    const cited = answer?.why.rows.filter((row) => row.mark !== undefined) ?? [];
    expect(cited.every((row) => row.canLeaveOut)).toBe(true);
    expect(answer?.why.rows.every((row) => row.share >= 0 && row.share <= 1)).toBe(true);
  });

  it("says no model was asked when the pages had nothing", () => {
    const told = saved("unknown-en");
    const { answer } = cardOf(answered("Wi-Fi?", told), NO_EXTRAS, WORDS.en);
    expect(answer?.small).toBe("");
    expect(answer?.why.foot).toBe(WORDS.en.refused(told.refuseBelow));
  });

  it("says what went wrong in the page's language, and lets the visitor try again", () => {
    const failed = {
      question: "How long?",
      reply: { kind: "failed", failure: { kind: "limit", seconds: 90 } },
    } as const;
    expect(cardOf(failed, NO_EXTRAS, WORDS.en).says).toContain("2 minutes");
    expect(cardOf(failed, NO_EXTRAS, WORDS.ka)).toMatchObject({ canRetry: true, answer: undefined });
    expect(cardOf(failed, NO_EXTRAS, WORDS.ka).says).toContain("2 წუთში");
  });
});

describe("an answer without one of its passages", () => {
  it("shows the same question asked again", () => {
    const told = saved("returns-en");
    const [first] = told.passages;
    const id = first?.id ?? "";
    const why = (without: Extras["without"]): WhyShown | undefined =>
      cardOf(answered("How many days?", told), { whyOpen: true, without }, WORDS.en).answer?.why;
    expect(why({ id, kind: "waiting" })?.without?.says).toBe(WORDS.en.waiting);
    expect(why({ id, kind: "waiting" })?.rows.some((row) => row.canLeaveOut)).toBe(false);
    expect(why({ id, kind: "gone" })?.without).toMatchObject({
      heading: WORDS.en.without(first?.title ?? ""),
      says: WORDS.en.gone,
    });
    expect(why({ id, kind: "told", told })?.without?.pieces.length).toBeGreaterThan(0);
  });
});
