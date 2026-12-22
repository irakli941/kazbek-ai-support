// The mist in the valleys and the air between the eye and the mountain, laid over the drawn
// terrain with the help of its depth.
uniform sampler2D tScene;
uniform sampler2D tDepth;
uniform sampler2D uNoise;
uniform mat4 uViewToWorld;
uniform mat4 uClipToView;
uniform vec3 uCamera;
uniform float uTime;
uniform float uMistTop;
uniform float uMistDepth;
uniform float uPixel;
in vec2 vUv;

const int STEPS = 12;
// The mist's surface is never steeper than this, which is what lets the march take long strides.
const float STEEPEST = 0.16;

vec2 turned(vec2 p, float angle) {
  float c = cos(angle);
  float k = sin(angle);
  return vec2(c * p.x - k * p.y, k * p.x + c * p.y);
}

// The top of the mist: long swells with shorter ones riding on them, drifting slowly.
float mistHeight(vec2 xz, float blur) {
  float a = textureLod(uNoise, xz * 0.0085 + uTime * vec2(0.0009, 0.0005), blur).r;
  vec2 pushed = turned(xz, 0.9) * 0.0125 + (a - 0.5) * 0.3;
  float b = textureLod(uNoise, pushed + uTime * vec2(-0.0007, 0.0012), blur).g;
  float swell = a * 0.56 + b * 0.44;
  swell = 1.0 - pow(1.0 - swell, 1.5);
  return uMistTop - uMistDepth * (1.0 - swell);
}

vec3 mistColour(vec3 p, vec3 dir, float away, float blur) {
  float reach = 0.6 + away * 0.012;
  float here = mistHeight(p.xz, blur);
  float east = mistHeight(p.xz + vec2(reach, 0.0), blur + 1.0) - here;
  float south = mistHeight(p.xz + vec2(0.0, reach), blur + 1.0) - here;
  vec3 normal = normalize(vec3(-east, reach * 0.45, -south));
  float crest = clamp(1.0 - (uMistTop - here) / uMistDepth, 0.0, 1.0);
  // Finer wisps are only painted on; they are too small to change the outline.
  float wisps = textureLod(uNoise, p.xz * 0.034 + uTime * vec2(0.0021, -0.0012), blur + 1.0).b * 0.65
    + textureLod(uNoise, turned(p.xz, 2.1) * 0.11 + uTime * vec2(0.0034, 0.0022), blur + 2.5).b * 0.35;

  vec2 sunLevel = normalize(uSunDir.xz);
  vec2 looking = normalize(dir.xz + vec2(1e-5));
  vec3 fromAbove = vec3(0.118, 0.122, 0.128) * (0.36 + 0.64 * crest) * (0.5 + 0.5 * normal.y);
  float towardsDawn = dot(normalize(normal.xz + vec2(1e-4)), sunLevel) * 0.5 + 0.5;
  // Mist between the eye and the sunrise passes the glow on; elsewhere only its east faces warm.
  vec3 fromDawn = vec3(0.12) * (towardsDawn * (1.0 - normal.y * 0.8) * 0.5 + sunrise(looking, 0.22) * 0.3);
  vec3 light = (fromAbove + fromDawn) * mix(0.5, 1.0, uDawn);
  return vec3(0.86) * light * (0.82 + 0.36 * wisps);
}

void main() {
  vec3 col = texture(tScene, vUv).rgb;
  float depth = texture(tDepth, vUv).r;
  vec4 view = uClipToView * vec4(vUv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
  vec3 world = (uViewToWorld * vec4(view.xyz / view.w, 1.0)).xyz;
  vec3 ray = world - uCamera;
  bool sky = depth > 0.999999;
  vec3 dir = normalize(ray);
  float sceneDistance = sky ? 1e6 : length(ray);
  float reached = sceneDistance;

  if (dir.y < -1e-4 && uCamera.y > uMistTop) {
    float enter = (uMistTop - uCamera.y) / dir.y;
    if (enter < sceneDistance) {
      float blur = max(log2(uPixel * enter * 4.4 / max(-dir.y, 0.06)), 0.0);
      float at = enter;
      float above = uMistTop - mistHeight((uCamera + dir * at).xz, blur);
      for (int i = 0; i < STEPS; i++) {
        float stride = max(above, 0.003) / (STEEPEST - dir.y);
        float before = above;
        at += stride;
        vec3 p = uCamera + dir * at;
        above = p.y - mistHeight(p.xz, blur);
        if (above < 0.0) {
          at -= stride * (-above / (before - above));
          break;
        }
      }
      if (at < sceneDistance) {
        vec3 p = uCamera + dir * at;
        // Where rock stands just proud of the mist, the mist thins out instead of ending on a line.
        float cover = smoothstep(0.0, 0.6, sceneDistance - at);
        // The pointer parts the mist it passes over.
        cover *= 1.0 - 0.55 * clamp(trackAt(p.xz).z, 0.0, 1.0);
        vec3 mist = mistColour(p, dir, at, blur) + LAMP_COLOUR * lampOn(p, vec3(0.0, 1.0, 0.0)) * 0.45;
        col = mix(col, mist, cover);
        reached = mix(sceneDistance, at, cover);
      }
    }
  }

  // Thin air over the mist: thick near its surface, almost none at the summit.
  if (!sky || dir.y < 0.0) {
    float scale = 1.5;
    float start = exp(-max(uCamera.y - uMistTop, 0.0) / scale);
    float fall = dir.y / scale;
    float thickness = abs(fall) < 1e-4 ? reached : (1.0 - exp(-fall * reached)) / fall;
    float haze = 1.0 - exp(-0.022 * start * thickness - reached * 0.0012);
    // Below the horizon the air takes the colour of the sky as far above it, so the two meet
    // without a line and the sunrise glow fades downwards as it does upwards.
    vec3 hazeColour = skyColour(vec3(dir.x, max(-dir.y, 0.0) * 2.0, dir.z));
    col = mix(col, hazeColour, clamp(haze, 0.0, 1.0));
  }

  gl_FragColor = vec4(col, 1.0);
}
