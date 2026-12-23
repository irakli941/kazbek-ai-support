import logoUrl from "../../store/brand/logo-white.svg";
import { between } from "./core/camera";
import { type Clock, startClock, tick } from "./core/clock";
import { frameDown } from "./core/descent";
import { LOOK } from "./core/look";
import { moonLit, moonPhase } from "./core/moon";
import { advance, LIMITS, type OrbitLimits, turnToward } from "./core/orbit";
import { measureAgain, paced, startPace } from "./core/pace";
import { buildRelief, type Relief } from "./core/relief";
import { switchesFor } from "./core/switches";
import { FIRST_VIEW, SWAY } from "./core/view";
import { GROUND_URL, loadTerrain } from "./services/terrain-files";
import type { Asking, AskingParts } from "./web/asking";
import { Descent } from "./web/descent";
import { startLinks } from "./web/links";
import { createMountain, type Mountain } from "./web/mountain";
import { Results } from "./web/results";
import type { Showing } from "./web/showing";
import { loadGround } from "./web/textures";

// When the view starts: seconds into the sunrise, as the sun reaches the summit. The pictures shown while the
// mountain loads (opening-*.webp) are of this view and moment, so the 3D one takes over unseen.
const OPENS_AT = 1.5;
// A frame is never taken to be longer than this many seconds (core/clock.ts).
const LONGEST_FRAME = 0.1;
// Seconds for the view to cover about two thirds of the way to a stop or a light.
const TURN_SETTLES = 0.7;

interface Limits extends OrbitLimits {
  // The visitor asked for less motion, so the view is where it is going at once.
  readonly calm: boolean;
}

function element<T extends HTMLElement>(id: string): T {
  const found = document.querySelector<T>(`#${id}`);
  if (!found) {
    throw new Error(`The page has no #${id}.`);
  }
  return found;
}

async function loadMountain(): Promise<{ mountain: Mountain; relief: Relief }> {
  if (!document.createElement("canvas").getContext("webgl2")) {
    throw new Error("This browser can't draw 3D pictures (it has no WebGL 2), so here is a still one.");
  }
  if (!("DecompressionStream" in globalThis)) {
    throw new Error("This browser is too old to unpack the mountain, so here is a still picture of it.");
  }
  const [files, ground] = await Promise.all([loadTerrain(), loadGround(GROUND_URL)]);
  const relief = buildRelief(files.meta, files.heights, files.light, {
    stretch: LOOK.stretch,
    sinkFrom: LOOK.sinkFrom,
    meshEvery: LOOK.meshEvery,
  });
  return { mountain: createMountain(relief, ground, files.meta.sunAzimuth), relief };
}

// One frame's worth of moving: towards a stop or a light when one is open, otherwise the drift.
function moved(showing: Showing, step: number, limits: Limits): void {
  showing.near = between(showing.near, showing.framing, limits.calm ? 1 : 1 - Math.exp(-step / TURN_SETTLES));
  showing.frame = frameDown(showing.near, showing.down);
  if (showing.heading === undefined) {
    showing.orbit = advance(showing.orbit, step, showing.still ? { ...limits, drift: 0 } : limits);
    return;
  }
  const turn = turnToward(showing.orbit, showing.heading, step, limits.calm ? 0 : TURN_SETTLES);
  showing.orbit = turn.orbit;
  if (turn.arrived) {
    showing.heading = undefined;
  }
}

interface Running {
  readonly mountain: Mountain;
  readonly showing: Showing;
  readonly descent: Descent;
  readonly limits: () => Limits;
  readonly asking: () => Asking | undefined;
}

function run({ mountain, showing, descent, limits, asking }: Running): void {
  let clock: Clock | undefined;
  let pace = startPace();
  globalThis.addEventListener("resize", () => {
    pace = measureAgain(pace);
  });
  const frame = (now: number): void => {
    const limit = limits();
    const next = clock ? tick(clock, now, LONGEST_FRAME) : startClock(now);
    // Under the test results nobody sees the mountain, so it rests.
    if (!descent.frame(next.step, limit.calm)) {
      clock = clock && { ...clock, at: now };
      requestAnimationFrame(frame);
      return;
    }
    showing.down = descent.share;
    if (clock) {
      const held = paced(pace, now - clock.at);
      if (held.share !== pace.share) {
        mountain.drawShare(held.share);
      }
      pace = held;
    }
    clock = next;
    moved(showing, clock.step, limit);
    asking()?.frame(clock.step, limit.calm);
    showing.seconds = showing.frozenAt ?? OPENS_AT + clock.elapsed;
    mountain.draw(showing);
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

async function startAsking(parts: Omit<AskingParts, "credit" | "switches">): Promise<Asking> {
  const { startAsking: started } = await import("./web/asking");
  return started({ ...parts, credit: element("credit"), switches: switchesFor(location.search) });
}

// Each publishing gives the files new names. A page opened just before it asks for a file that is gone,
// so it is loaded again, once.
globalThis.addEventListener("vite:preloadError", (event) => {
  const [visit] = performance.getEntriesByType("navigation");
  if (visit instanceof PerformanceNavigationTiming && visit.type !== "reload") {
    event.preventDefault();
    location.reload();
  }
});

function firstShowing(speed: number): Showing {
  const { turn, lift, frame } = FIRST_VIEW;
  return {
    orbit: { turn, lift, speed },
    heading: undefined,
    near: frame,
    framing: frame,
    frame,
    down: 0,
    still: false,
    seconds: 0,
    frozenAt: undefined,
  };
}

async function start(): Promise<void> {
  const links = startLinks({
    pages: element("pages"),
    mountain: element("mountain"),
    results: element("to-results"),
    below: element("below"),
    missing: element("missing"),
    languages: element("languages"),
  });
  const results = element("results");
  // The way down works without the mountain too, over the still picture.
  const descent = new Descent({
    results: new Results(results),
    night: element("night"),
    opening: element("opening"),
    mountain: element("mountain"),
    toResults: element("to-results"),
  });
  const stage = element("stage");
  element<HTMLImageElement>("logo").src = logoUrl;
  const phase = moonPhase(new Date());
  // Written before the mountain loads, so the title doesn't move when it arrives.
  element("moon").textContent = ` Tonight's moon, ${Math.round(moonLit(phase) * 100)}% lit.`;
  const { mountain, relief } = await loadMountain();
  stage.append(mountain.canvas);
  mountain.showMoon(phase);
  mountain.resize();
  globalThis.addEventListener("resize", mountain.resize);

  const calm = globalThis.matchMedia("(prefers-reduced-motion: reduce)");
  const limits = (): Limits => ({
    ...LIMITS,
    sway: SWAY,
    drift: calm.matches ? 0 : LIMITS.drift,
    calm: calm.matches,
  });
  const showing = firstShowing(limits().drift);
  // The mountain moves first; the stops join it when they arrive.
  let asking: Asking | undefined;
  run({ mountain, showing, descent, limits, asking: () => asking });
  stage.classList.add("ready");
  if (import.meta.env.DEV) {
    const { buildTools } = await import("./web/dev");
    buildTools(mountain, showing, relief);
  }
  asking = await startAsking({
    links,
    stage,
    descent,
    opening: element("opening"),
    results,
    mountain,
    relief,
    showing,
  });
}

function showFailure(error: unknown): void {
  document.body.classList.add("still-picture");
  element("place-note").textContent = error instanceof Error ? error.message : "The mountain could not be drawn.";
  const retry = element("retry");
  retry.addEventListener("click", () => location.reload());
  retry.hidden = false;
  // The browser's own report keeps the whole error, for whoever opens the console.
  reportError(error);
}

start().catch(showFailure);
