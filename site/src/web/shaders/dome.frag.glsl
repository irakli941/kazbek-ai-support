// The sky behind the mountain: stars away from the sunrise, and the moon.
uniform mat4 uViewToWorld;
uniform mat4 uClipToView;
uniform float uTime;
in vec2 vUv;

// One star at most in each square of a grid laid on the six sides of a cube around the viewer.
// `share` of the squares have one. A star is a point: as wide as a drawn pixel, only brighter.
float stars(vec3 dir, float squares, float share, float faintest) {
  vec3 size = abs(dir);
  float most = max(size.x, max(size.y, size.z));
  vec3 side = step(vec3(most), size) * sign(dir);
  vec3 onCube = dir / most;
  vec3 flatPart = 1.0 - abs(side);
  vec3 cell = floor(onCube * squares) * flatPart + side * 500.0;
  vec3 seed = cell + squares;
  if (moonHash(seed) > share) {
    return 0.0;
  }
  vec3 place = vec3(moonHash(seed + 11.0), moonHash(seed + 23.0), moonHash(seed + 37.0)) * 0.7 + 0.15;
  vec3 star = normalize((floor(onCube * squares) + place) / squares * flatPart + side);
  float away = length(star - dir) / uPixel;
  float chance = moonHash(seed + 5.0);
  float bright = faintest / pow(1.0 - 0.94 * chance, 0.9);
  float twinkle = 0.8 + 0.2 * sin(uTime * (1.0 + chance * 2.5) + chance * 40.0);
  return bright * twinkle * exp(-away * away * 1.1);
}

void main() {
  vec4 view = uClipToView * vec4(vUv * 2.0 - 1.0, 1.0, 1.0);
  vec3 dir = normalize((uViewToWorld * vec4(view.xyz / view.w, 0.0)).xyz);
  vec3 col = skyColour(dir);
  // Under the horizon the mist and the air cover everything drawn here.
  if (dir.y > 0.0) {
    // Thick air near the horizon and the sunrise hide the stars, and so does the moon.
    float dark = smoothstep(0.004, 0.06, dir.y) * (1.0 - sunrise(normalize(dir.xz + vec2(1e-5)), 0.7) * 0.9);
    float seen = stars(dir, 110.0, 0.42, 0.055) + stars(dir, 34.0, 0.3, 0.26);
    col += vec3(0.96, 0.98, 1.0) * seen * dark * mix(1.5, 1.0, uDawn) * (1.0 - moonCover(dir));
    col = withMoon(col, dir);
  }
  gl_FragColor = vec4(col, 1.0);
}
