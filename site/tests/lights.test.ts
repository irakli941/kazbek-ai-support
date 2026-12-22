import { beforeAll, describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import { cameraAt } from "../src/core/camera";
import { bearingOf, pageOf, placeLight, riseOf } from "../src/core/lights";
import { LOOK } from "../src/core/look";
import { hidden, inWindow } from "../src/core/pick";
import { heightAt, type Relief } from "../src/core/relief";
import { FIRST_VIEW } from "../src/core/view";
import { realMountain, realWay } from "./mountain";
import { seeded } from "./random";

const REFUSE_BELOW = 0.003;
const PAGES = [
  "shops",
  "returns",
  "shipping",
  "tent-guide",
  "trail-club",
  "warranty",
  "TENT-MKINVARI2",
  "shepherd-dogs",
];

function told(page: string, score: number, kind: Told["kind"] = "answer"): Told {
  const passage = {
    id: `${page}#window`,
    title: page,
    text: "",
    lang: "en" as const,
    score,
    byKeywords: 1,
    byMeaning: 1,
    cited: kind === "answer" ? 1 : undefined,
  };
  return {
    kind,
    text: "",
    lang: "en",
    searched: "",
    how: "typed",
    passages: [passage],
    refuseBelow: REFUSE_BELOW,
    model: undefined,
    seconds: 1,
  };
}

describe("how high a light sits", () => {
  it("goes from the foot at the limit under which no model is asked to the summit when the fit is sure", () => {
    expect(riseOf(REFUSE_BELOW, REFUSE_BELOW)).toBe(0);
    expect(riseOf(0.0001, REFUSE_BELOW)).toBe(0);
    expect(riseOf(0.999, REFUSE_BELOW)).toBeCloseTo(1, 9);
    expect(riseOf(1, REFUSE_BELOW)).toBeCloseTo(1, 9);
  });

  it("never goes down when the fit gets better", () => {
    let before = 0;
    for (let score = 0.001; score < 1; score += 0.001) {
      const now = riseOf(score, REFUSE_BELOW);
      expect(now).toBeGreaterThanOrEqual(before);
      before = now;
    }
  });

  it("spreads the scores real questions get over the mountain, not all at the top", () => {
    // The tenth, half and nine tenths of the best scores of the 72 practice questions the
    // pages answer, measured on 21 Dec 2026.
    const [low, middle, high] = [0.0957, 0.9048, 0.9953].map((score) => riseOf(score, REFUSE_BELOW));
    expect(low).toBeLessThan(0.35);
    expect(middle).toBeGreaterThan(0.5);
    expect(middle).toBeLessThan(0.75);
    expect(high).toBeLessThan(0.92);
  });
});

describe("which side a light is on", () => {
  it("is the page's own side, whatever the question and the section", () => {
    expect(pageOf("returns#window")).toBe("returns");
    expect(pageOf("TENT-MKINVARI2")).toBe("TENT-MKINVARI2");
    const one = bearingOf("returns", "How long do I have?", true);
    const other = bearingOf("returns", "რამდენი დღე მაქვს?", true);
    expect(bearingOf("returns", "How long do I have?", true)).toBe(one);
    expect(Math.abs(one - other)).toBeLessThan(0.16);
    expect(one).not.toBe(other);
  });

  it("is a side the first view shows", () => {
    const random = seeded(3);
    for (let i = 0; i < 300; i++) {
      const bearing = bearingOf(`page-${Math.floor(random() * 50)}`, `question ${random()}`, random() < 0.5);
      expect(Math.abs(bearing - FIRST_VIEW.turn)).toBeLessThan(Math.PI * 0.55);
    }
  });
});

let mountain: Relief;
beforeAll(() => {
  mountain = realMountain();
});

describe("a light on the real mountain", () => {
  it("sits on the ground, above the mist, for any page and score", () => {
    const random = seeded(5054);
    const mist = LOOK.mistTopKm * LOOK.stretch;
    for (let i = 0; i < 400; i++) {
      const page = PAGES[Math.floor(random() * PAGES.length)] ?? "returns";
      const question = `question ${random()}`;
      const { position, known } = placeLight(mountain, told(page, random()), question, []);
      const [x, y, z] = position;
      expect(known).toBe(true);
      expect(y).toBeGreaterThan(mist + LOOK.mistDepthKm);
      expect(y).toBeGreaterThanOrEqual(heightAt(mountain, x, z));
      expect(Math.hypot(x, z)).toBeLessThanOrEqual((mountain.spanKm / 2) * 0.6 + 1e-9);
    }
  });

  it("shows in the first view, inside a wide window, for any page and score", () => {
    const random = seeded(12);
    const pane = { width: 1280, height: 800, left: 0, up: 0 };
    const camera = cameraAt(FIRST_VIEW, pane.width / pane.height, FIRST_VIEW.frame);
    for (let i = 0; i < 400; i++) {
      const knows = random() < 0.7;
      const reply = told(`page-${Math.floor(random() * 80)}`, knows ? random() : 0.0004, knows ? "answer" : "unknown");
      const { position } = placeLight(mountain, reply, `question ${random()}`, []);
      const { x, y } = inWindow(camera, pane, position);
      expect(hidden(mountain, camera, position)).toBe(false);
      expect(x).toBeGreaterThan(40);
      expect(x).toBeLessThan(1240);
      expect(y).toBeGreaterThan(200);
      expect(y).toBeLessThan(760);
    }
  });

  it("sits higher the better the page fits", () => {
    for (const page of PAGES) {
      let before = 0;
      for (const score of [0.003, 0.03, 0.3, 0.9, 0.99, 0.999]) {
        const [, y] = placeLight(mountain, told(page, score), "the same question", []).position;
        expect(y).toBeGreaterThanOrEqual(before);
        before = y;
      }
    }
  });

  it("stands on the summit when the fit is as sure as it gets", () => {
    const [x, y, z] = placeLight(mountain, told("returns", 0.9995), "a question", []).position;
    expect(Math.hypot(x, z)).toBeLessThan(0.2);
    expect(y).toBeGreaterThan(5 * LOOK.stretch);
  });
});

describe("a light near a stop", () => {
  it("keeps far enough away that a press can tell them apart", () => {
    const random = seeded(77);
    const stops = Object.values(realWay(mountain).stops).map(({ position }) => position);
    const pane = { width: 1440, height: 900, left: 0, up: 0 };
    const camera = cameraAt(FIRST_VIEW, pane.width / pane.height, FIRST_VIEW.frame);
    for (let i = 0; i < 400; i++) {
      const score = random() < 0.3 ? 0.9995 : random();
      const page = `page-${Math.floor(random() * 80)}`;
      const { position } = placeLight(mountain, told(page, score), `question ${random()}`, stops);
      const light = inWindow(camera, pane, position);
      for (const stop of stops) {
        const { x, y } = inWindow(camera, pane, stop);
        expect(Math.hypot(light.x - x, light.y - y)).toBeGreaterThan(40);
      }
      expect(hidden(mountain, camera, position)).toBe(false);
    }
  });
});

describe("a light for a question the pages don't answer", () => {
  it("lies on the mist, over low ground", () => {
    const random = seeded(9);
    const mist = LOOK.mistTopKm * LOOK.stretch;
    for (let i = 0; i < 300; i++) {
      const page = `page-${Math.floor(random() * 60)}`;
      const { position, known } = placeLight(mountain, told(page, 0.0004, "unknown"), `question ${random()}`, []);
      const [x, y, z] = position;
      expect(known).toBe(false);
      expect(y).toBeGreaterThanOrEqual(mist + 0.05 - 1e-9);
      expect(Math.hypot(x, z)).toBeGreaterThanOrEqual(4 - 1e-9);
      // Mist, not rock, lies under it: a light inside the mountain would never be seen.
      expect(heightAt(mountain, x, z)).toBeLessThan(y);
    }
  });
});

describe("where a light lands, on a phone", () => {
  it("shows on a phone too, where the view is drawn larger and the outer ridges may pass the edges", () => {
    const random = seeded(13);
    const pane = { width: 390, height: 844, left: 0, up: 0 };
    const camera = cameraAt(FIRST_VIEW, pane.width / pane.height, FIRST_VIEW.frame);
    for (let i = 0; i < 400; i++) {
      const knows = random() < 0.7;
      const reply = told(`page-${Math.floor(random() * 80)}`, knows ? random() : 0.0004, knows ? "answer" : "unknown");
      const { position } = placeLight(mountain, reply, `question ${random()}`, []);
      const { x } = inWindow(camera, pane, position);
      expect(x).toBeGreaterThan(12);
      expect(x).toBeLessThan(378);
    }
  });
});
