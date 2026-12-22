// The page's own time. It counts frames, each at most `longest` seconds, so the time a tab spent
// hidden or loading is not counted and the sunrise and the mist carry on where they were.

export interface Clock {
  // The browser's time at the last frame, in milliseconds.
  readonly at: number;
  // Seconds the page has been drawing, and how many of them the last frame added.
  readonly elapsed: number;
  readonly step: number;
}

export function startClock(now: number): Clock {
  return { at: now, elapsed: 0, step: 0 };
}

export function tick(clock: Clock, now: number, longest: number): Clock {
  const step = Math.min(Math.max(0, (now - clock.at) / 1000), longest);
  return { at: now, elapsed: clock.elapsed + step, step };
}
