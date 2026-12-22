// How the view goes round the mountain: it drifts by itself, and moves to a stop or a light when
// one is chosen. Angles are radians; `turn` is where the camera stands, clockwise from north;
// `lift` is how far it looks down.

export interface Orbit {
  readonly turn: number;
  readonly lift: number;
  // Radians a second.
  readonly speed: number;
}

export interface OrbitLimits {
  // The speed it settles to. Zero for visitors who asked for less motion.
  readonly drift: number;
  // Where there is something to keep in sight: the drift turns back this far from here.
  readonly sway?: { readonly around: number; readonly reach: number };
  // Seconds for a change of speed to be about two thirds done.
  readonly glide: number;
}

export const LIMITS: OrbitLimits = { drift: (2 * Math.PI) / 260, glide: 1.1 };

const FULL_TURN = Math.PI * 2;

// The shorter way round from one turn to another.
function angleTo(from: number, to: number): number {
  return ((((to - from) % FULL_TURN) + FULL_TURN * 1.5) % FULL_TURN) - Math.PI;
}

// It keeps going the way it went. Where the drift sways, it comes back from too far on either side.
function drifting(orbit: Orbit, { sway }: OrbitLimits): 1 | -1 {
  const off = sway ? angleTo(sway.around, orbit.turn) : 0;
  if (sway && Math.abs(off) > sway.reach) {
    return off > 0 ? -1 : 1;
  }
  return orbit.speed < 0 ? -1 : 1;
}

export function advance(orbit: Orbit, seconds: number, limits: OrbitLimits): Orbit {
  const rest = limits.drift * drifting(orbit, limits);
  const keep = Math.exp(-Math.max(0, seconds) / limits.glide);
  const speed = rest + (orbit.speed - rest) * keep;
  // The exact distance covered while the speed changes, so a slow frame lands where a fast one would.
  const turn = orbit.turn + rest * Math.max(0, seconds) + (orbit.speed - rest) * limits.glide * (1 - keep);
  return { ...orbit, turn, speed };
}

export interface Turned {
  readonly orbit: Orbit;
  readonly arrived: boolean;
}

// Closer than this to where it is going, the view has arrived.
const ARRIVED = 0.004;

// Moves the view to stand somewhere else, the shorter way round, fast at first and then gently.
// `settle` is the seconds it takes to cover about two thirds of what is left; with 0 the view is
// there at once, which is how a visitor who asked for less motion gets it.
export function turnToward(orbit: Orbit, to: Pick<Orbit, "turn" | "lift">, seconds: number, settle: number): Turned {
  const left = angleTo(orbit.turn, to.turn);
  const rise = to.lift - orbit.lift;
  const covered = settle > 0 ? 1 - Math.exp(-seconds / settle) : 1;
  const arrived = Math.max(Math.abs(left), Math.abs(rise)) * (1 - covered) < ARRIVED;
  const share = arrived ? 1 : covered;
  return { orbit: { turn: orbit.turn + left * share, lift: orbit.lift + rise * share, speed: 0 }, arrived };
}
