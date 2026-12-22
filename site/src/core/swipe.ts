// Signing with a swipe: how far the hand is along the track, and whether letting go there signs.

export interface Swipe {
  // Pixels from the track's start, and how many there are to its end.
  readonly at: number;
  readonly length: number;
  // Pixels a millisecond, to the right, over the last moment before letting go.
  readonly speed: number;
}

const SIGNED_FROM = 0.85;
// A flick carries on for about this many milliseconds, but only once it is clearly a swipe.
const CARRIES_MS = 180;
const FLICK_FROM = 0.3;

export function share({ at, length }: Pick<Swipe, "at" | "length">): number {
  return length > 0 ? Math.min(1, Math.max(0, at / length)) : 0;
}

export function signs(swipe: Swipe): boolean {
  const reached = share(swipe);
  const thrown = share({ at: swipe.at + swipe.speed * CARRIES_MS, length: swipe.length });
  // Pulled back at the last moment is a change of mind, however far it had come.
  return swipe.speed >= -0.1 && (reached >= SIGNED_FROM || (reached >= FLICK_FROM && thrown >= SIGNED_FROM));
}
