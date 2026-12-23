// The way down from the mountain to the test results. How far the page is scrolled says how much of it
// is done, so going back up plays it backwards.

import { between, type Frame, WHOLE } from "./camera";

// Where the view stands behind the results: further back, with the mountain moved down by this share of
// the window. Only its peaks are then over the foot, under the last of the lights.
const AWAY: Frame = { ...WHOLE, distance: WHOLE.distance * 1.22 };
const SINKS = 0.485;
// It has sunk when this much of the way is done, before the results' words get to where it stood.
const SUNK = 0.8;
// Seconds to cover about two thirds of the way to where the page is: a mouse wheel moves it in steps.
const SETTLES = 0.09;
// Shares of the way down: the signs on the mountain leave, and the results have taken the window.
const LEAVES = 0.12;
const ARRIVES = 0.7;
// The words begin to go out as soon as the page moves, and are gone before the corner is over them.
const WORDS_GO = 0.04;
const WORDS_GONE = 0.28;

export type Place = "mountain" | "between" | "results";

export function placeAt(share: number): Place {
  if (share < LEAVES) {
    return "mountain";
  }
  return share < ARRIVES ? "between" : "results";
}

// How much of the way is done, for a page scrolled this far and results that begin there.
export function shareDown(scrolled: number, resultsAt: number): number {
  return resultsAt > 0 ? Math.min(1, Math.max(0, scrolled / resultsAt)) : 0;
}

// Asked for less motion, the mountain changes its place once and doesn't follow the scroll.
export function follow(share: number, goal: number, seconds: number, calm: boolean): number {
  if (calm) {
    return goal < 0.5 ? 0 : 1;
  }
  const next = share + (goal - share) * (1 - Math.exp(-seconds / SETTLES));
  return Math.abs(goal - next) < 0.0005 ? goal : next;
}

// It starts gently and lands gently.
function eased(share: number): number {
  const done = Math.min(1, share / SUNK);
  return done * done * (3 - 2 * done);
}

export function frameDown(frame: Frame, share: number): Frame {
  return share === 0 ? frame : between(frame, AWAY, eased(share));
}

// How far up the picture stands, in windows, when it stands `up` before the way down.
export function upDown(up: number, share: number): number {
  return up + (-SINKS - up) * eased(share);
}

// How dark the night over the mountain is.
export function nightDown(share: number): number {
  return eased(share);
}

// How much the first screen's own words still show.
export function wordsDown(share: number): number {
  return 1 - Math.min(1, Math.max(0, (share - WORDS_GO) / (WORDS_GONE - WORDS_GO)));
}
