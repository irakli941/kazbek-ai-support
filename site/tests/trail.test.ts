import { beforeAll, describe, expect, it } from "vitest";
import { cameraAt } from "../src/core/camera";
import { LOOK, type Triple } from "../src/core/look";
import { type InPicture, inWindow, type Pane, type Press } from "../src/core/pick";
import { heightAt, type Relief } from "../src/core/relief";
import { LASTS, type Lamp, lampAfter, MOST_STEPS, Trail, under } from "../src/core/trail";
import { FIRST_VIEW, leaningTo, STOP_VIEWS } from "../src/core/view";
import { realMountain } from "./mountain";
import { seeded } from "./random";

const PANE: Pane = { width: 1440, height: 900, left: 117, up: 40 };

let mountain: Relief;
beforeAll(() => {
  mountain = realMountain();
});

describe("the ground under the pointer", () => {
  it("is drawn exactly where the pointer is, on the ground or the mist", () => {
    const random = seeded(77);
    const mist = LOOK.mistTopKm * LOOK.stretch;
    const places: [Triple, InPicture, Press][] = [];
    for (const view of [FIRST_VIEW, leaningTo([5, 5, 3]), ...Object.values(STOP_VIEWS)]) {
      const camera = cameraAt(view, PANE.width / PANE.height, view.frame);
      for (let i = 0; i < 80; i++) {
        const pointer = { x: random() * PANE.width, y: random() * PANE.height, pane: PANE };
        const place = under(mountain, camera, pointer);
        if (place) {
          places.push([place, inWindow(camera, PANE, place), pointer]);
        }
      }
    }
    expect(places.length).toBeGreaterThan(100);
    for (const [[x, y, z], drawn, pointer] of places) {
      expect(Math.hypot(drawn.x - pointer.x, drawn.y - pointer.y)).toBeLessThan(0.01);
      expect(y).toBeCloseTo(Math.max(mist, heightAt(mountain, x, z)), 1);
    }
  });

  it("is nothing over the sky", () => {
    const camera = cameraAt(FIRST_VIEW, 1.6, FIRST_VIEW.frame);
    expect(under(mountain, camera, { x: 720, y: 5, pane: PANE })).toBeUndefined();
  });
});

function trailOver(places: readonly (readonly [number, number])[]): Trail {
  const camera = cameraAt(FIRST_VIEW, 1.6, FIRST_VIEW.frame);
  const trail = new Trail();
  for (const [x, y] of places) {
    trail.move(mountain, camera, { x, y, pane: PANE }, 0);
  }
  return trail;
}

describe("the pointer's track", () => {
  it("makes no step for a pointer that hardly moved", () => {
    expect(
      trailOver([
        [600, 600],
        [604, 603],
        [602, 608],
      ]).steps,
    ).toHaveLength(1);
  });

  it("starts anew after leaving the ground, and joins steps on it", () => {
    const joined = trailOver([
      [600, 640],
      [620, 640],
      [600, 5],
      [640, 640],
      [660, 640],
    ]).steps.map((step) => step.joined);
    expect(joined).toEqual([false, true, false, true]);
  });

  it("keeps no more steps than the shaders take", () => {
    const long = Array.from({ length: 90 }, (_, i) => [200 + i * 10, 640 + (i % 2) * 20] as const);
    expect(trailOver(long).steps).toHaveLength(MOST_STEPS);
  });

  it("closes over, oldest steps first, and is gone in the end", () => {
    const trail = trailOver(Array.from({ length: 20 }, (_, i) => [500 + i * 20, 640] as const));
    const [fresh, later] = [trail.depths(0.1), trail.depths(LASTS * 0.6)];
    for (const [index, depth] of later.entries()) {
      expect(depth).toBeLessThan(fresh[index] ?? 0);
      expect(depth).toBeGreaterThan(0);
    }
    expect(fresh[0]).toBeLessThan(fresh.at(-1) ?? 0);
    expect(trail.depths(LASTS)).toEqual([]);
    expect(trail.steps).toEqual([]);
  });
});

describe("the pointer's lamp", () => {
  it("lights up where the pointer is, follows it, and goes out where it left", () => {
    let lamp: Lamp | undefined;
    lamp = lampAfter(lamp, [1, 2, 3], 0.5, 0.016);
    expect(lamp.place).toEqual([1, 2, 3]);
    for (let i = 0; i < 120; i++) {
      lamp = lampAfter(lamp, [4, 2, 3], 0.5, 0.016);
    }
    expect(lamp.place[0]).toBeCloseTo(4, 3);
    expect(lamp.lit).toBeGreaterThan(0.95);
    for (let i = 0; i < 200; i++) {
      lamp = lampAfter(lamp, undefined, 0.5, 0.016);
    }
    expect(lamp.place[0]).toBeCloseTo(4, 3);
    expect(lamp.lit).toBeLessThan(0.01);
  });
});
