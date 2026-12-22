// The way up, as a band of even width on screen: each point of the route is drawn twice, and
// pushed to either side of the line's direction in the picture.
uniform sampler2D tDepth;
uniform vec2 uSize;
uniform float uRatio;
uniform float uNear;
uniform float uFar;
uniform float uReach;
attribute vec3 aNext;
attribute float aSide;
attribute float aAlong;
attribute float aKm;
out float vSide;
out float vAlong;
out float vKm;
out float vShown;

const float HALF_WIDTH = 2.6;

float away(float depth) {
  return uNear * uFar / (uFar - depth * (uFar - uNear));
}

void main() {
  vec4 here = projectionMatrix * viewMatrix * vec4(position, 1.0);
  vec4 next = projectionMatrix * viewMatrix * vec4(aNext, 1.0);
  vec2 at = here.xy / here.w;
  vec2 along = (next.xy / next.w - at) * uSize;
  vec2 across = length(along) > 1e-4 ? normalize(vec2(-along.y, along.x)) : vec2(0.0);
  float ground = away(textureLod(tDepth, at * 0.5 + 0.5, 0.0).r);
  // Hidden behind a ridge, as the lights are.
  vShown = smoothstep(-0.4, -0.12, ground - here.w);
  vSide = aSide * HALF_WIDTH;
  vAlong = aAlong;
  vKm = aKm;
  here.xy += across * aSide * HALF_WIDTH * uRatio * 2.0 / uSize * here.w;
  gl_Position = here;
}
