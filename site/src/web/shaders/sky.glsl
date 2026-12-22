// The sky at first light, in greys, shared by everything that fades into it.
uniform vec3 uSunDir;
uniform float uDawn;

float bell(float x, float width) {
  return exp(-x * x / (2.0 * width * width));
}

// How much of the sunrise glow lies in this compass direction: 1 at the sun, falling off to each
// side over about `width` radians.
float sunrise(vec2 level, float width) {
  float aside = acos(clamp(dot(level, normalize(uSunDir.xz)), -1.0, 1.0));
  return bell(aside, width);
}

vec3 skyColour(vec3 dir) {
  float up = max(dir.y, 0.0);
  vec2 level = normalize(dir.xz + vec2(1e-5));

  vec3 night = vec3(0.0040, 0.0044, 0.0048);
  vec3 high = vec3(0.014, 0.015, 0.016);
  vec3 grey = vec3(0.046, 0.048, 0.050);

  // Every band is flat where it meets the horizon, so the air below can mirror it without a crease.
  vec3 col = mix(high, grey, bell(up, 0.055));
  col = mix(night, col, bell(up, 0.12));
  // The sun is about to clear the far ranges: the sky is a little lighter over it.
  col += vec3(0.05) * (sunrise(level, 0.8) * bell(up, 0.16) * 0.5 + sunrise(level, 0.2) * bell(up, 0.06));
  return col * mix(0.4, 1.0, uDawn);
}
