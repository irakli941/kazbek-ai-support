import { describe, expect, it } from "vitest";
import { WHOLE } from "../src/core/camera";
import { follow, frameDown, nightDown, placeAt, shareDown, upDown, wordsDown } from "../src/core/descent";

const RESULTS_AT = 1305;
const WAY = Array.from({ length: 101 }, (_, step) => step / 100);

function goesOneWay(values: readonly number[]): boolean {
  return values.every((value, index) => index === 0 || value >= (values[index - 1] ?? 0));
}

describe("how much of the way down is done", () => {
  it("is all of it from where the results begin, and never more", () => {
    expect(shareDown(0, RESULTS_AT)).toBe(0);
    expect(shareDown(RESULTS_AT, RESULTS_AT)).toBe(1);
    expect(shareDown(RESULTS_AT * 4, RESULTS_AT)).toBe(1);
  });

  it("is nothing while a phone bounces over the top, or before the page is laid out", () => {
    expect(shareDown(-80, RESULTS_AT)).toBe(0);
    expect(shareDown(300, 0)).toBe(0);
  });
});

describe("the mountain on the way down", () => {
  it("stands at the top exactly where it stood without a way down", () => {
    expect(frameDown(WHOLE, 0)).toEqual(WHOLE);
    expect(upDown(0.14, 0)).toBe(0.14);
    expect(nightDown(0)).toBe(0);
    expect(wordsDown(0)).toBe(1);
  });

  it("only sinks, steps back and darkens, from any height it starts at", () => {
    for (const up of [0, 0.14, 0.27]) {
      expect(goesOneWay(WAY.map((share) => -upDown(up, share)))).toBe(true);
    }
    expect(goesOneWay(WAY.map((share) => frameDown(WHOLE, share).distance))).toBe(true);
    expect(goesOneWay(WAY.map(nightDown))).toBe(true);
    expect(goesOneWay(WAY.map((share) => -wordsDown(share)))).toBe(true);
  });

  it("ends in the same place wherever it started", () => {
    expect(upDown(0.27, 1)).toBeCloseTo(upDown(0, 1), 10);
    expect(nightDown(1)).toBe(1);
  });

  it("has lost the first screen's words before the results are said to be there", () => {
    expect(WAY.filter((share) => placeAt(share) === "results").every((share) => wordsDown(share) === 0)).toBe(true);
  });
});

describe("following the scroll", () => {
  it("gets there, never past it, at any frame rate", () => {
    for (const seconds of [1 / 120, 1 / 60, 1 / 20, 0.1]) {
      const seen: number[] = [0];
      for (let past = 0; past < 1; past += seconds) {
        seen.push(follow(seen.at(-1) ?? 0, 0.8, seconds, false));
      }
      expect(goesOneWay(seen)).toBe(true);
      expect(seen.at(-1)).toBe(0.8);
    }
  });

  it("changes its place once for a visitor who asked for less motion", () => {
    const seen = WAY.map((goal) => follow(0, goal, 1 / 60, true));
    expect(new Set(seen)).toEqual(new Set([0, 1]));
    expect(goesOneWay(seen)).toBe(true);
  });
});
