// Where the view stands when the page opens, how far it sways from there, and where it goes for a
// stop or a light.

import { between, type Frame, WHOLE } from "./camera";
import type { Triple } from "./look";
import type { Orbit } from "./orbit";
import type { StopId } from "./stops";

export interface View extends Pick<Orbit, "turn" | "lift"> {
  readonly frame: Frame;
}

const RADIANS = Math.PI / 180;

// The way up in first light, seen from the east-south-east. The pictures shown while the mountain
// loads (opening-*.webp) are of this view.
export const FIRST_VIEW: View = { turn: 116 * RADIANS, lift: 5.5 * RADIANS, frame: WHOLE };

// With stops on the mountain the view goes this far to either side and comes back, so all three
// stay in sight.
export const SWAY = { around: FIRST_VIEW.turn, reach: 13 * RADIANS };

// In front of each stop, close enough to feel the climb, with the way to it in sight.
export const STOP_VIEWS: Readonly<Record<StopId, View>> = {
  trail: { turn: 118 * RADIANS, lift: 12 * RADIANS, frame: { east: 5.6, south: 3.2, up: 5.3, distance: 19 } },
  alpine: { turn: 122 * RADIANS, lift: 12 * RADIANS, frame: { east: 2.9, south: 2.4, up: 5.3, distance: 19 } },
  summit: { turn: 140 * RADIANS, lift: 10 * RADIANS, frame: { east: 0.6, south: 0.9, up: 6, distance: 19 } },
};

// How much of the way to a light the view goes: enough to feel it, and the mountain stays whole.
const LEANS = 0.3;
const CLOSE_KM = 17;
// A light far to the side doesn't pull the view round the mountain.
const MOST_OFF = 0.4;

export function leaningTo([east, up, south]: Triple): View {
  const bearing = Math.atan2(east, -south);
  const off = Math.atan2(Math.sin(bearing - FIRST_VIEW.turn), Math.cos(bearing - FIRST_VIEW.turn));
  return {
    turn: FIRST_VIEW.turn + Math.min(MOST_OFF, Math.max(-MOST_OFF, off)) * LEANS,
    lift: FIRST_VIEW.lift + 2 * RADIANS,
    frame: between(WHOLE, { east, south, up, distance: CLOSE_KM }, LEANS),
  };
}

// Where the view goes for the open stop, or else for the light whose answer is open.
export function viewOf(stop: StopId | undefined, light: Triple | undefined): View {
  if (stop) {
    return STOP_VIEWS[stop];
  }
  return light ? leaningTo(light) : FIRST_VIEW;
}
