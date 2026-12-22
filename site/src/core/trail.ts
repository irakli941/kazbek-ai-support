// The pointer's track over the mountain: where it touches the ground, and which of its last
// places still show. The shaders press it into the snow and the mist (trail.glsl).

import type { CameraPlace } from "./camera";
import { LOOK, type Triple } from "./look";
import type { Pane, Press } from "./pick";
import { heightAt, type Relief } from "./relief";

export interface Step {
  readonly place: Triple;
  // Half the track's width there, so it is as wide in the picture near and far.
  readonly widthKm: number;
  // Whether the track runs here from the step before. Over a ridge's edge it starts anew.
  readonly joined: boolean;
  readonly at: number;
}

const RADIANS = Math.PI / 180;
// The most steps the shaders are given (TRAIL_STEPS in trail.glsl).
export const MOST_STEPS = 48;
// Seconds until the snow has closed over a step.
export const LASTS = 1.6;
// A new step is made after this many CSS pixels.
const APART_PX = 16;
const HALF_WIDTH_PX = 3.5;
// Slopes seen at a glance stretch a step over the ground; more than this is a jump to another ridge.
const LONGEST_STRETCH = 10;
// The oldest steps fade by their place in the row too, so a fast track has no cut-off end.
const TAIL_STEPS = 10;
const SEARCH_STEP_KM = 0.08;
const HALVINGS = 7;

function rayThrough({ position, lookAt }: CameraPlace, { x: atX, y: atY, pane }: Press): Triple {
  const forward = [lookAt[0] - position[0], lookAt[1] - position[1], lookAt[2] - position[2]] as const;
  const reach = Math.hypot(...forward);
  const [ax, ay, az] = [forward[0] / reach, forward[1] / reach, forward[2] / reach];
  const level = Math.hypot(ax, az);
  const half = Math.tan((LOOK.fieldOfView * RADIANS) / 2);
  const right = (((atX + pane.left) / pane.width) * 2 - 1) * half * (pane.width / pane.height);
  const up = (1 - ((atY + pane.up) / pane.height) * 2) * half;
  const ray: Triple = [
    ax - (az / level) * right - ((ax * ay) / level) * up,
    ay + level * up,
    az + (ax / level) * right - ((az * ay) / level) * up,
  ];
  const length = Math.hypot(...ray);
  return [ray[0] / length, ray[1] / length, ray[2] / length];
}

// The place on the ground or the mist that the pointer is over, or undefined over the sky.
export function under(relief: Relief, camera: CameraPlace, pointer: Press): Triple | undefined {
  const [x, y, z] = camera.position;
  const ray = rayThrough(camera, pointer);
  const mist = LOOK.mistTopKm * relief.stretch;
  const edge = relief.spanKm / 2;
  const surface = (east: number, south: number): number =>
    Math.abs(east) > edge || Math.abs(south) > edge ? mist : Math.max(mist, heightAt(relief, east, south));
  const above = (km: number): number => y + ray[1] * km - surface(x + ray[0] * km, z + ray[2] * km);
  const furthest = Math.hypot(x, z) + edge;
  let far = Math.max(0, Math.hypot(x, z) - edge * Math.SQRT2);
  while (far < furthest && above(far) > 0) {
    far += SEARCH_STEP_KM;
  }
  if (far >= furthest) {
    return undefined;
  }
  let near = Math.max(0, far - SEARCH_STEP_KM);
  for (let i = 0; i < HALVINGS; i++) {
    const middle = (near + far) / 2;
    [near, far] = above(middle) > 0 ? [middle, far] : [near, middle];
  }
  return [x + ray[0] * far, y + ray[1] * far, z + ray[2] * far];
}

export interface Lamp {
  readonly place: Triple;
  // How far it lights the slopes.
  readonly reachKm: number;
  // 0 out, 1 fully lit.
  readonly lit: number;
}

const LAMP_REACH_PX = 170;
// Seconds for the lamp to cover two thirds of the way to the pointer, and to light up or go out.
const LAMP_FOLLOWS = 0.09;
const LAMP_LIGHTS = 0.35;

// The lamp a moment later. `to` is the ground under the pointer; without it the lamp goes out
// where it stands.
export function lampAfter(lamp: Lamp | undefined, to: Triple | undefined, reachKm: number, step: number): Lamp {
  const lit = lamp?.lit ?? 0;
  const lights = 1 - Math.exp(-step / LAMP_LIGHTS);
  if (!to) {
    return { place: lamp?.place ?? [0, 0, 0], reachKm: lamp?.reachKm ?? reachKm, lit: lit * (1 - lights) };
  }
  // A lamp that is out doesn't travel from where it last was.
  const from = lamp && lit > 0.02 ? lamp.place : to;
  const share = 1 - Math.exp(-step / LAMP_FOLLOWS);
  const [x, y, z] = [0, 1, 2].map((axis) => (from[axis] ?? 0) + ((to[axis] ?? 0) - (from[axis] ?? 0)) * share);
  return { place: [x ?? 0, y ?? 0, z ?? 0], reachKm, lit: lit + (1 - lit) * lights };
}

function kmPerPixel(camera: CameraPlace, pane: Pane, place: Triple): number {
  const away = Math.hypot(...place.map((value, axis) => value - (camera.position[axis] ?? 0)));
  return (2 * Math.tan((LOOK.fieldOfView * RADIANS) / 2) * away) / pane.height;
}

export function lampReach(camera: CameraPlace, pane: Pane, place: Triple): number {
  return LAMP_REACH_PX * kmPerPixel(camera, pane, place);
}

export class Trail {
  #steps: Step[] = [];
  #last: Press | undefined;

  get steps(): readonly Step[] {
    return this.#steps;
  }

  // The pointer is here now. A place it hasn't really moved to makes no new step.
  move(relief: Relief, camera: CameraPlace, pointer: Press, at: number): void {
    const last = this.#last;
    const px = last ? Math.hypot(pointer.x - last.x, pointer.y - last.y) : Number.POSITIVE_INFINITY;
    if (px < APART_PX) {
      return;
    }
    const place = under(relief, camera, pointer);
    if (!place) {
      this.lift();
      return;
    }
    this.#last = pointer;
    const pixelKm = kmPerPixel(camera, pointer.pane, place);
    const before = this.#steps.at(-1)?.place;
    const ran = before ? Math.hypot(place[0] - before[0], place[2] - before[2]) : 0;
    const joined = last !== undefined && before !== undefined && ran < px * pixelKm * LONGEST_STRETCH;
    this.#steps = [...this.#steps, { place, widthKm: HALF_WIDTH_PX * pixelKm, joined, at }].slice(-MOST_STEPS);
  }

  // The pointer left the mountain, so its next step starts a new track.
  lift(): void {
    this.#last = undefined;
  }

  // How deep each step still is at this moment, 0 to 1. Steps the snow has closed over are gone.
  depths(now: number): readonly number[] {
    const first = this.#steps.findIndex((step) => now - step.at < LASTS);
    this.#steps = first === -1 ? [] : this.#steps.slice(first);
    return this.#steps.map((step, index) => {
      const left = 1 - (now - step.at) / LASTS;
      return left * left * (3 - 2 * left) * Math.min(1, (index + 1) / TAIL_STEPS);
    });
  }
}
