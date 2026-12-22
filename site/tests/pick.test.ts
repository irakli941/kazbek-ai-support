import { beforeAll, describe, expect, it } from "vitest";
import { cameraAt } from "../src/core/camera";
import type { Triple } from "../src/core/look";
import { hidden, inPicture, pressed } from "../src/core/pick";
import { heightAt, type Relief } from "../src/core/relief";
import { realMountain } from "./mountain";

const WIDTH = 1440;
const HEIGHT = 900;

function cameraOn(turn: number): ReturnType<typeof cameraAt> {
  return cameraAt({ turn, lift: Math.PI / 36 }, WIDTH / HEIGHT);
}

function onTheGround(mountain: Relief, east: number, south: number): Triple {
  return [east, heightAt(mountain, east, south) + 0.05, south];
}

function pixelOf(camera: ReturnType<typeof cameraAt>, place: Triple): { x: number; y: number } {
  const at = inPicture(camera, WIDTH / HEIGHT, place);
  return { x: ((at.x + 1) / 2) * WIDTH, y: ((1 - at.y) / 2) * HEIGHT };
}

describe("a place in the picture", () => {
  it("is in the middle when the camera looks straight at it", () => {
    const camera = cameraOn(1);
    const at = inPicture(camera, WIDTH / HEIGHT, camera.lookAt);
    expect(at.x).toBeCloseTo(0, 9);
    expect(at.y).toBeCloseTo(0, 9);
    expect(at.ahead).toBe(true);
  });

  it("has east on the right for a camera standing in the south", () => {
    const camera = cameraOn(Math.PI);
    expect(inPicture(camera, WIDTH / HEIGHT, [3, camera.lookAt[1], 0]).x).toBeGreaterThan(0);
    expect(inPicture(camera, WIDTH / HEIGHT, [0, camera.lookAt[1] + 1, 0]).y).toBeGreaterThan(0);
  });

  it("is not ahead when it lies behind the camera", () => {
    const camera = cameraOn(0);
    const behind: Triple = [camera.position[0] * 2, camera.position[1], camera.position[2] * 2];
    expect(inPicture(camera, WIDTH / HEIGHT, behind).ahead).toBe(false);
  });
});

const PANE = { width: WIDTH, height: HEIGHT, left: 0, up: 0 };

describe("pressing a light on the real mountain", () => {
  let mountain: Relief;
  beforeAll(() => {
    mountain = realMountain();
  });

  it("finds the light under the finger, and the nearer of two", () => {
    const camera = cameraOn(Math.PI);
    const lights = [onTheGround(mountain, 0.5, 1.5), onTheGround(mountain, 2.5, 3)];
    const [first, second] = lights.map((light) => pixelOf(camera, light));
    const press = (at: { x: number; y: number } | undefined, dx = 0): number | undefined =>
      pressed(mountain, camera, lights, { x: (at?.x ?? 0) + dx, y: at?.y ?? 0, pane: PANE });
    expect(press(first)).toBe(0);
    expect(press(second, 10)).toBe(1);
    expect(press(second, 200)).toBeUndefined();
  });

  it("does not find a light the mountain hides", () => {
    // A light just north of the summit, seen from the south: the summit stands in between.
    const camera = cameraOn(Math.PI);
    const light = onTheGround(mountain, 0, -1);
    expect(hidden(mountain, camera, light)).toBe(true);
    const at = pixelOf(camera, light);
    expect(pressed(mountain, camera, [light], { ...at, pane: PANE })).toBeUndefined();
    expect(hidden(mountain, cameraOn(0), light)).toBe(false);
  });

  it("also when only a ridge close to the light hides it", () => {
    // Seen from the south, 35 km away, each of these has 300 m of rock over the line of sight
    // within the last kilometres before it.
    const camera = cameraOn(Math.PI);
    for (const [east, south] of [
      [2, -1],
      [1, 2.25],
    ] as const) {
      const light = onTheGround(mountain, east, south);
      expect(hidden(mountain, camera, light)).toBe(true);
      const at = pixelOf(camera, light);
      expect(pressed(mountain, camera, [light], { ...at, pane: PANE })).toBeUndefined();
    }
  });
});
