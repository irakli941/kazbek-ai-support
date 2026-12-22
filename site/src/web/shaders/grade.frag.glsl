// The last step: exposure, a film curve, a little grain, darker corners.
uniform sampler2D tScene;
uniform float uTime;
uniform float uExposure;
uniform vec2 uSize;
in vec2 vUv;

float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}

vec3 film(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main() {
  vec3 col = texture(tScene, vUv).rgb * uExposure;
  vec2 fromCentre = vUv - 0.5;
  col *= 1.0 - dot(fromCentre, fromCentre) * 0.55;
  col = film(col);
  col = pow(col, vec3(1.0 / 2.2));
  float grain = hash(vUv * uSize + fract(uTime) * 91.7) - 0.5;
  col += grain * 0.035;
  gl_FragColor = vec4(col, 1.0);
}
