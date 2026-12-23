// When the lights of the results rise: once, as soon as they or their title have come far enough up.

import { isInside } from "./where.js";

// How much of the lights shows before they rise. On the mountain page they come into sight from below.
const SEEN = isInside ? 0.6 : 0.2;
// A low window never shows that much of them, so the title is enough once it is where "Test results"
// brings it: this many pixels from the top. Any sooner and the lights would rise below the window.
const ARRIVED = 160;

export function onArrival(lights, title, rise) {
  let isUp = false;
  const look = (entries) => {
    if (isUp || !entries.at(-1).isIntersecting) return;
    isUp = true;
    for (const watcher of watchers) watcher.disconnect();
    rise();
  };
  const watchers = [new IntersectionObserver(look, { threshold: SEEN }), new IntersectionObserver(look, { rootMargin: `100000px 0px ${ARRIVED - innerHeight}px` })];
  watchers[0].observe(lights);
  watchers[1].observe(title);
}
