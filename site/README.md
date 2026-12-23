# The demo site

![Mount Kazbek at first light, drawn by the page](pictures/first-light.jpg)

One page for the whole support stack of [Kazbek](../store/README.md), a made-up outdoor shop. Mount Kazbek fills the screen in real 3D, built from open elevation and satellite data, and turns slowly by itself. It is drawn as what it is, a snow mountain: snow and rock in black and white, with contour lines from its real heights. Orange is kept for what is drawn on it: the route to the summit and the lights that questions leave.

**How far it is:** the mountain itself is done and was tried in a real browser on 21 Dec 2026. Asking on it is built: three stops on the real route to the summit with customers' questions at each, a field for your own, and one card for the answer, "Why this answer", the order agent and the refund you sign ([the spec](../docs/specs/demo-site-lights.md)). All of it is on the public page since 22 Dec 2026: the stops with answers the real chatbot gave that day, a question of your own, the refund with the live order agent, and today's numbers ([the plan](../docs/specs/demo-site.md)). Scroll down and the mountain sinks to the foot of the window while [the test results](../quality/README.md) of all seven models rise over it ([the spec](../docs/specs/scroll-to-results.md)). When nobody is asking, saved questions play on it marked "Replay" ([Replay](../docs/specs/demo-site-replay.md)). Each part has its own switch in `src/core/switches.ts`. The mountain is [online](https://kazbek.iraklishelia941.workers.dev), tried there in a real browser on 21 Dec 2026.

## Try it
You need Node 22 or newer.

```bash
cd site && npm ci
```
```bash
npm run dev    # then open http://localhost:5183
```

To ask on it, start [the chatbot](../chatbot/README.md) and, for the refund, [the order agent](../agent/README.md), then open http://localhost:5183/?ask. The refund, at the Alpine stop, shows only while the agent runs.

![Three stops on the way to the summit](pictures/three-stops.jpg)

![The questions at a stop](pictures/stop.jpg)

![An answer in the card](pictures/answer.jpg)

![The refund to sign, with the live agent on 22 Dec 2026: English on a desktop, Georgian at phone size](pictures/refund.jpg)

## Numbers
Measured on 21 Dec 2026 on a MacBook with an M4 chip, in Chrome.

| What | Number | How it was measured |
|---|---|---|
| One frame, 2,452 by 1,304 pixels | 7.0 ms; 9.5 ms before the light was stored in smaller numbers | 40 frames drawn one after another with the result read back, seven runs of each after one to warm up (`bench(40)` in the browser's console while `npm run dev` runs) |
| The same page in a Chrome without a graphics chip, 1,280 by 713 | 246 ms a frame, then 151 to 161 ms once it drew 600 by 334 by itself | frames counted for 3 seconds at a time |
| First visit to the live page at 20 Mbit/s: a picture of the mountain | after 0.17 to 0.18 s | Chrome without a cache, 1,440 by 900 at double sharpness, 40 ms added delay, three runs |
| The same visit: the moving mountain | after 1.5 s; 4.1 to 4.2 s before the files were packed | the same runs |
| Everything a first visit downloads | 2.5 MB; 9.2 MB before | the same runs |
| Test results under the mountain | 0.29 to 0.31 s after the first scroll, 0.39 MB; nothing of them before it | three visits on 23 Dec 2026, the build on this computer, the same connection as above |
| The program the browser loads | 599 kB, 157 kB zipped; asking is 58 kB more, 21 kB zipped | `npx vite build`, 23 Dec 2026 |
| The mountain's files | 2.2 MB | the folder `public/terrain/` |
| Points in the mesh | 262,144 | every second point of 1,024 by 1,024 |

A frame has 16.7 ms at 60 pictures a second. The page draws at most 3.2 million pixels, so a larger screen gets the same picture scaled up rather than a slower one. A computer that needs more than 25 ms a frame draws fewer by itself ([demo-site-speed.md](../docs/specs/demo-site-speed.md)).

## How it works

```mermaid
flowchart LR
  T[Open map tiles] -- "tools/bake_terrain.py, once" --> F["public/terrain/: heights, light, satellite picture"]
  F --> S[services/: load and check]
  S --> C[core/: shape, camera, sunrise, turning]
  C --> W[web/: three.js and shaders]
  W --> P1[Sky and terrain] --> P2[Mist and haze] --> P2b[Lights] --> P3[Glow] --> P4[Film curve and grain]
```

- **The mountain is real.** Heights come from [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), about 28 m a point, and the ground from [Sentinel-2 cloudless 2016](https://s2maps.eu) by EOX, about 7 m a point. The square is 28.8 km wide with the summit in the middle. Heights are drawn 1.5 times taller, as relief maps do.
- **Everything is worked out before the visit.** Scripts turn the tiles into four files and the route into a fifth. The page loads only those, so it needs no map key and tells no map service who is looking.
- **The shadows are real too.** For every point the script works out how high the ground rises towards the sunrise and how much sky the point sees. The shader compares that with the sun's height, so the light creeps down the east face as the sun comes up.
- **Snow lies where it can.** A slope holds snow when it is flat enough; steep faces are bare rock. The satellite picture adds only light and dark.
- **Contour lines come from the heights themselves,** in the shader: one every 100 m, a heavier one every 500 m. They are one pixel wide at any distance and fade out where they would crowd.
- **A light's place means something.** For a typed question, the help page that answered sets the side of the mountain, and how well it fits sets the height: a sure answer sits near the summit, a weak one low, and a question the pages can't answer is an empty ring out on the mist. The scale was chosen on the real scores of 87 test questions ([decisions.md](../docs/decisions.md)).
- **A light behind the mountain is hidden** by the picture's own depth, as a lamp on the far side would be.
- **The pointer is a lamp.** It lights the slopes around it and presses a track into the snow that fills in again, in the same shader as the ground. Only with a mouse, and not for a visitor who asked for less motion.
- **The answer is checked before it is shown.** It comes whole, and the page writes it out in about a second, however long it is.
- **Mist is a second surface,** stepped through 12 times for each pixel. It hides the edge of the square.
- **The route is real too.** It is OpenStreetMap's trail from Gergeti church to the summit, laid on the page's own heights, and the stops are points of it. Tests hold their heights to within 50 m of the maps, and all three in sight however the view sways.
- **Turning has rules, in plain code with tests:** it drifts by itself, glides to a stop when one is pressed, and sways instead of going round while there is something on the slope to keep in sight. It stands still for a visitor who asked their device for less motion.
- **There is a mountain from the first moment.** The page opens on a small picture (`public/opening-*.webp`, 31 and 12 kB) of the view and the second of the sunrise the 3D one starts at, so the 3D one takes over without a jump. After a change to the look, take both again: `npm run dev`, then `?bare&turn=116&lift=5.5&at=1.5` at 3,200 by 1,000 and at 860 by 2,200. They have the stars but no moon, because its shape changes every night; it comes with the 3D view.
- **The moon is tonight's.** `src/core/moon.ts` works out its phase from the clock, with no service asked, and tests hold it to six eclipses. Its dark plains lie where they do on the real one. Its place is ours: right of the summit in the first view, and three times as wide as from Earth. `?moon=0.12` shows another phase while building.
- **Stars are points,** one drawn pixel wide at any size of window. They are not a map of the real sky.
- **The files hold only what can be seen.** Heights are kept in steps of 0.25 m, each stored as the difference from its neighbours and then zipped (`tools/packing.py`, `src/core/packing.ts`): a quarter of the size, and no height moves by more than 0.13 m.
- **Scrolling moves the camera, never the page's own scroll.** The mountain is pinned. How far down the page is decides how far the camera stands back, how low the summit sinks and how dark the night over it is (`src/core/descent.ts`), so scrolling up plays it backwards. Under the results' own ground it isn't drawn at all.
- **The test results are part 3's own page,** fetched on the first scroll and run in a shadow tree, so the two parts' styles never meet and nothing is written twice ([ADR 0022](../docs/adr/0022-the-results-run-inside-the-mountains-page.md)).
- **When it can't draw,** because the browser has no WebGL 2 or a file didn't arrive, the page shows a still picture of the same view, says why in one line, and offers to try again.

| Folder | Holds |
|---|---|
| `src/core/` | The logic: no three.js, no browser |
| `src/services/` | Loads the terrain files, asks the chatbot and talks to the order agent; refuses files and replies that don't fit |
| `src/web/` | three.js, the shaders, the page |
| `tools/` | The two Python scripts that fetch the tiles and make the files, `packing.py`, which says how they are stored, and `brand_art.py`, which makes the brand's contour map and night picture in `store/brand/` from them |
| `tests/` | 250 tests, among them each of this folder's own lint rules tried on a line that breaks it |

## Choices, and what they cost
| Choice | Instead of | Why | The cost |
|---|---|---|---|
| three.js with our own shaders | A map library that draws terrain (MapLibre, Cesium) | They draw a map. This is one mountain with a look of its own: mist, first light, contour lines, a sky without a horizon line | Everything a map library gives for free, we wrote |
| No React | React Three Fiber | One scene, no tree of components to keep in step | The later screens are plain DOM code |
| Files made once | Fetching tiles in the browser | No key in the page, nothing to rate-limit, nothing sent to a map service | 2.2 MB in the repo, and a new area means running the script again |
| The 2016 satellite picture | The sharper 2024 one | 2016 is under CC BY 4.0. Later years are for non-commercial use only | A coarser picture; the shader takes only light and dark from it |
| Shadows worked out beforehand | Shadow maps in the browser | Sharp at any distance, and nearly free while drawing | The sun can only rise along one line |
| Black and white, with one orange | The first look: a teal night with rust light on the snow | It is a snowy mountain, not a forest. Without colour in the scene, an orange light can't be missed | The warm first-light picture Kazbek is known for is gone |
| A light's height follows the logit of its score | The score itself, or its logarithm | Real scores crowd near 0 and near 1: with the score itself half of all lights sat in the top tenth of the mountain | The height is no longer the score read off a ruler |
| At most 3.2 million pixels | The screen's full size | A 5K screen would cost four times as much for a picture nobody can tell apart | Slightly softer on very large screens |

The reasons at more length are in [ADR 0014](../docs/adr/0014-the-demo-site-is-typescript-and-three-js.md) and [decisions.md](../docs/decisions.md).

## Making the mountain's files again
You need [uv](https://docs.astral.sh/uv/). It downloads about 600 small map tiles the first time, 7 MB in all, and then takes under a minute.

```bash
uv run site/tools/bake_terrain.py
```

The route is one file more, asked from OpenStreetMap once: `uv run site/tools/bake_route.py`.

![The massif from above](pictures/from-above.jpg)

## Credits
- Elevation: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) by Mapzen. Around Kazbek they are made from EU-DEM, produced using Copernicus data and information funded by the European Union, and from SRTM, courtesy of the U.S. Geological Survey.
- Satellite picture: [Sentinel-2 cloudless](https://s2maps.eu) by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016 and 2017), CC BY 4.0.
- Route: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL.
- Typeface: Google Sans, under the licence in `public/fonts/`.
