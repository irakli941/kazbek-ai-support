// Draws the mountain: the terrain under a dawn sky, then the mist and air over it, then a soft
// glow and the film look. Everything here is three.js; the shape and the motion come from core.

import {
  DepthTexture,
  HalfFloatType,
  PerspectiveCamera,
  Scene,
  type Texture,
  WebGLRenderer,
  WebGLRenderTarget,
} from "three";
import type { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import type { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { cameraAt, drawnSize, type Frame } from "../core/camera";
import { nightDown } from "../core/descent";
import { LOOK } from "../core/look";
import type { Orbit } from "../core/orbit";
import type { Pane } from "../core/pick";
import type { Relief } from "../core/relief";
import type { Way } from "../core/route";
import { sunAt } from "../core/sunrise";
import type { Lamp, Step } from "../core/trail";
import { createGlow, storeSmall } from "./light-store";
import { createLights, type Lights, type ShownLight } from "./lights";
import { airPass, domePass, gradePass, type Shared, sharedNumbers, terrainMesh } from "./passes";
import { createRouteLine, type RouteLine } from "./route-line";

const RADIANS = Math.PI / 180;

export interface Mountain {
  readonly canvas: HTMLCanvasElement;
  readonly draw: (showing: Drawn) => void;
  // Moves the picture this many CSS pixels left and up, out from under the card.
  readonly shift: (left: number, up: number) => void;
  readonly pane: () => Pane;
  // What the pointer carries: its lamp, and its last steps with how deep each still is.
  readonly showLamp: (lamp: Lamp) => void;
  readonly showTrail: (steps: readonly Step[], depths: readonly number[]) => void;
  readonly resize: () => void;
  // Draws this share of the pixels from now on.
  readonly drawShare: (share: number) => void;
  readonly showRoute: (way: Way) => void;
  // The route is drawn bright from the church up to this share of it.
  readonly reach: (share: number) => void;
  readonly showLights: (lights: readonly ShownLight[]) => void;
  // The moon in this phase (core/moon.ts), or no moon.
  readonly showMoon: (phase: number | undefined) => void;
}

export interface Drawn {
  readonly orbit: Orbit;
  readonly frame: Frame;
  readonly seconds: number;
  // How much of the way down to the test results is done.
  readonly down: number;
}

interface Rig {
  readonly renderer: WebGLRenderer;
  readonly camera: PerspectiveCamera;
  readonly shared: Shared;
  readonly scene: Scene;
  // The sky and terrain are drawn here, then the mist, air and lights here, then the film look
  // to the screen.
  readonly drawn: WebGLRenderTarget;
  readonly aired: WebGLRenderTarget;
  readonly dome: FullScreenQuad;
  readonly air: FullScreenQuad;
  readonly lights: Lights;
  readonly route: RouteLine;
  readonly glow: UnrealBloomPass;
  readonly grade: FullScreenQuad;
  readonly sunAzimuth: number;
  readonly stretch: number;
  pane: Pane;
  share: number;
  // The size it was last made for.
  madeFor: string;
}

function build(relief: Relief, ground: Texture, sunAzimuth: number): Rig {
  const renderer = new WebGLRenderer({ antialias: false, powerPreference: "high-performance" });
  renderer.autoClear = false;
  const camera = new PerspectiveCamera(LOOK.fieldOfView, 1, 1, 900);
  const shared = sharedNumbers(camera);
  const terrain = terrainMesh(relief, ground, shared);
  const scene = new Scene();
  scene.add(terrain);
  const depth = new DepthTexture(1, 1);
  const drawn = new WebGLRenderTarget(1, 1, { samples: 4, depthTexture: depth });
  storeSmall(renderer, drawn.texture);
  const aired = new WebGLRenderTarget(1, 1, { type: HalfFloatType });
  return {
    renderer,
    camera,
    shared,
    scene,
    drawn,
    aired,
    dome: domePass(shared),
    air: airPass(drawn, relief.stretch, shared),
    lights: createLights(depth, camera, shared),
    route: createRouteLine(depth, camera, shared),
    glow: createGlow(renderer),
    grade: gradePass(aired, shared),
    sunAzimuth,
    stretch: relief.stretch,
    pane: { width: 1, height: 1, left: 0, up: 0 },
    share: 1,
    madeFor: "",
  };
}

function shift(rig: Rig, pane: Pane): void {
  rig.pane = pane;
  rig.camera.setViewOffset(pane.width, pane.height, pane.left, pane.up, pane.width, pane.height);
}

function resize(rig: Rig): void {
  const canvas = rig.renderer.domElement;
  const width = Math.max(1, canvas.clientWidth);
  const height = Math.max(1, canvas.clientHeight);
  const size = drawnSize(width, height, globalThis.devicePixelRatio, rig.share);
  // A phone's address bar resizes the window in the middle of a scroll, and the canvas stays as it is.
  const madeFor = `${width} ${height} ${size.ratio}`;
  if (madeFor === rig.madeFor) {
    return;
  }
  rig.madeFor = madeFor;
  rig.renderer.setPixelRatio(size.ratio);
  rig.renderer.setSize(width, height, false);
  rig.drawn.setSize(size.width, size.height);
  rig.aired.setSize(size.width, size.height);
  rig.glow.setSize(size.width, size.height);
  rig.shared.size.value.set(size.width, size.height);
  rig.shared.ratio.value = size.ratio;
  rig.shared.pixel.value = (2 * Math.tan((LOOK.fieldOfView * RADIANS) / 2)) / size.height;
  rig.camera.aspect = width / height;
  shift(rig, { ...rig.pane, width, height });
}

function place(rig: Rig, { orbit, frame, seconds, down }: Drawn): void {
  const { shared, camera } = rig;
  const sun = sunAt(seconds, rig.sunAzimuth, rig.stretch);
  shared.time.value = seconds;
  shared.moonShows.value = 1 - nightDown(down);
  shared.sunSlope.value = sun.slope;
  shared.dawn.value = sun.dawn;
  shared.sunDir.value.set(...sun.direction);
  shared.sunColour.value.set(...sun.colour);
  const at = cameraAt(orbit, camera.aspect, frame);
  camera.position.set(...at.position);
  camera.lookAt(...at.lookAt);
  camera.updateMatrixWorld();
}

function draw(rig: Rig, drawn: Drawn): void {
  const { renderer } = rig;
  place(rig, drawn);

  renderer.setRenderTarget(rig.drawn);
  renderer.clear();
  rig.dome.render(renderer);
  renderer.render(rig.scene, rig.camera);

  renderer.setRenderTarget(rig.aired);
  rig.air.render(renderer);
  renderer.render(rig.route.mesh, rig.camera);
  renderer.render(rig.lights.points, rig.camera);
  rig.glow.render(renderer, rig.aired, rig.aired, 0, false);

  renderer.setRenderTarget(null);
  rig.grade.render(renderer);
}

// How far beside a step its track reaches, in half widths (trail.glsl).
const TRACK_REACH = 3;

function showTrail({ trail, trailSteps, trailBox }: Shared, steps: readonly Step[], depths: readonly number[]): void {
  trailSteps.value = steps.length;
  let [west, north] = [Number.POSITIVE_INFINITY, Number.POSITIVE_INFINITY];
  let [east, south] = [Number.NEGATIVE_INFINITY, Number.NEGATIVE_INFINITY];
  for (const [index, { place: at, widthKm, joined }] of steps.entries()) {
    const [x, , z] = at;
    trail.value[index]?.set(x, z, depths[index] ?? 0, joined ? widthKm : -widthKm);
    const reach = widthKm * TRACK_REACH;
    [west, north] = [Math.min(west, x - reach), Math.min(north, z - reach)];
    [east, south] = [Math.max(east, x + reach), Math.max(south, z + reach)];
  }
  trailBox.value.set(west, north, east, south);
}

export function createMountain(relief: Relief, ground: Texture, sunAzimuth: number): Mountain {
  const rig = build(relief, ground, sunAzimuth);
  resize(rig);
  return {
    canvas: rig.renderer.domElement,
    draw: (showing) => draw(rig, showing),
    shift: (left, up) => shift(rig, { ...rig.pane, left, up }),
    pane: () => rig.pane,
    showLamp: ({ place: [x, y, z], reachKm, lit }) => {
      rig.shared.lamp.value.set(x, y, z, reachKm);
      rig.shared.lampLit.value = lit;
    },
    showTrail: (steps, depths) => showTrail(rig.shared, steps, depths),
    resize: () => resize(rig),
    drawShare: (share) => {
      rig.share = share;
      resize(rig);
    },
    showRoute: rig.route.show,
    reach: rig.route.reach,
    showLights: rig.lights.show,
    showMoon: (phase) => {
      const light = rig.shared.moonLight.value;
      if (phase === undefined) {
        light.set(0, 0, 0);
      } else {
        light.set(Math.sin(phase), 0, -Math.cos(phase));
      }
    },
  };
}
