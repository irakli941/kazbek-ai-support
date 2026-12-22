import { describe, expect, it } from "vitest";
import { measureAgain, type Pace, paced, startPace } from "../src/core/pace";
import { seeded } from "./random";

// Draws for some seconds; `cost` gives a frame's milliseconds from the share of the pixels drawn.
function drawn(seconds: number, cost: (share: number) => number, from = startPace()): Pace {
  let pace = from;
  for (let spent = 0; spent < seconds * 1000; ) {
    const took = cost(pace.share);
    pace = paced(pace, took);
    spent += took;
  }
  return pace;
}

// A screen that refreshes 60 times a second shows a frame only then.
function onScreen(milliseconds: number): number {
  return Math.ceil(milliseconds / 16.7) * 16.7;
}

describe("the pace of drawing", () => {
  it("draws every pixel on a computer that keeps up", () => {
    expect(drawn(60, () => 16.7).share).toBe(1);
    expect(drawn(60, () => 8.3).share).toBe(1);
  });

  it("reaches every refresh of the screen on a slow computer, whatever it needs for a full picture", () => {
    for (let full = 26; full < 68; full++) {
      const { share } = drawn(60, (part) => onScreen(full * part));
      expect(share).toBeLessThan(1);
      expect(onScreen(full * share)).toBeCloseTo(16.7);
    }
  });

  it("stops at the smallest picture, however slow the computer", () => {
    expect(drawn(600, (share) => 900 * share).share).toBeCloseTo(0.22);
  });

  it("goes back to every pixel when fewer didn't help, and leaves it there", () => {
    expect(drawn(60, () => 33.3)).toMatchObject({ share: 1, settled: true });
  });

  it("is not moved by a hidden tab, a stutter or two busy seconds", () => {
    let frame = 0;
    const stutters = drawn(6000, () => {
      frame += 1;
      return frame % 40 === 0 ? 60_000 : 16.7;
    });
    expect(stutters.share).toBe(1);
    const busy = drawn(
      2,
      () => 50,
      drawn(10, () => 7),
    );
    expect(drawn(30, () => 7, busy).share).toBe(1);
  });

  it("measures again when the window changes size, also after it had settled", () => {
    const settled = drawn(60, () => 33.3);
    const larger = drawn(60, (share) => 60 * share, measureAgain(settled));
    expect(larger.share).toBeLessThan(0.5);
    // While the smaller picture is judged, a larger window makes the frames longer.
    const judging = drawn(4, (share) => 40 * share);
    expect(judging.share).toBeLessThan(1);
    const after = drawn(60, (share) => 100 * share, measureAgain(judging));
    expect(after.share).toBeLessThan(judging.share);
  });

  it("settles on any computer after a few changes, inside its sizes", () => {
    const random = seeded(31);
    for (let computer = 0; computer < 300; computer++) {
      const [fixed, perPixel] = [random() * 30, random() * 200];
      const shares = new Set<number>();
      drawn(120, (share) => {
        shares.add(share);
        return (fixed + perPixel * share) * (0.98 + random() * 0.04);
      });
      expect(shares.size).toBeLessThanOrEqual(6);
      expect(Math.min(...shares)).toBeGreaterThanOrEqual(0.22);
      expect(Math.max(...shares)).toBe(1);
    }
  });
});
