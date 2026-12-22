import { describe, expect, it } from "vitest";
import { LOOK } from "../src/core/look";
import { sunAt } from "../src/core/sunrise";

const AZIMUTH = 105;

describe("the sunrise", () => {
  it("starts below the horizon and ends above it", () => {
    expect(sunAt(0, AZIMUTH, LOOK.stretch).slope).toBeLessThan(0);
    expect(sunAt(LOOK.sunriseSeconds, AZIMUTH, LOOK.stretch).slope).toBeGreaterThan(0);
  });

  it("only ever climbs, and then holds", () => {
    let before = sunAt(0, AZIMUTH, LOOK.stretch).slope;
    for (let seconds = 0.25; seconds <= LOOK.sunriseSeconds; seconds += 0.25) {
      const now = sunAt(seconds, AZIMUTH, LOOK.stretch).slope;
      expect(now).toBeGreaterThanOrEqual(before);
      before = now;
    }
    expect(sunAt(LOOK.sunriseSeconds + 100, AZIMUTH, LOOK.stretch)).toEqual(
      sunAt(LOOK.sunriseSeconds, AZIMUTH, LOOK.stretch),
    );
  });

  it("points east-south-east, as a unit vector", () => {
    const { direction } = sunAt(LOOK.sunriseSeconds, AZIMUTH, LOOK.stretch);
    expect(Math.hypot(...direction)).toBeCloseTo(1, 12);
    expect(direction[0]).toBeGreaterThan(0.9);
    expect(direction[2]).toBeGreaterThan(0);
  });

  it("gives a white light that brightens with the dawn", () => {
    const first = sunAt(0, AZIMUTH, LOOK.stretch);
    const last = sunAt(LOOK.sunriseSeconds, AZIMUTH, LOOK.stretch);
    expect(first.dawn).toBeGreaterThanOrEqual(0);
    expect(last.dawn).toBeLessThanOrEqual(1);
    expect(last.dawn).toBeGreaterThan(first.dawn);
    for (const sun of [first, last]) {
      // No colour in it: the mountain is snow and rock, in black and white.
      expect(sun.colour[1]).toBe(sun.colour[0]);
      expect(sun.colour[2]).toBe(sun.colour[0]);
    }
    expect(last.colour[0]).toBeGreaterThan(first.colour[0]);
  });
});
