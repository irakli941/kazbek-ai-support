// The pictures and point lists the graphics chip is given, made from core's plain arrays.

import {
  BufferAttribute,
  BufferGeometry,
  ClampToEdgeWrapping,
  DataTexture,
  DataUtils,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
  type Texture,
  TextureLoader,
  UnsignedByteType,
} from "three";
import { mistNoise } from "../core/noise";
import type { Relief } from "../core/relief";

const NOISE_SIZE = 512;

export function terrainGeometry(relief: Relief): BufferGeometry {
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(relief.positions, 3));
  geometry.setAttribute("uv", new BufferAttribute(relief.uvs, 2));
  geometry.setIndex(new BufferAttribute(relief.indices, 1));
  return geometry;
}

// Half floats keep the slopes smooth where bytes would show steps in the light.
export function surfaceTexture(relief: Relief): DataTexture {
  const halves = new Uint16Array(relief.surface.length);
  for (let i = 0; i < halves.length; i++) {
    halves[i] = DataUtils.toHalfFloat(relief.surface[i] ?? 0);
  }
  const texture = new DataTexture(halves, relief.size, relief.size, RGBAFormat, HalfFloatType);
  texture.minFilter = LinearFilter;
  texture.magFilter = LinearFilter;
  texture.wrapS = ClampToEdgeWrapping;
  texture.wrapT = ClampToEdgeWrapping;
  texture.needsUpdate = true;
  return texture;
}

export function noiseTexture(): DataTexture {
  const texture = new DataTexture(mistNoise(NOISE_SIZE), NOISE_SIZE, NOISE_SIZE, RGBAFormat, UnsignedByteType);
  texture.wrapS = RepeatWrapping;
  texture.wrapT = RepeatWrapping;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export async function loadGround(url: string): Promise<Texture> {
  const texture = await new TextureLoader().loadAsync(url);
  texture.colorSpace = SRGBColorSpace;
  // The picture's first row is north, as in the terrain files.
  texture.flipY = false;
  texture.anisotropy = 8;
  return texture;
}
