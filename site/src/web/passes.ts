// The four things drawn each frame: the terrain, the sky behind it, the mist and air over it, and
// the film look at the end. They share one set of numbers, so the sun moves in all of them at once.

import {
  type Camera,
  type Matrix4,
  Mesh,
  ShaderMaterial,
  type Texture,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderTarget,
} from "three";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { LOOK } from "../core/look";
import type { Relief } from "../core/relief";
import { MOST_STEPS } from "../core/trail";
import airFragment from "./shaders/air.frag.glsl?raw";
import domeFragment from "./shaders/dome.frag.glsl?raw";
import gradeFragment from "./shaders/grade.frag.glsl?raw";
import moonChunk from "./shaders/moon.glsl?raw";
import screenVertex from "./shaders/screen.vert.glsl?raw";
import skyChunk from "./shaders/sky.glsl?raw";
import terrainFragment from "./shaders/terrain.frag.glsl?raw";
import terrainVertex from "./shaders/terrain.vert.glsl?raw";
import trailChunk from "./shaders/trail.glsl?raw";
import { noiseTexture, surfaceTexture, terrainGeometry } from "./textures";

const RADIANS = Math.PI / 180;

interface Uniform<T> {
  value: T;
}

export interface Shared {
  readonly sunDir: Uniform<Vector3>;
  readonly sunColour: Uniform<Vector3>;
  readonly sunSlope: Uniform<number>;
  readonly dawn: Uniform<number>;
  readonly time: Uniform<number>;
  readonly viewToWorld: Uniform<Matrix4>;
  readonly clipToView: Uniform<Matrix4>;
  readonly cameraAt: Uniform<Vector3>;
  // The angle one drawn pixel covers, and the size of the drawing in pixels.
  readonly pixel: Uniform<number>;
  readonly size: Uniform<Vector2>;
  // Drawn pixels for each CSS pixel.
  readonly ratio: Uniform<number>;
  // From the moon to the sun, as the viewer sees it. All zeros while there is no moon to show.
  readonly moonLight: Uniform<Vector3>;
  readonly moonShows: Uniform<number>;
  // The pointer's track and its lamp (trail.glsl).
  readonly trail: Uniform<Vector4[]>;
  readonly trailSteps: Uniform<number>;
  readonly trailBox: Uniform<Vector4>;
  readonly lamp: Uniform<Vector4>;
  readonly lampLit: Uniform<number>;
}

export function sharedNumbers(camera: Camera): Shared {
  return {
    sunDir: { value: new Vector3() },
    sunColour: { value: new Vector3() },
    sunSlope: { value: 0 },
    dawn: { value: 0 },
    time: { value: 0 },
    viewToWorld: { value: camera.matrixWorld },
    clipToView: { value: camera.projectionMatrixInverse },
    cameraAt: { value: camera.position },
    pixel: { value: 0.001 },
    size: { value: new Vector2(1, 1) },
    ratio: { value: 1 },
    moonLight: { value: new Vector3() },
    moonShows: { value: 1 },
    trail: { value: Array.from({ length: MOST_STEPS }, () => new Vector4()) },
    trailSteps: { value: 0 },
    trailBox: { value: new Vector4() },
    lamp: { value: new Vector4(0, 0, 0, 1) },
    lampLit: { value: 0 },
  };
}

function overScreen(fragmentShader: string, uniforms: Record<string, Uniform<unknown>>): FullScreenQuad {
  return new FullScreenQuad(
    new ShaderMaterial({ vertexShader: screenVertex, fragmentShader, uniforms, depthTest: false, depthWrite: false }),
  );
}

function trailUniforms(shared: Shared): Record<string, Uniform<unknown>> {
  return {
    uTrail: shared.trail,
    uTrailSteps: shared.trailSteps,
    uTrailBox: shared.trailBox,
    uLamp: shared.lamp,
    uLampLit: shared.lampLit,
  };
}

export function terrainMesh(relief: Relief, ground: Texture, shared: Shared): Mesh {
  const picture = ground.image as { width: number; height: number };
  const mesh = new Mesh(
    terrainGeometry(relief),
    new ShaderMaterial({
      vertexShader: terrainVertex,
      fragmentShader: trailChunk + terrainFragment,
      uniforms: {
        uGround: { value: ground },
        uSurface: { value: surfaceTexture(relief) },
        uGroundTexel: { value: new Vector2(1 / picture.width, 1 / picture.height) },
        uSunDir: shared.sunDir,
        uSunColour: shared.sunColour,
        uSunSlope: shared.sunSlope,
        uStretch: { value: relief.stretch },
        uDawn: shared.dawn,
        uFarRidge: { value: new Vector2(LOOK.farRidgeKm, LOOK.farRidgeAwayKm) },
        uSnowHolds: { value: new Vector2(LOOK.snowHoldsFrom, LOOK.snowHoldsBy) },
        ...trailUniforms(shared),
        uContour: { value: new Vector2(LOOK.contourStrength, LOOK.contourGlow) },
      },
    }),
  );
  // The mountain is always in view, so checking for that each frame is wasted.
  mesh.frustumCulled = false;
  return mesh;
}

// A unit vector to a compass direction and a height over the horizon, both in degrees.
function towards(compass: number, up: number): Vector3 {
  const level = Math.cos(up * RADIANS);
  return new Vector3(Math.sin(compass * RADIANS) * level, Math.sin(up * RADIANS), -Math.cos(compass * RADIANS) * level);
}

export function domePass(shared: Shared): FullScreenQuad {
  return overScreen(skyChunk + moonChunk + domeFragment, {
    uSunDir: shared.sunDir,
    uDawn: shared.dawn,
    uTime: shared.time,
    uPixel: shared.pixel,
    uViewToWorld: shared.viewToWorld,
    uClipToView: shared.clipToView,
    uMoonAt: { value: towards(LOOK.moonTowards, LOOK.moonUp) },
    uMoonLight: shared.moonLight,
    uMoonShows: shared.moonShows,
    uMoonSize: { value: Math.sin((LOOK.moonAcross / 2) * RADIANS) },
  });
}

export function airPass(drawn: WebGLRenderTarget, stretch: number, shared: Shared): FullScreenQuad {
  return overScreen(skyChunk + trailChunk + airFragment, {
    ...trailUniforms(shared),
    tScene: { value: drawn.texture },
    tDepth: { value: drawn.depthTexture },
    uNoise: { value: noiseTexture() },
    uViewToWorld: shared.viewToWorld,
    uClipToView: shared.clipToView,
    uCamera: shared.cameraAt,
    uTime: shared.time,
    uMistTop: { value: LOOK.mistTopKm * stretch },
    uMistDepth: { value: LOOK.mistDepthKm * stretch },
    uSunDir: shared.sunDir,
    uDawn: shared.dawn,
    uPixel: shared.pixel,
  });
}

export function gradePass(aired: WebGLRenderTarget, shared: Shared): FullScreenQuad {
  return overScreen(gradeFragment, {
    tScene: { value: aired.texture },
    uTime: shared.time,
    uExposure: { value: LOOK.exposure },
    uSize: shared.size,
  });
}
