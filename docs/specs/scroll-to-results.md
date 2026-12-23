# Scrolling down from the mountain into the test results
Status: tested live on 23 Dec 2026, on the public site in Chrome at computer and phone size, in English and Georgian

The owner asked for it on 23 Dec 2026: scrolling down from the main page should lead to the test results. Part of [the demo site](demo-site.md); the results are those of [the public dashboard](public-dashboard.md).

## What people get
One page instead of two. The visitor scrolls, the mountain sinks to the foot of the window, the night opens over it, and the answers of all seven models rise out of the mountain as lights. Further down is everything the results page has.

## How it works
1. **The mountain stays where it is.** It is pinned behind the page and never scrolled. As the page moves, the camera steps back and the summit sinks from the middle to where the results' own picture has it, under the last model. How far down the page is decides the view (`site/src/core/descent.ts`), so scrolling back up plays it backwards.
2. **The first screen's words leave with the page.** The names on the mountain and an open card fade out. The card is still open on the way back up.
3. **The results are the same files as `/dashboard/`.** The site fetches that page, puts its body in a shadow tree under the mountain and starts its program (`site/src/web/results.ts`). Nothing is copied or written twice. Inside the mountain's page they leave out their own picture and corner, and take the language from the page around them (`where.js`).
4. **Loaded on the way.** Nothing of the results is asked for until the visitor scrolls, reaches for the switch, or opens a link to them.
5. **Below the lights the page's dark ground covers the mountain,** and it is no longer drawn, so the rest of the page scrolls over nothing that costs anything.
6. **The switch in the corner** moves the page: "Test results" goes down to them, "Mountain" back up. It shows where the visitor is. `/#results` opens at the results, and `/dashboard/` is still a page of its own.

## Rules it must follow
- **The first screen is as fast as before:** measured before and after, the same way as in [demo-site-speed.md](demo-site-speed.md).
- **Parts don't import each other** (ADR 0008). The site loads the published page by its address, as a browser does ([ADR 0022](../adr/0022-the-results-run-inside-the-mountains-page.md)).
- **Drawings move, words don't** ([brand](../../store/brand/README.md#motion)). The scroll is the browser's own: never held, slowed or snapped.

## Edge cases
- **The mountain can't be drawn.** The still picture is pinned instead, and the results come all the same.
- **The results can't be loaded.** Their place says so, in the visitor's language, with a link to `/dashboard/`.
- **Less motion asked for.** The mountain changes its place once, half-way, and doesn't follow the scroll.
- **A phone's address bar changes the window's height.** The mountain's canvas is as high as the tallest window, so it isn't made anew in the middle of a scroll.
- **A phone's keyboard.** While the question field has the focus the page doesn't scroll, or the keyboard would push the visitor off the mountain. A touch outside the field gives the scroll back.
- **A reload further down.** The results are loaded at once and the page returns to that height.
- **Replay** waits while the visitor is at the results.

## Settled while grilling
- **Why not open `/dashboard/` at the end of the scroll?** The scroll would stop at an edge, the page would change under the hand, and scrolling back up would lead nowhere.
- **Why not an iframe?** A frame has its own window: its first screen, its dialog and its pinned header would all take the frame's height for the window's, and two scrolls would fight.
- **Why a shadow tree?** Both pages have a `.bar`, a `.field` and a `.stop` of their own. The tree keeps the styles apart without renaming half of either.
- **Why not the results' own picture of Kazbek?** The visitor would see the mountain leave and then a photo of it come. One mountain behind both is the whole idea.
- **Does the lamp stay?** Yes. In the results the map's lines come up around the pointer as before, and the lamp on the snow is the mountain's own.
- **Shouldn't the results be loaded before anyone scrolls?** It would make every visitor download them. The scroll itself gives the time: they are there 0.3 seconds after it begins, before their first line comes into the window.
- **How does anyone know there is more below?** A line at the foot of the first screen says what comes and leads there.
- **Which hard blocks does it need?** None. A test holds that nothing of the results is asked for before the visitor moves.

## Measured
23 Dec 2026, Chrome on a MacBook with an M4 chip, no cache, 20 Mbit/s with 40 ms added delay, 1,440 by 900 at double sharpness, three visits each.

| | First picture | Moving mountain | Downloaded at first | Results ready after the first scroll |
|---|---|---|---|---|
| Before | 0.12 s | 1.35 s | 2.53 MB | another page |
| **Now: loaded on the first scroll** | 0.12 to 0.13 s | 1.35 s | 2.53 MB | 0.29 to 0.31 s, 0.39 MB |
| Not chosen: loaded with the page | not measured | not measured | 2.92 MB, for visitors who never scroll too | at once |

## What the live test found
At 390 by 844 in Georgian the lights didn't rise on arrival: the longer title leaves them less than the 60% of themselves they waited for. They now also rise when their title has come up to where "Test results" brings it (`arrival.js`), and `public-odd-ways` looks for them on a phone 664 pixels high.

## Done when
On the published site, in Chrome, at 1440 by 900 and 390 by 844, in English and Georgian: the scroll goes down to the results and back, the switch does the same, a light opens its answers, the language changes both, a reload returns to the same place, and the console is empty. The time to the first picture and to the moving mountain is no longer than before.
