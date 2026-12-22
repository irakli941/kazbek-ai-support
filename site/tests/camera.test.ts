import { describe, expect, it } from "vitest";
import { cameraAt, drawnSize } from "../src/core/camera";
import { LOOK, type Triple } from "../src/core/look";
import { seeded } from "./random";

const RADIANS = Math.PI / 180;
const LOWEST = 5 * RADIANS;
const HIGHEST = 34 * RADIANS;
// The summit as the page draws it: 5,015 m in the elevation data, stretched.
const SUMMIT: Triple = [0, 5.015 * LOOK.stretch, 0];

function minus(a: Triple, b: Triple): Triple {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

function dot(a: Triple, b: Triple): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

// How far above the middle of the picture the summit sits, as a share of the way to its top edge.
function summitHeightInPicture(turn: number, lift: number, aspect: number): number {
  const { position, lookAt } = cameraAt({ turn, lift }, aspect);
  const forward = minus(lookAt, position);
  const reach = Math.hypot(...forward);
  const ahead: Triple = [forward[0] / reach, forward[1] / reach, forward[2] / reach];
  const level = Math.hypot(ahead[0], ahead[2]);
  const up: Triple = [(-ahead[0] * ahead[1]) / level, level, (-ahead[2] * ahead[1]) / level];
  const toSummit = minus(SUMMIT, position);
  return dot(toSummit, up) / dot(toSummit, ahead) / Math.tan((LOOK.fieldOfView * RADIANS) / 2);
}

describe("the camera", () => {
  it("keeps the summit in the picture in any window, from any side and height", () => {
    const random = seeded(42);
    for (let view = 0; view < 500; view++) {
      const turn = random() * Math.PI * 2;
      const lift = LOWEST + random() * (HIGHEST - LOWEST);
      const aspect = 0.4 + random() * 3;
      const height = summitHeightInPicture(turn, lift, aspect);
      expect(height).toBeGreaterThan(-0.8);
      expect(height).toBeLessThan(0.8);
    }
  });

  it("stays above the mist, which the air is drawn for", () => {
    for (const lift of [LOWEST, HIGHEST]) {
      for (const aspect of [0.4, 1.6, 3.4]) {
        const { position } = cameraAt({ turn: 0, lift }, aspect);
        expect(position[1]).toBeGreaterThan(LOOK.mistTopKm * LOOK.stretch);
      }
    }
  });

  it("steps back in a narrow window", () => {
    const wide = cameraAt({ turn: 0, lift: 0.1 }, 1.8);
    const narrow = cameraAt({ turn: 0, lift: 0.1 }, 0.5);
    expect(Math.hypot(...narrow.position)).toBeGreaterThan(Math.hypot(...wide.position));
  });
});

describe("the drawing's size", () => {
  it("uses the screen's own pixels when the window is small", () => {
    expect(drawnSize(800, 600, 2, 1)).toEqual({ ratio: 2, width: 1600, height: 1200 });
  });

  it("draws that share of the pixels a slow computer can manage", () => {
    expect(drawnSize(800, 600, 2, 0.25)).toEqual({ ratio: 1, width: 800, height: 600 });
  });

  it("never draws more pixels than the budget, however big the window", () => {
    const random = seeded(7);
    for (let window = 0; window < 300; window++) {
      const size = drawnSize(200 + random() * 5000, 200 + random() * 3000, 1 + random() * 2, 1);
      // Rounding each side to whole pixels can add a sliver.
      expect(size.width * size.height).toBeLessThanOrEqual(LOOK.mostPixels * 1e6 * 1.001);
    }
  });
});
