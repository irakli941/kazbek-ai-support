// How many of the pixels to draw, so that a slow computer still shows a moving mountain.
// It only goes down, straight to the size that should do. If that didn't make the frames shorter,
// it goes back for good: then something else holds the page, such as a browser saving the battery.

// Longer than this many milliseconds, and the movement is seen to stutter.
const SLOW = 25;
// What a frame should take then. A screen shows a frame only when it refreshes, every 16.7 ms on
// most, so anything over that would read as twice as long and look like no help at all.
const AIM = 15;
const SMALLEST = 0.22;
// Frames looked at together, after some that still pay for the start or for the new size. They
// cover some seconds, so a computer that is busy for a moment keeps its sharp picture.
const PASSED_OVER = 12;
const FEWEST = 24;
const LOOKED_AT_MS = 3000;
// The time a tab was hidden counts as no more than this.
const LONGEST = 250;
// Fewer pixels helped when a frame takes at most this share of what it took.
const HELPED = 0.9;

export interface Pace {
  // The share of the pixels to draw.
  readonly share: number;
  readonly passed: number;
  readonly frames: readonly number[];
  readonly lasted: number;
  // The share before it last went down, until that is judged, and what a frame took there.
  readonly before: { readonly share: number; readonly took: number } | undefined;
  readonly settled: boolean;
}

function at(share: number, before?: Pace["before"], settled = false): Pace {
  return { share, passed: 0, frames: [], lasted: 0, before, settled };
}

export function startPace(): Pace {
  return at(1);
}

// The window has a new size: what was measured says nothing about it.
export function measureAgain({ share }: Pace): Pace {
  return at(share);
}

// The pace after one more frame, which took this many milliseconds.
export function paced(pace: Pace, took: number): Pace {
  if (pace.settled) {
    return pace;
  }
  if (pace.passed < PASSED_OVER) {
    return { ...pace, passed: pace.passed + 1 };
  }
  const frames = [...pace.frames, took];
  const lasted = pace.lasted + Math.min(took, LONGEST);
  if (frames.length < FEWEST || lasted < LOOKED_AT_MS) {
    return { ...pace, frames, lasted };
  }
  const usual = frames.sort((a, b) => a - b)[Math.floor(frames.length / 2)] ?? 0;
  if (pace.before && usual > pace.before.took * HELPED) {
    return at(pace.before.share, undefined, true);
  }
  if (usual > SLOW && pace.share > SMALLEST) {
    return at(Math.max((pace.share * AIM) / usual, SMALLEST), { share: pace.share, took: usual });
  }
  return at(pace.share);
}
