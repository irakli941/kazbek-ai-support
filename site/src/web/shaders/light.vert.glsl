// One light for one question: a point that keeps its size on screen however far away it is.
uniform sampler2D tDepth;
uniform vec2 uSize;
uniform float uTime;
uniform float uNear;
uniform float uFar;
attribute float aForm;
attribute float aChosen;
attribute float aBorn;
out float vForm;
out float vShown;
out float vAge;

float away(float depth) {
  return uNear * uFar / (uFar - depth * (uFar - uNear));
}

void main() {
  vec4 clip = projectionMatrix * viewMatrix * vec4(position, 1.0);
  vec3 ndc = clip.xyz / clip.w;
  // The mountain hides a light behind it. It fades over the last stretch, so a light on a
  // ridge doesn't flicker as the view turns.
  float ground = away(texture(tDepth, ndc.xy * 0.5 + 0.5).r);
  vShown = smoothstep(-0.45, -0.1, ground - away(ndc.z * 0.5 + 0.5));
  vForm = aForm;
  vAge = uTime - aBorn;
  // It arrives once: one pulse, then it stays still.
  float arrive = 1.0 + 0.9 * exp(-vAge * 3.2) * sin(min(vAge * 3.6, 3.1416));
  gl_Position = clip;
  // Another visitor's light is smaller than one's own.
  gl_PointSize = uSize.y * 0.066 * arrive * (1.0 + 0.5 * aChosen) * (1.0 - 0.4 * step(2.5, aForm));
}
