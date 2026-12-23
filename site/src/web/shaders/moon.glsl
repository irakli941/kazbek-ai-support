// The moon as seen with a naked eye: its real dark plains, lit from the side the sun is on.
// uMoonLight points from the moon to the sun, with x to the right, y up and z to the viewer.
uniform vec3 uMoonAt;
uniform vec3 uMoonLight;
// How much of it still shows: it goes out on the way down to the test results.
uniform float uMoonShows;
uniform float uMoonSize;
uniform float uPixel;

// The plains, as degrees east and north on the moon and how many degrees they reach from there.
const int PLAINS = 13;
const vec3 PLAIN[PLAINS] = vec3[PLAINS](
  vec3(-16.0, 34.0, 18.0),
  vec3(17.0, 28.0, 11.0),
  vec3(30.0, 9.0, 13.5),
  vec3(59.0, 17.0, 8.0),
  vec3(52.0, -7.0, 12.0),
  vec3(35.0, -15.0, 6.0),
  vec3(-16.0, -20.0, 11.0),
  vec3(-39.0, -24.0, 7.0),
  vec3(-56.0, 20.0, 17.0),
  vec3(-46.0, 2.0, 14.0),
  vec3(-26.0, 4.0, 10.0),
  vec3(-23.0, -10.0, 7.0),
  vec3(3.0, 13.0, 5.0)
);

float moonHash(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.zyx + 31.32);
  return fract((p.x + p.y) * p.z);
}

float moonNoise(vec3 p) {
  vec3 cell = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  vec2 o = vec2(0.0, 1.0);
  vec4 low = mix(
    vec4(moonHash(cell), moonHash(cell + o.xyx), moonHash(cell + o.xxy), moonHash(cell + o.xyy)),
    vec4(moonHash(cell + o.yxx), moonHash(cell + o.yyx), moonHash(cell + o.yxy), moonHash(cell + 1.0)),
    f.x
  );
  vec2 across = mix(low.xz, low.yw, f.y);
  return mix(across.x, across.y, f.z);
}

vec3 onMoon(float east, float north) {
  vec2 a = radians(vec2(east, north));
  return vec3(cos(a.y) * sin(a.x), sin(a.y), cos(a.y) * cos(a.x));
}

// How bright the ground is at a point on the moon, where 1 is its bright highlands.
float moonGround(vec3 n) {
  float rough = moonNoise(n * 6.0) * 0.6 + moonNoise(n * 14.0) * 0.4;
  float dark = 0.0;
  for (int i = 0; i < PLAINS; i++) {
    float away = degrees(acos(clamp(dot(n, onMoon(PLAIN[i].x, PLAIN[i].y)), -1.0, 1.0)));
    dark = max(dark, 1.0 - smoothstep(-3.5, 3.0, away - PLAIN[i].z + (rough - 0.5) * 11.0));
  }
  float tycho = degrees(acos(clamp(dot(n, onMoon(-11.0, -43.0)), -1.0, 1.0)));
  float ground = mix(0.44 + 0.34 * rough, 0.2 + 0.12 * rough, dark);
  return ground + 0.2 * exp(-tycho * tycho / 60.0);
}

// Where a direction falls on the moon's face: 1 is the rim.
vec2 onFace(vec3 dir) {
  vec3 right = normalize(cross(uMoonAt, vec3(0.0, 1.0, 0.0)));
  return vec2(dot(dir, right), dot(dir, cross(right, uMoonAt))) / uMoonSize;
}

bool moonNear(vec3 dir) {
  return uMoonLight != vec3(0.0) && dot(dir, uMoonAt) > cos(9.0 * uMoonSize);
}

// How much of a drawn pixel the moon covers. The rim is smoothed over one of them.
float moonCover(vec3 dir) {
  float edge = uPixel / uMoonSize;
  return moonNear(dir) ? 1.0 - smoothstep(1.0 - edge, 1.0 + edge, length(onFace(dir))) : 0.0;
}

vec3 withMoon(vec3 sky, vec3 dir) {
  if (!moonNear(dir)) {
    return sky;
  }
  vec2 q = onFace(dir);
  float r = length(q);
  float lit = 0.5 + 0.5 * uMoonLight.z;
  sky += vec3(0.05) * uMoonShows * lit * exp(-max(r - 1.0, 0.0) * 1.1);
  float cover = moonCover(dir);
  if (cover <= 0.0) {
    return sky;
  }
  vec3 n = vec3(q, sqrt(max(1.0 - r * r, 0.0)));
  // The whole moon leans as it does when it goes down in the west.
  n.xy = vec2(0.866 * n.x - 0.5 * n.y, 0.5 * n.x + 0.866 * n.y);
  float sun = dot(n, uMoonLight);
  // Moon dust sends light back the way it came, so a full moon is as bright at its rim.
  float day = smoothstep(-0.03, 0.16, sun) * (0.5 + 0.5 * sqrt(clamp(sun, 0.0, 1.0)));
  return sky + vec3(0.96, 0.98, 1.0) * moonGround(n) * (day * 0.95 + 0.012) * uMoonShows * cover;
}
