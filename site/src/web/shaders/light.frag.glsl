// A light's form says its state. A small ember heart in a soft glow is answered; the same heart in
// a snow-white ring waits for a press; the ring alone is an honest "I don't know". Another
// visitor's light is the heart alone, with no glow.
uniform vec3 uEmber;
uniform vec3 uGlow;
in float vForm;
in float vShown;
in float vAge;

void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r = length(p);
  float hasHeart = step(0.5, vForm);
  float other = step(2.5, vForm);
  float hasRing = (1.0 - hasHeart * step(vForm, 1.5)) * (1.0 - other);
  float heart = (1.0 - smoothstep(0.105, 0.14, r)) * hasHeart;
  float halo = exp(-r * r * 8.0) * (1.0 - smoothstep(0.75, 1.0, r)) * (1.0 - other);
  float ring = (1.0 - smoothstep(0.02, 0.045, abs(r - mix(0.15, 0.25, hasHeart)))) * hasRing;
  // The glow dims the snow under it a little, or an orange light would be lost on white. A ring
  // has a dark edge for the same reason.
  float edge = (1.0 - smoothstep(0.05, 0.11, abs(r - mix(0.15, 0.25, hasHeart)))) * hasRing * 0.55;
  vec3 colour = uEmber * heart * 1.35 + uGlow * halo * 0.5 * hasHeart + vec3(0.95) * ring;
  float cover = max(max(heart, ring), max(halo * 0.5, edge));
  gl_FragColor = vec4(colour, cover) * vShown * smoothstep(0.0, 0.25, vAge);
}
