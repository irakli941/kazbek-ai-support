// The pointer over the mountain: a lamp that lights the slopes around it, and the track it
// presses into the snow and the mist.
// Only for a mouse, and only when the visitor hasn't asked for less motion.

import type { CameraPlace } from "../core/camera";
import type { Pane } from "../core/pick";
import type { Relief } from "../core/relief";
import { type Lamp, lampAfter, lampReach, Trail, under } from "../core/trail";
import type { Mountain } from "./mountain";

export interface Pointer {
  // Once a frame, with the view that is about to be drawn.
  readonly frame: (camera: CameraPlace, pane: Pane, now: number) => void;
}

// More places than a hand passes between two frames.
const MOST_PASSED = 64;

export function createPointer(grounds: readonly HTMLElement[], mountain: Mountain, relief: Relief): Pointer {
  const trail = new Trail();
  const moves = matchMedia("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)");
  let passed: { x: number; y: number }[] = [];
  let left = false;
  let lamp: Lamp | undefined;
  let over: { x: number; y: number } | undefined;
  let before = 0;
  const moved = (event: PointerEvent): void => {
    if (event.pointerType !== "mouse") {
      return;
    }
    over = { x: event.clientX, y: event.clientY };
    // A fast hand passes several places between two frames, and the browser remembers them.
    const all = event.getCoalescedEvents();
    const places = (all.length > 0 ? all : [event]).map(({ clientX, clientY }) => ({ x: clientX, y: clientY }));
    // While the mountain rests under the test results no frame takes them.
    passed = [...passed, ...places].slice(-MOST_PASSED);
  };
  const gone = (): void => {
    left = true;
    over = undefined;
  };
  for (const ground of grounds) {
    ground.addEventListener("pointermove", moved);
    ground.addEventListener("pointerleave", gone);
  }
  return {
    frame: (camera, pane, now) => {
      if (moves.matches) {
        for (const at of passed) {
          trail.move(relief, camera, { ...at, pane }, now);
        }
      }
      passed = [];
      if (left) {
        trail.lift();
        left = false;
      }
      const depths = trail.depths(now);
      mountain.showTrail(trail.steps, depths);
      const ground = over && moves.matches ? under(relief, camera, { ...over, pane }) : undefined;
      lamp = lampAfter(lamp, ground, ground ? lampReach(camera, pane, ground) : 1, Math.max(0, now - before));
      before = now;
      mountain.showLamp(lamp);
    },
  };
}
