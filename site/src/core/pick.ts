// Where a place on the mountain is in the picture, and which light a press means.

import type { CameraPlace } from "./camera";
import { LOOK, type Triple } from "./look";
import { heightAt, type Relief } from "./relief";

export interface InPicture {
  // From -1 at the left and bottom edge to 1 at the right and top.
  readonly x: number;
  readonly y: number;
  // False for a place behind the camera.
  readonly ahead: boolean;
}

const RADIANS = Math.PI / 180;

function minus(a: Triple, b: Triple): Triple {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

function dot(a: Triple, b: Triple): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

export function inPicture(camera: CameraPlace, aspect: number, place: Triple): InPicture {
  const forward = minus(camera.lookAt, camera.position);
  const reach = Math.hypot(...forward);
  const ahead: Triple = [forward[0] / reach, forward[1] / reach, forward[2] / reach];
  const level = Math.hypot(ahead[0], ahead[2]);
  const right: Triple = [-ahead[2] / level, 0, ahead[0] / level];
  const up: Triple = [(-ahead[0] * ahead[1]) / level, level, (-ahead[2] * ahead[1]) / level];
  const to = minus(place, camera.position);
  const depth = dot(to, ahead);
  const half = Math.tan((LOOK.fieldOfView * RADIANS) / 2);
  return { x: dot(to, right) / (depth * half * aspect), y: dot(to, up) / (depth * half), ahead: depth > 0 };
}

// About the distance between two points of the mesh, so no ridge falls between two steps.
const SIGHT_STEP_KM = 0.05;
// Ground nearer to the light than this doesn't hide it: the picture fades a light out over this
// stretch too (light.vert.glsl), so a light on a crest can still be pressed.
const HIDES_FROM_KM = 0.25;

// Whether the ground stands between the camera and a place. The camera is far outside the
// terrain, so the line is walked from the place towards it, and only while ground can reach it.
export function hidden(relief: Relief, camera: CameraPlace, place: Triple): boolean {
  const toCamera = minus(camera.position, place);
  const reach = Math.hypot(...toCamera);
  const edge = relief.spanKm / 2;
  const top = heightAt(relief, 0, 0);
  for (let out = HIDES_FROM_KM; out < reach; out += SIGHT_STEP_KM) {
    const share = out / reach;
    const x = place[0] + toCamera[0] * share;
    const y = place[1] + toCamera[1] * share;
    const z = place[2] + toCamera[2] * share;
    if (y > top || Math.abs(x) > edge || Math.abs(z) > edge) {
      return false;
    }
    if (heightAt(relief, x, z) > y) {
      return true;
    }
  }
  return false;
}

// The window the picture fills, in CSS pixels, and how far it is moved left and up, out from
// under the card.
export interface Pane {
  readonly width: number;
  readonly height: number;
  readonly left: number;
  readonly up: number;
}

// Where a place is in the window, from its top left corner.
export function inWindow(camera: CameraPlace, pane: Pane, place: Triple): InPicture {
  const at = inPicture(camera, pane.width / pane.height, place);
  return {
    x: ((at.x + 1) / 2) * pane.width - pane.left,
    y: ((1 - at.y) / 2) * pane.height - pane.up,
    ahead: at.ahead,
  };
}

export interface Press {
  // In CSS pixels from the window's top left corner.
  readonly x: number;
  readonly y: number;
  readonly pane: Pane;
}

// A finger is less exact than this many pixels.
const REACH_PX = 28;

// The light a press means: the nearest one in the picture within reach that the mountain doesn't
// hide. Its place in `lights`, or undefined.
export function pressed(
  relief: Relief,
  camera: CameraPlace,
  lights: readonly Triple[],
  press: Press,
): number | undefined {
  let nearest: number | undefined;
  let nearestPx = REACH_PX;
  for (const [index, light] of lights.entries()) {
    const at = inWindow(camera, press.pane, light);
    const px = Math.hypot(at.x - press.x, at.y - press.y);
    if (at.ahead && px <= nearestPx && !hidden(relief, camera, light)) {
      nearest = index;
      nearestPx = px;
    }
  }
  return nearest;
}
