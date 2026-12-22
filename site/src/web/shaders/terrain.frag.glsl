// Snow and rock in black and white, lit by a sun that is only just up. The satellite picture
// gives only light and dark: where the crags are, not what colour they have.
uniform sampler2D uGround;
uniform sampler2D uSurface;
uniform vec2 uGroundTexel;
uniform vec3 uSunDir;
uniform vec3 uSunColour;
uniform float uSunSlope;
uniform float uStretch;
uniform float uDawn;
uniform vec2 uFarRidge;
// How steep the ground may be and still hold snow: none below x, all above y (the normal's
// upward part).
uniform vec2 uSnowHolds;
// The contour lines: how strong, and how much light they add in the shade.
uniform vec2 uContour;
in vec3 vWorld;
in vec2 vUv;

float brightness(vec3 c) {
  return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

// 1 on a line every `every` metres, `width` pixels wide. Where the lines would crowd closer
// than a few pixels, far away or on a cliff, they fade out instead of filling the slope.
float contour(float metres, float every, float width) {
  float f = metres / every;
  float perPixel = fwidth(f);
  float pixels = abs(fract(f - 0.5) - 0.5) / max(perPixel, 1e-5);
  float line = 1.0 - smoothstep(width - 0.5, width + 0.5, pixels);
  return line * (1.0 - smoothstep(0.16, 0.4, perPixel));
}

void main() {
  vec4 surface = texture(uSurface, vUv);
  vec3 normal = vec3(surface.x, sqrt(max(1.0 - dot(surface.xy, surface.xy), 0.0)), surface.y);
  float horizon = surface.z;
  float skySeen = surface.w;

  vec3 picture = texture(uGround, vUv).rgb;
  float luma = brightness(picture);
  float strongest = max(picture.r, max(picture.g, picture.b));
  float weakest = min(picture.r, min(picture.g, picture.b));
  float colourful = (strongest - weakest) / max(strongest, 1e-3);

  // The picture's own light and dark, read as bumps: it gives the crags the elevation data is
  // too coarse to hold.
  vec2 e = uGroundTexel * 1.5;
  float east = brightness(texture(uGround, vUv + vec2(e.x, 0.0)).rgb) - brightness(texture(uGround, vUv - vec2(e.x, 0.0)).rgb);
  float south = brightness(texture(uGround, vUv + vec2(0.0, e.y)).rgb) - brightness(texture(uGround, vUv - vec2(0.0, e.y)).rgb);
  float heightKm = vWorld.y / uStretch;
  float flatness = normal.y;
  normal = normalize(normal + vec3(-east, 0.0, -south) * 2.2);
  vec3 track = trackAt(vWorld.xz);
  normal = normalize(normal + vec3(-track.x, 0.0, -track.y) * 1.5);

  float pictureSnow = smoothstep(0.30, 0.58, luma) * (1.0 - smoothstep(0.16, 0.34, colourful));
  // Winter: snow lies wherever the ground is not too steep to hold it, and on the glaciers the
  // picture shows. What is left is rock.
  float holds = smoothstep(uSnowHolds.x, uSnowHolds.y, flatness + (luma - 0.25) * 0.3 - abs(east + south) * 1.0);
  float snow = clamp(max(holds, pictureSnow), 0.0, 1.0);

  vec3 rock = vec3(0.2 + luma * 0.3);
  vec3 albedo = mix(rock, vec3(0.72 + luma * 0.2), snow);

  // Ranges further east than the data reaches hold the sun back from the low ground.
  float farRidge = (uFarRidge.x - heightKm) / uFarRidge.y * uStretch;
  float lit = smoothstep(-0.022, 0.022, uSunSlope - max(horizon, farRidge));
  float facing = dot(normal, uSunDir);
  float direct = max(facing, 0.0);
  // Snow passes light on under its surface, so it never falls off as hard as rock.
  direct = mix(direct, clamp(facing * 0.75 + 0.25, 0.0, 1.0), snow * 0.55) * lit;

  vec3 fromAbove = vec3(0.094, 0.098, 0.104) * (0.3 + 0.7 * skySeen) * (0.55 + 0.45 * normal.y);
  float towardsDawn = max(dot(normalize(normal.xz + vec2(1e-4)), normalize(uSunDir.xz)), 0.0) * (1.0 - normal.y * 0.6);
  vec3 fromDawn = vec3(0.12) * towardsDawn * skySeen;
  vec3 ambient = (fromAbove + fromDawn) * mix(0.5, 1.0, uDawn);

  vec3 col = albedo * (uSunColour * direct + ambient);
  // Pressed snow is darker, and the snow pushed out of it lies bright along the edge.
  col *= 1.0 - track.z * 0.45;
  // The lamp shows most in the shade; on snow in full sun it only warms it.
  col += albedo * LAMP_COLOUR * lampOn(vWorld, normal) * 1.3 * (1.0 - 0.8 * clamp(brightness(col), 0.0, 1.0));

  // The map's contour lines, drawn on the slopes themselves: one every 100 metres of real
  // height and a heavier one every 500. A line is darker than lit snow and lighter than shade.
  float metres = heightKm * 1000.0;
  float lines = (1.0 - clamp(track.z, 0.0, 1.0)) * max(contour(metres, 100.0, 0.5) * 0.55, contour(metres, 500.0, 0.8));
  col = mix(col, col * 0.5 + uContour.y, lines * uContour.x);

  gl_FragColor = vec4(col, 1.0);
}
