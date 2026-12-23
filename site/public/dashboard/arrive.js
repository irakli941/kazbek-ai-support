// What a row's drawing does when the reader gets to it, once. Only marks move: every word and number is
// there from the start, so nothing has to be waited for. The moves are in down.css.

import { tree } from "./where.js";

const CALM = matchMedia("(prefers-reduced-motion: reduce)");
const ROWS = ".job tbody tr, .caught tbody tr, .target li";
const seen = new Set(); // rows that have arrived, so a change of language doesn't play them again

const watcher = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting, boundingClientRect, rootBounds } of entries) {
    // A row above the window when the page opens further down is simply there.
    const isPassed = !isIntersecting && boundingClientRect.bottom < (rootBounds?.top ?? 0);
    if (!(isIntersecting || isPassed)) continue;
    arrive(target, isIntersecting);
  }
}, { rootMargin: "0px 0px -14%", threshold: 0.4 });

function arrive(row, isPlayed) {
  watcher.unobserve(row);
  seen.add(row.dataset.row);
  row.classList.remove("waiting");
  row.classList.toggle("came", isPlayed);
}

// A keyboard can reach a row before the scroll does.
tree.addEventListener("focusin", ({ target }) => {
  const row = target.closest(".waiting");
  if (row) arrive(row, false);
});

export function letArrive(sections) {
  watcher.disconnect();
  if (CALM.matches) return;
  for (const [index, row] of sections.querySelectorAll(ROWS).entries()) {
    row.dataset.row = index;
    if (seen.has(row.dataset.row)) continue;
    row.querySelectorAll(".cell").forEach((cell, at) => { cell.style.setProperty("--i", at); });
    row.classList.add("waiting");
    watcher.observe(row);
  }
}
