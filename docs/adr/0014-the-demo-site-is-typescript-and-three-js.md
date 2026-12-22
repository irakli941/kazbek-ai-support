# 0014. The demo site is TypeScript and three.js, drawing files made beforehand

## Status
Accepted, 21 Dec 2026.

## Context
The demo site is one page where a real Mount Kazbek fills the screen in 3D, and the three parts live on it ([demo-site.md](../specs/demo-site.md)). The parts are Python ([0006](0006-python-uv-and-free-models.md)). A page that draws a mountain 60 times a second needs a browser language and a 3D library, so this is the repo's second stack, and it should stay small.

## Decision
- **A fourth folder, `site/`,** in TypeScript with Vite, three.js and our own GLSL shaders. No React and no map library.
- **It reaches the parts over HTTP only,** through `site/src/services/`. It imports nothing from them, and they don't know about it ([0008](0008-parts-share-only-the-shop.md)). It takes the logo from `store/brand/`.
- **The same three layers as the parts:** `core/` is plain logic without three.js or the browser, `services/` loads and checks outside data, `web/` draws. Lint rules hold them there.
- **The mountain is made beforehand.** Python scripts in `site/tools/` turn open map tiles, and OpenStreetMap's route to the summit, into the files in `site/public/terrain/`, which are committed. The page loads only its own files.
- **Biome is the linter and formatter,** every group of rules on and warnings as errors. Vitest runs the tests. Both are in `harness/checks`.

## Not done, and why
- **A map library with terrain (MapLibre, Cesium, deck.gl).** They draw maps, with tiles streamed from a service. The page is one mountain with a look of its own, and the visitor's address would go to a tile service on every visit.
- **React Three Fiber.** It keeps a tree of components in step with a scene. Here the scene is one mesh and four passes that never change.
- **Babylon.js.** It would do. three.js is the smaller download, and the page uses little beyond a renderer and a bloom pass.
- **WebGPU.** WebGL 2 runs in every current browser, and nothing drawn here needs more.
- **Fetching the terrain in the browser.** It needs no key today, but then a public page depends on two outside services staying up and unchanged.

## Consequences
- Two toolchains: `uv` for the parts and the terrain scripts, `npm` for the site. `istack check` needs `npm ci` in `site/` once.
- 8.6 MB of binary files are in git. They change only when the area or the data source does.
- What a map library gives for free was written by hand: the camera, the light, the mist, the fallback picture.
- A new screen on the site is plain DOM code, without components. If the later steps grow many screens, that is the point to look again.
