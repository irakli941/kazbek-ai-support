// The pointer's track over the ground. Each step is its place east and south, how deep it still
// is, and half its width; a width below zero starts a new track.
#define TRAIL_STEPS 48
uniform vec4 uTrail[TRAIL_STEPS];
uniform int uTrailSteps;
// The smallest box around the track, so ground outside it costs one comparison.
uniform vec4 uTrailBox;

// The lamp the pointer carries: its place, how far it reaches, and how brightly it is lit.
uniform vec4 uLamp;
uniform float uLampLit;
const vec3 LAMP_COLOUR = vec3(1.0, 0.93, 0.82);

// The lamp's light on a slope. It hangs a little above the ground, so slopes facing it are
// bright and their backs stay dark.
float lampOn(vec3 p, vec3 normal) {
  if (uLampLit < 0.004) {
    return 0.0;
  }
  vec3 to = uLamp.xyz + vec3(0.0, uLamp.w * 0.3, 0.0) - p;
  float away = length(p - uLamp.xyz) / uLamp.w;
  float falls = max(1.0 - away, 0.0);
  return uLampLit * falls * falls * (0.12 + 0.88 * max(dot(normal, normalize(to)), 0.0));
}

// xy: how the pressed snow slopes, up being away from the track's middle. z: how deep it is.
vec3 trackAt(vec2 p) {
  if (uTrailSteps < 2 || any(lessThan(p, uTrailBox.xy)) || any(greaterThan(p, uTrailBox.zw))) {
    return vec3(0.0);
  }
  float nearest = 3.0;
  float depth = 0.0;
  vec2 outward = vec2(0.0);
  for (int i = 1; i < uTrailSteps; i++) {
    vec4 from = uTrail[i - 1];
    vec4 to = uTrail[i];
    if (to.w < 0.0) {
      continue;
    }
    vec2 along = to.xy - from.xy;
    float share = clamp(dot(p - from.xy, along) / max(dot(along, along), 1e-9), 0.0, 1.0);
    vec2 off = p - from.xy - along * share;
    float deep = mix(from.z, to.z, share);
    // The track narrows as the snow closes over it.
    float r = length(off) / (mix(abs(from.w), to.w, share) * (0.35 + 0.65 * deep));
    if (r < nearest) {
      nearest = r;
      depth = deep;
      outward = off / max(length(off), 1e-6);
    }
  }
  // Multiplied out, because pow() of a number below zero is undefined.
  float toWall = (nearest - 0.9) / 0.35;
  float toRim = (nearest - 1.7) / 0.4;
  float wall = exp(-toWall * toWall);
  float rim = exp(-toRim * toRim);
  float inside = 1.0 - smoothstep(0.6, 1.2, nearest);
  return vec3(outward * (wall - rim * 0.45), inside - rim * 0.4) * depth;
}
