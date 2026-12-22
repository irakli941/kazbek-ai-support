// Where a typed question lands on the mountain. The place is worked out from the chatbot's reply
// alone: the page that fits best gives the side, and how well it fits gives the height. A question
// the pages don't answer lands on the mist. All of them land on the face the first view shows.

import type { FoundPassage, Told } from "./answer";
import { cameraAt } from "./camera";
import { numberFrom } from "./hash";
import { LOOK, type Triple } from "./look";
import { hidden, inWindow } from "./pick";
import { heightAt, type Relief } from "./relief";
import { FIRST_VIEW } from "./view";

// All a place needs from a reply. Another visitor's question comes with no more than this.
export type Fit = Pick<Told, "kind" | "refuseBelow"> & {
  readonly passages: readonly Pick<FoundPassage, "id" | "score">[];
};

export interface LightPlace {
  readonly position: Triple;
  readonly known: boolean;
}

// What a light's form says, as the brand has it: a heart in a ring waits for a press, a heart is
// answered, and an empty ring is an honest "I don't know".
export type Form = "waiting" | "answered" | "unknown";

const RADIANS = Math.PI / 180;
// The bearings from the summit that the first view shows, from and to. A light on the mist keeps
// clear of the words at the foot on the left.
const SEEN = { known: [58, 178], unknown: [28, 98] } as const;
// A light behind a ridge moves over by this much until it shows.
const MOVES_OVER = 3 * RADIANS;
// A usual window, and how many of its pixels a light keeps from every stop, so a press can tell them apart.
const USUAL = { width: 1440, height: 900, left: 0, up: 0 };
const CLEAR_PX = 44;
// Two questions from one page land this far apart at most, in radians.
const SPREAD = 0.16;
// The reranker is almost never surer than this, so this is where the summit is.
const SUREST = 0.999;
const STEP_KM = 0.04;
// Lights stay this far inside the square, as a share of the way from the middle to its edge.
const FARTHEST = 0.6;
// A question the pages can't answer may land further out, where the mist is.
const FARTHEST_UNKNOWN = 0.85;
const MIST_FROM_KM = 4;
const ABOVE_GROUND_KM = 0.05;

function logit(share: number): number {
  return Math.log(share / (1 - share));
}

// Scores crowd near 0 and near 1, so the height follows their logit, which spreads both ends
// (docs/decisions.md has the comparison).
export function riseOf(score: number, refuseBelow: number): number {
  const from = logit(refuseBelow);
  const clamped = Math.min(SUREST, Math.max(refuseBelow, score));
  return (logit(clamped) - from) / (logit(SUREST) - from);
}

export function pageOf(passageId: string): string {
  const [page = ""] = passageId.split("#");
  return page;
}

export function bearingOf(page: string, question: string, known: boolean): number {
  const [from, to] = SEEN[known ? "known" : "unknown"];
  return (from + numberFrom(page) * (to - from)) * RADIANS + (numberFrom(question) - 0.5) * SPREAD;
}

interface Walk {
  readonly east: number;
  readonly south: number;
  readonly farthest: number;
  readonly isFree: (place: Triple) => boolean;
}

// The first place along the walk where the ground is at or under `level`. Where a ridge keeps
// the whole walk above it, the lowest place on the walk. Places too near a stop are passed over.
function firstUnder(relief: Relief, walk: Walk, fromKm: number, level: number): Triple {
  let lowest: Triple = [0, Number.POSITIVE_INFINITY, 0];
  for (let out = fromKm; out <= walk.farthest; out += STEP_KM) {
    const x = walk.east * out;
    const z = walk.south * out;
    const ground = heightAt(relief, x, z);
    const isFree = walk.isFree([x, ground, z]);
    if (isFree && ground <= level) {
      return [x, ground, z];
    }
    if (isFree && ground < lowest[1]) {
      lowest = [x, ground, z];
    }
  }
  return lowest;
}

function landing(relief: Relief, told: Fit, bearing: number, isFree: Walk["isFree"]): Triple {
  const [best] = told.passages;
  const known = told.kind === "answer" && best !== undefined;
  const walk: Walk = {
    east: Math.sin(bearing),
    south: -Math.cos(bearing),
    farthest: (relief.spanKm / 2) * (known ? FARTHEST : FARTHEST_UNKNOWN),
    isFree,
  };
  const mist = LOOK.mistTopKm * relief.stretch;
  if (!known) {
    const [x, ground, z] = firstUnder(relief, walk, MIST_FROM_KM, mist - ABOVE_GROUND_KM);
    return [x, Math.max(mist, ground) + ABOVE_GROUND_KM, z];
  }
  const lowest = mist + LOOK.mistDepthKm;
  const level = lowest + (heightAt(relief, 0, 0) - lowest) * riseOf(best.score, told.refuseBelow);
  const [x, ground, z] = firstUnder(relief, walk, 0, level);
  return [x, Math.max(ground, lowest) + ABOVE_GROUND_KM, z];
}

export function placeLight(relief: Relief, told: Fit, question: string, stops: readonly Triple[]): LightPlace {
  const known = told.kind === "answer" && told.passages.length > 0;
  const from = bearingOf(pageOf(told.passages[0]?.id ?? ""), question, known);
  const camera = cameraAt(FIRST_VIEW, USUAL.width / USUAL.height, FIRST_VIEW.frame);
  const taken = stops.map((stop) => inWindow(camera, USUAL, stop));
  const isFree = (place: Triple): boolean => {
    const { x, y } = inWindow(camera, USUAL, place);
    return taken.every((stop) => Math.hypot(stop.x - x, stop.y - y) >= CLEAR_PX);
  };
  // Towards the middle of what the view shows, so it never runs off the side.
  const over = from > FIRST_VIEW.turn ? -MOVES_OVER : MOVES_OVER;
  for (let moved = 0; moved * MOVES_OVER < Math.abs(from - FIRST_VIEW.turn); moved++) {
    const position = landing(relief, told, from + over * moved, isFree);
    if (!hidden(relief, camera, position)) {
      return { position, known };
    }
  }
  return { position: landing(relief, told, FIRST_VIEW.turn, isFree), known };
}
