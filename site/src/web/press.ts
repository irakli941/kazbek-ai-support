// A press on the picture: the pointer goes down and comes up on nearly the same spot.

// A press that moved further than this many pixels was a try to turn the mountain.
const STILL_PX = 5;

export function onPress(stage: HTMLElement, press: (event: MouseEvent) => void): void {
  let down: { readonly x: number; readonly y: number } | undefined;
  stage.addEventListener("pointerdown", ({ clientX: x, clientY: y }) => {
    down = { x, y };
  });
  stage.addEventListener("click", (event) => {
    if (down && Math.hypot(event.clientX - down.x, event.clientY - down.y) <= STILL_PX) {
      press(event);
    }
  });
}
