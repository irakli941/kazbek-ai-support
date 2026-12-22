// How the drawn light is stored between the steps of a frame: 4 bytes a pixel, where the usual
// format takes 8. A quarter less time a frame, and nothing the eye can tell apart
// (docs/decisions.md). It holds no transparency, which these pictures don't have.

import {
  HalfFloatType,
  RGBAFormat,
  RGBFormat,
  type Texture,
  UnsignedInt101111Type,
  Vector2,
  type WebGLRenderer,
} from "three";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";

// Call it before the texture is first drawn to.
export function storeSmall(renderer: WebGLRenderer, texture: Texture): void {
  const can = renderer.extensions.has("EXT_color_buffer_float");
  texture.format = can ? RGBFormat : RGBAFormat;
  texture.type = can ? UnsignedInt101111Type : HalfFloatType;
}

export function createGlow(renderer: WebGLRenderer): UnrealBloomPass {
  const glow = new UnrealBloomPass(new Vector2(1, 1), 0.3, 0.7, 1.05);
  for (const { texture } of [glow.renderTargetBright, ...glow.renderTargetsHorizontal, ...glow.renderTargetsVertical]) {
    storeSmall(renderer, texture);
  }
  return glow;
}
