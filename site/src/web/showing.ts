// What is on screen now. One object, changed in place by what the visitor opens and by each frame.

import type { Frame } from "../core/camera";
import type { Orbit } from "../core/orbit";

export interface Showing {
  orbit: Orbit;
  // Where the view is moving to.
  heading: Pick<Orbit, "turn" | "lift"> | undefined;
  // What the view circles now, and what it is moving to.
  frame: Frame;
  framing: Frame;
  // The card is open, so the view doesn't drift away from it.
  still: boolean;
  // Seconds on the page's own clock at the last frame.
  seconds: number;
  // While building: the moment of the sunrise the picture is held at.
  frozenAt: number | undefined;
}
