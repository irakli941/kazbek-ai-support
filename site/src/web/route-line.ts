// The route drawn on the mountain. Like the lights, it comes after the mist and asks the picture's
// depth what stands in front of it.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  CustomBlending,
  DoubleSide,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  type PerspectiveCamera,
  ShaderMaterial,
  type Texture,
} from "three";
import type { Way } from "../core/route";
import { EMBER } from "./lights";
import type { Shared } from "./passes";
import routeFragment from "./shaders/route.frag.glsl?raw";
import routeVertex from "./shaders/route.vert.glsl?raw";

export interface RouteLine {
  readonly mesh: Mesh;
  readonly show: (way: Way) => void;
  readonly reach: (share: number) => void;
}

function band({ points, along, km }: Way): BufferGeometry {
  const { length } = points;
  const positions = new Float32Array(length * 6);
  const nexts = new Float32Array(length * 6);
  const sides = new Float32Array(length * 2);
  const shares = new Float32Array(length * 2);
  const kms = new Float32Array(length * 2);
  for (const [index, point] of points.entries()) {
    const before = points[index - 1] ?? point;
    // The last point has none after it, so it keeps the direction it was reached in.
    const next = points[index + 1] ?? ([0, 1, 2] as const).map((axis) => point[axis] * 2 - before[axis]);
    for (const side of [0, 1]) {
      const at = index * 2 + side;
      positions.set(point, at * 3);
      nexts.set(next, at * 3);
      sides[at] = side * 2 - 1;
      shares[at] = along[index] ?? 0;
      kms[at] = (along[index] ?? 0) * km;
    }
  }
  const corners = new Uint16Array((length - 1) * 6);
  for (let index = 0; index < length - 1; index++) {
    const at = index * 2;
    corners.set([at, at + 1, at + 2, at + 1, at + 3, at + 2], index * 6);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(positions, 3));
  geometry.setAttribute("aNext", new BufferAttribute(nexts, 3));
  geometry.setAttribute("aSide", new BufferAttribute(sides, 1));
  geometry.setAttribute("aAlong", new BufferAttribute(shares, 1));
  geometry.setAttribute("aKm", new BufferAttribute(kms, 1));
  geometry.setIndex(new BufferAttribute(corners, 1));
  return geometry;
}

export function createRouteLine(depth: Texture, camera: PerspectiveCamera, shared: Shared): RouteLine {
  const reach = { value: 0 };
  const mesh = new Mesh(
    new BufferGeometry(),
    new ShaderMaterial({
      vertexShader: routeVertex,
      fragmentShader: routeFragment,
      uniforms: {
        tDepth: { value: depth },
        uSize: shared.size,
        uRatio: shared.ratio,
        uNear: { value: camera.near },
        uFar: { value: camera.far },
        uReach: reach,
        uEmber: { value: new Color(EMBER) },
      },
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      depthTest: false,
      depthWrite: false,
      transparent: true,
      side: DoubleSide,
    }),
  );
  mesh.frustumCulled = false;
  mesh.visible = false;
  return {
    mesh,
    show: (way) => {
      mesh.geometry.dispose();
      mesh.geometry = band(way);
      mesh.visible = true;
    },
    reach: (share) => {
      reach.value = share;
    },
  };
}
