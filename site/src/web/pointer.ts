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

export function createPointer(stage: HTMLElement, mountain: Mountain, relief: Relief): Pointer {
  const trail = new Trail();
  const moves = matchMedia("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)");
  let passed: { x: number; y: number }[] = [];
  let left = false;
  let lamp: Lamp | undefined;
  let over: { x: number; y: number } | undefined;
  let before = 0;
  stage.addEventListener("pointermove", (event) => {
    if (event.pointerType !== "mouse") {
      return;
    }
    over = { x: event.clientX, y: event.clientY };
    // A fast hand passes several places between two frames, and the browser remembers them.
    const all = event.getCoalescedEvents();
    passed.push(...(all.length > 0 ? all : [event]).map(({ clientX, clientY }) => ({ x: clientX, y: clientY })));
  });
  stage.addEventListener("pointerleave", () => {
    left = true;
    over = undefined;
  });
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
