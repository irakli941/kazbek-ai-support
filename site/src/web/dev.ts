// Tools for building the page, loaded only by the dev server. They hold one view at one moment so
// pictures can be compared, and time a frame where a hidden tab's frame rate says nothing.
//
//   ?turn=116&lift=5.5&at=30   opens on that view, that many seconds into the sunrise
//   ?bare                      hides the words and the moon, for the still pictures in public/
//   ?moon=0.25                 the moon at a quarter of its way round: 0 new, 0.5 full
//   ?lights                    puts sample lights on the mountain, to judge where they land
//   view(285)                  in the console: another view, without loading again
//   bench()                    in the console: milliseconds one frame costs

import type { Told } from "../core/answer";
import { placeLight } from "../core/lights";
import type { Relief } from "../core/relief";
import type { Mountain } from "./mountain";
import type { Showing } from "./showing";

const RADIANS = Math.PI / 180;
const DEFAULT_LIFT = 5.5;
const DEFAULT_AT = 30;

function hold(showing: Showing, turn: number, lift: number, at: number): void {
  showing.orbit = { turn: turn * RADIANS, lift: lift * RADIANS, speed: 0 };
  showing.still = true;
  showing.frozenAt = at;
}

function holdFromAddress(showing: Showing): void {
  const asked = new URLSearchParams(location.search);
  if (asked.has("bare")) {
    document.body.classList.add("bare");
  }
  if (!asked.has("turn")) {
    return;
  }
  hold(
    showing,
    Number(asked.get("turn")),
    Number(asked.get("lift") ?? DEFAULT_LIFT),
    Number(asked.get("at") ?? DEFAULT_AT),
  );
  // A held view appears at once, so a picture of it can be taken straight away.
  document.querySelector<HTMLElement>("#stage")?.style.setProperty("transition", "none");
}

// Pages of the shop and how well each fitted a made-up question; under 0.003 the pages don't know.
const SAMPLES: readonly (readonly [string, number])[] = [
  ["returns", 0.976],
  ["returns", 0.6],
  ["shipping", 0.42],
  ["shipping", 0.93],
  ["tent-guide", 0.934],
  ["trail-club", 0.08],
  ["warranty", 0.995],
  ["clothing-sizes", 0.3],
  ["care-waterproof", 0.85],
  ["shops", 0.0005],
  ["account", 0.001],
  ["discounts", 0.02],
];
const REFUSE_BELOW = 0.003;

function sampleLights(mountain: Mountain, relief: Relief, at: number): void {
  const lights = SAMPLES.map(([page, score], index) => {
    const told: Told = {
      kind: score < REFUSE_BELOW ? "unknown" : "answer",
      text: "",
      lang: "en",
      searched: "",
      how: "typed",
      passages: [
        { id: `${page}#one`, title: page, text: "", lang: "en", score, byKeywords: 1, byMeaning: 1, cited: 1 },
      ],
      refuseBelow: REFUSE_BELOW,
      model: undefined,
      seconds: 1,
    };
    const { position, known } = placeLight(relief, told, `sample ${index}`, []);
    return { position, form: known ? ("answered" as const) : ("unknown" as const), chosen: false, bornAt: at - 5 };
  });
  mountain.showLights(lights);
}

function bench(mountain: Mountain, showing: Showing, frames: number): number {
  const gl = mountain.canvas.getContext("webgl2");
  const pixel = new Uint8Array(4);
  // Reading a pixel back makes the graphics chip finish what it was given.
  gl?.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
  const started = performance.now();
  for (let i = 0; i < frames; i++) {
    mountain.draw({ ...showing, seconds: (showing.frozenAt ?? DEFAULT_AT) + i / 60 });
  }
  gl?.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
  return (performance.now() - started) / frames;
}

export function buildTools(mountain: Mountain, showing: Showing, relief: Relief): void {
  holdFromAddress(showing);
  const address = new URLSearchParams(location.search);
  // A still picture is shown on any night, so it can't have a moon.
  if (address.has("bare")) {
    mountain.showMoon(undefined);
  } else if (address.has("moon")) {
    mountain.showMoon(Number(address.get("moon")) * 2 * Math.PI);
  }
  if (address.has("lights")) {
    sampleLights(mountain, relief, showing.frozenAt ?? 0);
  }
  Object.assign(globalThis, {
    bench: (frames = 30): number => bench(mountain, showing, frames),
    view: (turn: number, lift = DEFAULT_LIFT, at = DEFAULT_AT): void => {
      hold(showing, turn, lift, at);
      mountain.draw({ ...showing, seconds: at });
    },
  });
}
