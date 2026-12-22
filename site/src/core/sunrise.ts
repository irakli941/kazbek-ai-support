// Where the sun stands and what colour its light is, from the seconds since the page opened.

import { LOOK, type Triple } from "./look";

export interface Sun {
  // A unit vector towards the sun: x east, y up, z south, in the stretched world.
  readonly direction: Triple;
  // How steeply the sunlight climbs. A point is lit when this is above the slope up to the
  // highest ground between it and the sun.
  readonly slope: number;
  // 0 before first light, 1 when the sky has its dawn colours.
  readonly dawn: number;
  readonly colour: Triple;
}

const RADIANS = Math.PI / 180;
// How bright full sunlight is, where a white page is 1. Above 1 so lit snow comes out white.
const SUNLIGHT = 1.2;

function unit(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export function sunAt(seconds: number, azimuth: number, stretch: number): Sun {
  const risen = 1 - (1 - unit(seconds / LOOK.sunriseSeconds)) ** 3;
  const elevation = LOOK.sunFrom + (LOOK.sunTo - LOOK.sunFrom) * risen;
  const slope = Math.tan(elevation * RADIANS) * stretch;
  const east = Math.sin(azimuth * RADIANS);
  const south = -Math.cos(azimuth * RADIANS);
  const length = Math.hypot(east, slope, south);
  const up = unit((elevation + 2) / 6);
  const dawn = up * up * (3 - 2 * up);
  // White light that grows as the sun climbs: the snow goes from grey to white.
  const strength = SUNLIGHT * (0.4 + 0.6 * dawn);
  return {
    direction: [east / length, slope / length, south / length],
    slope,
    dawn,
    colour: [strength, strength, strength],
  };
}
