// The lamp the pointer carries: it lights the snow on the mountain and the map under the page, as it
// does on the mountain page. A finger has no pointer to follow, and who asked for less motion gets none.

import { page, tree } from "./where.js";

const CARRIES = matchMedia("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)");
const SETTLES = 70; // milliseconds to cover two thirds of the way to the hand

const WALKS = matchMedia("(hover: none) and (prefers-reduced-motion: no-preference)");

// Where there is no pointer, the light on the route carries the lamp down the page (route.js).
// The height in the window, or null when the light isn't on its way.
export function guideLamp(y) {
  const isOn = WALKS.matches && y !== null;
  page.classList.toggle("walks", isOn);
  if (isOn) hold(page.querySelector(":scope > .lamp"), innerWidth / 2, y);
}

function hold(lamp, x, y) {
  const isPage = lamp.parentElement === page;
  const room = isPage ? { left: 0, top: 0, width: innerWidth, height: innerHeight } : lamp.parentElement.getBoundingClientRect();
  const [left, top] = [x - room.left - lamp.offsetWidth / 2, y - room.top - lamp.offsetHeight / 2];
  lamp.style.transform = `translate3d(${left}px, ${top}px, 0)`;
  const { style } = lamp.firstElementChild;
  [style.width, style.height] = [`${room.width}px`, `${room.height}px`];
  style.transform = `translate3d(${-left}px, ${-top}px, 0)`;
}

// A lamp is a round window that moves, and what is seen through it moves back by as much. So the
// browser only shifts two finished pictures and paints nothing.
export function carryLamp() {
  let [toX, toY, x, y, last, lit] = [0, 0, 0, 0, 0, false];

  function place() {
    for (const lamp of tree.querySelectorAll(".lamp")) hold(lamp, x, y);
  }
  function step(now) {
    const share = 1 - Math.exp(-Math.min(50, now - last) / SETTLES);
    last = now;
    x += (toX - x) * share;
    y += (toY - y) * share;
    const near = Math.hypot(toX - x, toY - y) < 0.3;
    if (near) [x, y] = [toX, toY];
    place();
    if (near) last = 0;
    else requestAnimationFrame(step);
  }
  function shine(on) {
    lit = on;
    page.classList.toggle("lit", on);
  }

  addEventListener("pointermove", (event) => {
    if (!CARRIES.matches || event.pointerType !== "mouse") return;
    [toX, toY] = [event.clientX, event.clientY];
    if (!lit) {
      [x, y] = [toX, toY];
      shine(true);
    }
    if (last) return;
    last = performance.now();
    requestAnimationFrame(step);
  }, { passive: true });
  addEventListener("scroll", () => lit && !last && place(), { passive: true });
  document.documentElement.addEventListener("pointerleave", () => shine(false));
}
