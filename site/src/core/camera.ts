// Where the camera stands for a view, and how many pixels a window of a given size is drawn with.

import { LOOK, type Triple } from "./look";
import type { Orbit } from "./orbit";

export interface CameraPlace {
  readonly position: Triple;
  readonly lookAt: Triple;
}

// The window's width over its height, below which the camera steps back to keep the massif in.
const NARROW = 1.5;
// Seen whole, it steps back less than the full width needs: on a phone the outer ridges may go past
// the edges, and the mountain is drawn larger. Close to a stop it steps back fully, or the summit
// would rise under the page's top links.
const KEEPS = 0.75;
const CLOSEST = 19;

function stepBack(aspect: number, distance: number): number {
  const whole = Math.min(1, Math.max(0, (distance - CLOSEST) / (LOOK.distance - CLOSEST)));
  return Math.max(1, NARROW / aspect) ** (1 + (KEEPS - 1) * whole);
}

// What the view circles, in drawn kilometres from the summit's foot, and from how far.
export interface Frame {
  readonly east: number;
  readonly south: number;
  readonly up: number;
  readonly distance: number;
}

export const WHOLE: Frame = { east: 0, south: 0, up: LOOK.lookAtKm * LOOK.stretch, distance: LOOK.distance };

export function between(from: Frame, to: Frame, share: number): Frame {
  const mix = (a: number, b: number): number => a + (b - a) * share;
  return {
    east: mix(from.east, to.east),
    south: mix(from.south, to.south),
    up: mix(from.up, to.up),
    distance: mix(from.distance, to.distance),
  };
}

export function cameraAt(orbit: Pick<Orbit, "turn" | "lift">, aspect: number, frame: Frame = WHOLE): CameraPlace {
  const raised = Math.max(0, Math.sin(orbit.lift) - LOOK.raisedFrom);
  const distance = frame.distance * stepBack(aspect, frame.distance) * (1 + LOOK.stepBack * raised);
  const level = Math.cos(orbit.lift) * distance;
  // Close to a stretch of the route the view is already low, so it doesn't look lower still.
  const lookAt = frame.up - LOOK.lookLower * raised * (frame.distance / LOOK.distance) ** 2;
  return {
    position: [
      frame.east + Math.sin(orbit.turn) * level,
      lookAt + Math.sin(orbit.lift) * distance,
      frame.south - Math.cos(orbit.turn) * level,
    ],
    lookAt: [frame.east, lookAt, frame.south],
  };
}

export interface DrawnSize {
  // Drawn pixels for each CSS pixel.
  readonly ratio: number;
  readonly width: number;
  readonly height: number;
}

// `share` is how many of the pixels this computer can draw in time (core/pace.ts).
export function drawnSize(width: number, height: number, deviceRatio: number, share: number): DrawnSize {
  const most = Math.sqrt((LOOK.mostPixels * 1e6) / (width * height));
  const ratio = Math.min(deviceRatio, most) * Math.sqrt(share);
  return { ratio, width: Math.round(width * ratio), height: Math.round(height * ratio) };
}
