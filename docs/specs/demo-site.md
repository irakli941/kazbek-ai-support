# The demo site: the live mountain
Status: building (step 1, the moving mountain, is on `main` and was tried in a real browser on 21 Dec 2026. Its look changed that day to snow and rock in black and white, after the owner's note and his yes to the brand plan. Step 2, asking, is being built; steps 3 to 5 are not started)

## What people get
One page for all three parts. Mount Kazbek fills the screen in real 3D and can be spun. A visitor types a question on it, in English or Georgian. The question lands on the mountain as a light and the answer opens. Pressing a light opens "Why this answer". A refund arrives as a paper receipt the visitor signs with a swipe. Live numbers stand around the mountain.

## How it works
The site is the fourth folder, `site/`. It talks to the parts over HTTP and they don't know about it ([ADR 0008](../adr/0008-parts-share-only-the-shop.md), [ADR 0014](../adr/0014-the-demo-site-is-typescript-and-three-js.md)).

It is built in steps. The first was shown to the owner before anything else was built; each later one is shown when it works:

1. **The moving mountain.** Terrain, sky, light, mist, and its slow turning. Nothing else.
2. **Asking** ([its own spec](demo-site-asking.md)). The question field, the light that lands, the answer, and "Why this answer" ([chatbot-why.md](chatbot-why.md)) from a pressed light.
3. **Refunds.** The order agent's card as a paper receipt, signed with a swipe ([agent-tools.md](agent-tools.md)).
4. **Live numbers.** Questions answered, refunds approved, what the checks stopped, cost. These need part 3.
5. **Replay.** When nobody is asking, saved test questions play, each marked "Replay".

**The mountain is real.** `site/tools/fetch_tiles.py` downloads open map tiles for a square of 28.8 km around the summit, and `site/tools/bake_terrain.py` turns them into the files in `site/public/terrain/`:

| File | Holds | Made from |
|---|---|---|
| `heights.pack` | 1,024 by 1,024 heights, 14 bits each, packed (`site/tools/packing.py`) | [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), zoom 12, about 28 m a point |
| `ground.webp` | The satellite picture | [Sentinel-2 cloudless 2016](https://s2maps.eu) by EOX, zoom 14, about 7 m a point |
| `light.pack` | For each point: how high the ground rises towards the sunrise, and how much of the sky it sees | Worked out from the heights |
| `terrain.json` | The numbers the page needs to read them, and where each file came from | |

`site/public/still.jpg` is a picture of the finished view, shown when the page can't draw. `site/public/opening-wide.webp` and `opening-tall.webp` show the first view at the moment the 3D one starts, while it loads.

The page loads only these files. It asks no map service for anything, so a visit tells no outside service about the visitor.

**The look.** A snow mountain at night, measured: Kazbek in snow and rock, in black and white, under a grey sky that goes to night at the top. First light is white and takes 9 seconds (the page opens 1.5 seconds in, with the sun on the summit), in which the snow goes from grey to white. Over it are stars, and the moon in the phase it really has that night, worked out in the browser. Contour lines from the real heights lie on the slopes, one every 100 metres and a heavier one every 500. Grey mist lies in the valleys and hides where the square of terrain ends. Orange is only for what is drawn on the mountain: the lights that questions leave. There is no green anywhere. The owner asked for this on 21 Dec 2026, a snowy mountain and not a forest, and said yes to the brand plan that describes it; the first look, a teal night with rust light, is gone ([decisions.md](../decisions.md)).

**Turning.** The mountain turns slowly by itself, and nobody turns it by hand: the owner had dragging and the arrow keys taken out on 21 Dec 2026, since the automatic turn is enough. The camera stays above the ground and keeps its distance. It stands still when the visitor has asked their device for less motion.

## Rules it must follow
- Free tiers only: both data sets are open, need no key and no account. Their credit lines are on the page, in the words their licences ask for ([platforms/map-data.md](../platforms/map-data.md)).
- No made-up numbers: every height and coordinate on the page comes from `terrain.json` or a source named in it.
- Text from a model or a visitor is put on the page as text, never as HTML (from step 2).
- Other visitors' words are never shown, only their lights (from step 4, which brings the shared feed).
- Hard blocks: none new. Nothing is pushed or published before the owner says so ([ADR 0009](../adr/0009-hard-blocks-for-this-project.md)).

## Edge cases
- No WebGL 2: a still picture of the mountain and one line saying why.
- The terrain files fail to load: the same still picture, and a way to try again.
- A narrow or very wide window: the summit stays in view. On a phone the whole view steps back less than the massif's width needs, so the mountain is drawn larger and the outer ridges may pass the edges (22 Dec 2026, after a look at 390 by 844).
- The tab is hidden, or was opened in the background: drawing stops, and the sunrise and the mist carry on from where they were.

## Settled while grilling
- **Does this fit product.md?** Not as it was: it said a white page with green ink and pill buttons, and "a dashboard tab". The owner chose the mountain on 21 Dec 2026, so product.md changes in the same merge. The pages a reader runs on their own computer keep their look.
- **Which stack?** TypeScript, Vite and three.js with our own shaders, no React. One scene needs no component tree. The reasons and the other options are in ADR 0014.
- **Does the page fetch map tiles while a visitor watches?** No. Baking once means no key in the page, nothing to rate-limit, and no visitor address sent to a map service.
- **Which satellite picture?** The 2016 mosaic, because it is the one under CC BY 4.0. The 2024 one is sharper and is for non-commercial use only. The shader takes snow, rock and grass from the picture and colours them itself, so the sharper one would change little.
- **Which height does the page name?** 5,054 m, from a GPS survey in 2019. The elevation data's own highest point is 5,015 m, because a point there is an average over about 30 m of a sharp summit.
- **Is the mountain stretched?** Heights are drawn taller than they are, as relief maps do, and `terrain.json` says by how much. It is 1.5, chosen by eye.
- **Which hard blocks does this need?** None new. It reads open data once and publishes nothing.
- **Is anything here a heavy job ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md))?** No. Baking takes seconds and under 1 GB. Looking at the page is one browser tab.
- **Behind a flag ([ADR 0005](../adr/0005-unproven-features-ship-off.md))?** Nothing links to `site/` and it is not online, so it is off until phase 4.
- **Phones?** The owner said the look is not held back for them. The page still has to open and say something sensible there.

## Done when
**Step 1, done on 21 Dec 2026.** On the owner's Mac, in a real browser, the mountain loads, turns by itself, and followed a drag and the arrow keys, which were taken out later that day. The owner saw it and said yes to the mountain; its colours changed later that day. Also tried that day: the page as `npx vite build` makes it, a narrow and a wide window, and a browser with 3D switched off, which shows the still picture, the reason and "Try again". One frame took 9.5 to 10.2 ms at 2,048 by 1,536 pixels; in the new look, with twelve lights on, 9.2 to 9.5 ms.

Not tried: a browser other than Chrome, a phone, and a slow computer.

**The night sky, built on 21 Dec 2026** (the owner asked for stars and a moon from live data). Seen in the in-app browser at 1,440 by 900 and at 390 by 844, with that night's moon (92% lit) and with a thin one. Published the same day and opened at the live address at 1,440 by 900: stars and moon draw, a drag turns it, and the console is empty.

**Steps 2 and 3, asking and refunds**, are built ([demo-site-lights.md](demo-site-lights.md)). Since 22 Dec 2026 the public page shows the three stops with saved answers; the field, the order agent and the refund are at `?ask` until the live chat runs. Each goes public on its own, by its switch in `site/src/core/switches.ts`, once it is tested live: typing (the stops and Replay keep their saved answers, and the intro says so), the refund, and today's numbers. Typing and today's numbers are on since 22 Dec 2026; the refund waits for its own test. `?ask` turns them all on and asks the chatbot even for the stops. On 22 Dec 2026 the whole of `?ask`, the refund signed by swipe included, ran end to end on the owner's Mac.

**Step 5, Replay**, is built and public since 22 Dec 2026 ([demo-site-replay.md](demo-site-replay.md)). Step 4, the live numbers: the page side is built at `?ask` ([demo-site-live.md](demo-site-live.md)); the counts come with the live chat (`live-numbers.md`).
