// The lights on the mountain, one for each question. They are drawn after the mist and before
// the glow, and each asks the picture's depth whether the mountain stands in front of it.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  CustomBlending,
  OneFactor,
  OneMinusSrcAlphaFactor,
  type PerspectiveCamera,
  Points,
  ShaderMaterial,
  type Texture,
} from "three";
import type { Form } from "../core/lights";
import type { Triple } from "../core/look";
import type { Shared } from "./passes";
import lightFragment from "./shaders/light.frag.glsl?raw";
import lightVertex from "./shaders/light.vert.glsl?raw";

// More questions than one visit asks. The oldest lights go first when it is passed.
const MOST = 64;
// The brand's orange for marks drawn on the map, and its lighter tone for their glow.
export const EMBER = "#e8703a";
const GLOW = "#ff9457";

export interface ShownLight {
  readonly position: Triple;
  // "other": another visitor's question.
  readonly form: Form | "other";
  // Its card is open.
  readonly chosen: boolean;
  // The moment of the page's clock at which it landed, for its arrival.
  readonly bornAt: number;
}

// How the shader is told a light's form.
const FORMS: Readonly<Record<ShownLight["form"], number>> = { unknown: 0, answered: 1, waiting: 2, other: 3 };

export interface Lights {
  readonly points: Points;
  readonly show: (lights: readonly ShownLight[]) => void;
}

export function createLights(depth: Texture, camera: PerspectiveCamera, shared: Shared): Lights {
  const positions = new BufferAttribute(new Float32Array(MOST * 3), 3);
  const form = new BufferAttribute(new Float32Array(MOST), 1);
  const chosen = new BufferAttribute(new Float32Array(MOST), 1);
  const born = new BufferAttribute(new Float32Array(MOST), 1);
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", positions);
  geometry.setAttribute("aForm", form);
  geometry.setAttribute("aChosen", chosen);
  geometry.setAttribute("aBorn", born);
  geometry.setDrawRange(0, 0);
  const points = new Points(
    geometry,
    new ShaderMaterial({
      vertexShader: lightVertex,
      fragmentShader: lightFragment,
      uniforms: {
        tDepth: { value: depth },
        uSize: shared.size,
        uTime: shared.time,
        uNear: { value: camera.near },
        uFar: { value: camera.far },
        uEmber: { value: new Color(EMBER) },
        uGlow: { value: new Color(GLOW) },
      },
      // Its colour is added and its alpha takes away from what is under it.
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      depthTest: false,
      depthWrite: false,
      transparent: true,
    }),
  );
  points.frustumCulled = false;
  return {
    points,
    show: (lights) => {
      const newest = lights.slice(-MOST);
      for (const [index, light] of newest.entries()) {
        positions.setXYZ(index, ...light.position);
        form.setX(index, FORMS[light.form]);
        chosen.setX(index, light.chosen ? 1 : 0);
        born.setX(index, light.bornAt);
      }
      positions.needsUpdate = true;
      form.needsUpdate = true;
      chosen.needsUpdate = true;
      born.needsUpdate = true;
      geometry.setDrawRange(0, newest.length);
    },
  };
}
