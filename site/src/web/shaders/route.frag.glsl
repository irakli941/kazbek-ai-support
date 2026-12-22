// Whole up to the highest stop reached; past it, a thinner broken line.
uniform vec3 uEmber;
uniform float uReach;
in float vSide;
in float vAlong;
in float vKm;
in float vShown;

void main() {
  float off = abs(vSide);
  float gone = 1.0 - smoothstep(uReach - 0.002, uReach + 0.002, vAlong);
  float dash = smoothstep(0.42, 0.5, abs(fract(vKm / 0.16) - 0.5) * 2.0);
  float walked = 1.0 - smoothstep(1.1, 1.9, off);
  float ahead = (1.0 - smoothstep(0.6, 1.3, off)) * dash * 0.85;
  // A dark edge keeps the line readable on lit snow.
  float edge = (1.0 - smoothstep(1.6, 2.6, off)) * 0.7;
  vec3 colour = uEmber * mix(1.1 * ahead, 1.25 * walked, gone);
  float cover = max(mix(ahead, walked, gone), edge * mix(dash, 1.0, gone));
  gl_FragColor = vec4(colour, cover) * vShown;
}
