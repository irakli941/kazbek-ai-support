import { describe, expect, it } from "vitest";
import { startClock, tick } from "../src/core/clock";

const LONGEST = 0.1;

describe("the page's clock", () => {
  it("keeps real time while frames arrive steadily", () => {
    let clock = startClock(1000);
    for (let frame = 1; frame <= 120; frame++) {
      clock = tick(clock, 1000 + (frame * 1000) / 60, LONGEST);
    }
    expect(clock.elapsed).toBeCloseTo(2, 9);
    expect(clock.step).toBeCloseTo(1 / 60, 9);
  });

  it("does not count the time a tab was hidden, so the sunrise and the mist don't jump", () => {
    const before = tick(startClock(0), 16, LONGEST);
    const back = tick(before, 60_016, LONGEST);
    expect(back.step).toBe(LONGEST);
    expect(back.elapsed).toBeCloseTo(before.elapsed + LONGEST, 9);
  });

  it("starts at nothing, however long the page took to load before its first frame", () => {
    expect(startClock(20_000).elapsed).toBe(0);
  });
});
