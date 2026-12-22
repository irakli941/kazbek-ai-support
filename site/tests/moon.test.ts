import { describe, expect, it } from "vitest";
import { cameraAt } from "../src/core/camera";
import { LOOK } from "../src/core/look";
import { moonLit, moonPhase } from "../src/core/moon";
import { inWindow } from "../src/core/pick";
import { FIRST_VIEW } from "../src/core/view";

const TURN = 2 * Math.PI;

// An eclipse is a new or a full moon at a known minute.
const NEW_MOONS = ["2024-04-08T18:21Z", "2026-08-12T17:37Z", "2027-08-02T10:05Z"];
const FULL_MOONS = ["2025-03-14T06:55Z", "2026-03-03T11:38Z", "2026-08-28T04:18Z"];

describe("the moon's phase", () => {
  it.each(NEW_MOONS)("is new at the solar eclipse of %s", (at) => {
    const phase = moonPhase(new Date(at));
    expect(Math.min(phase, TURN - phase)).toBeLessThan(0.02);
    expect(moonLit(phase)).toBeLessThan(0.001);
  });

  it.each(FULL_MOONS)("is full at the lunar eclipse of %s", (at) => {
    const phase = moonPhase(new Date(at));
    expect(Math.abs(phase - Math.PI)).toBeLessThan(0.02);
    expect(moonLit(phase)).toBeGreaterThan(0.999);
  });

  it("grows after a new moon and shrinks after a full one", () => {
    const week = 7 * 86_400_000;
    const growing = moonPhase(new Date(Date.parse("2026-08-12T17:37Z") + week));
    const shrinking = moonPhase(new Date(Date.parse("2026-08-28T04:18Z") + week));
    expect(growing).toBeLessThan(Math.PI);
    expect(shrinking).toBeGreaterThan(Math.PI);
    expect(moonLit(growing)).toBeGreaterThan(0.35);
    expect(moonLit(growing)).toBeLessThan(0.65);
  });

  it("stays between 0 and one turn, before and after the year 2000", () => {
    for (let year = 1990; year < 2060; year++) {
      const phase = moonPhase(new Date(Date.UTC(year, year % 12, 5)));
      expect(phase).toBeGreaterThanOrEqual(0);
      expect(phase).toBeLessThan(TURN);
    }
  });
});

describe("the moon over the mountain", () => {
  it("hangs in the sky of the first view, right of the summit, in a wide window and on a phone", () => {
    const [towards, up] = [(LOOK.moonTowards * Math.PI) / 180, (LOOK.moonUp * Math.PI) / 180];
    for (const aspect of [0.46, 1.6, 2.1]) {
      const pane = { width: 1000 * aspect, height: 1000, left: 0, up: 0 };
      const camera = cameraAt(FIRST_VIEW, aspect, FIRST_VIEW.frame);
      const [x, y, z] = camera.position;
      const far = 1000;
      const moon = inWindow(camera, pane, [
        x + Math.sin(towards) * Math.cos(up) * far,
        y + Math.sin(up) * far,
        z - Math.cos(towards) * Math.cos(up) * far,
      ]);
      expect(moon.ahead).toBe(true);
      expect(moon.x).toBeGreaterThan(pane.width / 2);
      expect(moon.x).toBeLessThan(pane.width - 30);
      expect(moon.y).toBeGreaterThan(30);
      expect(moon.y).toBeLessThan(400);
    }
  });
});
