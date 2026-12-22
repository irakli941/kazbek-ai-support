import { describe, expect, it } from "vitest";
import { advance, LIMITS, type Orbit, turnToward } from "../src/core/orbit";

const SETTLE = 0.6;
const resting: Orbit = { turn: 1, lift: 0.2, speed: LIMITS.drift };

describe("the view left alone", () => {
  it("drifts round at the resting speed", () => {
    const later = advance(resting, 10, LIMITS);
    expect(later.turn).toBeCloseTo(1 + LIMITS.drift * 10, 10);
    expect(later.speed).toBeCloseTo(LIMITS.drift, 10);
  });

  it("stands still for a visitor who asked for less motion", () => {
    const still = advance({ ...resting, speed: 0 }, 10, { ...LIMITS, drift: 0 });
    expect(still.turn).toBe(1);
  });

  it("sways where there is something to keep in sight, and turns back at both ends", () => {
    const limits = { ...LIMITS, sway: { around: 1, reach: 0.2 } };
    let orbit: Orbit = resting;
    const turns: number[] = [];
    for (let frame = 0; frame < 60 * 200; frame++) {
      orbit = advance(orbit, 1 / 60, limits);
      turns.push(orbit.turn);
    }
    expect(Math.max(...turns)).toBeLessThan(1.23);
    expect(Math.min(...turns)).toBeGreaterThan(0.77);
    expect(Math.max(...turns) - Math.min(...turns)).toBeGreaterThan(0.39);
  });

  it("ends in the same place however the time is cut into frames", () => {
    const moving: Orbit = { ...resting, speed: 0.4 };
    const oneFrame = advance(moving, 1.5, LIMITS);
    let manyFrames = moving;
    for (let i = 0; i < 150; i++) {
      manyFrames = advance(manyFrames, 0.01, LIMITS);
    }
    expect(manyFrames.turn).toBeCloseTo(oneFrame.turn, 9);
    expect(manyFrames.speed).toBeCloseTo(oneFrame.speed, 9);
  });
});

describe("moving to another view", () => {
  it("arrives there and stops there", () => {
    let turned = { orbit: resting, arrived: false };
    for (let frame = 0; frame < 600 && !turned.arrived; frame++) {
      turned = turnToward(turned.orbit, { turn: 2.5, lift: resting.lift }, 1 / 60, SETTLE);
    }
    expect(turned.arrived).toBe(true);
    expect(turned.orbit.turn).toBeCloseTo(2.5, 9);
    expect(turned.orbit.speed).toBe(0);
  });

  it("rises or sinks to the view's own height on the way", () => {
    const { orbit } = turnToward(resting, { turn: resting.turn, lift: 0.3 }, 1, SETTLE);
    expect(orbit.lift).toBeGreaterThan(resting.lift);
    expect(orbit.lift).toBeLessThan(0.3);
  });

  it("takes the shorter way round", () => {
    const from = { ...resting, turn: 0.2 };
    expect(turnToward(from, { turn: 6, lift: resting.lift }, 0.1, SETTLE).orbit.turn).toBeLessThan(0.2);
    expect(turnToward(from, { turn: 1, lift: resting.lift }, 0.1, SETTLE).orbit.turn).toBeGreaterThan(0.2);
  });

  it("ends in the same place however the time is cut into frames", () => {
    const oneFrame = turnToward(resting, { turn: 3, lift: resting.lift }, 0.5, SETTLE).orbit.turn;
    let manyFrames = resting;
    for (let i = 0; i < 50; i++) {
      manyFrames = turnToward(manyFrames, { turn: 3, lift: resting.lift }, 0.01, SETTLE).orbit;
    }
    expect(manyFrames.turn).toBeCloseTo(oneFrame, 9);
  });

  it("is there at once for a visitor who asked for less motion", () => {
    const turned = turnToward(resting, { turn: 4, lift: resting.lift }, 1 / 60, 0);
    expect(turned.arrived).toBe(true);
    expect(turned.orbit.turn).toBeCloseTo(4, 9);
  });
});
