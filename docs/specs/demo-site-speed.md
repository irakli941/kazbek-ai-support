# The demo site: the same picture for less work
Status: tested live on 21 Dec 2026, on this Mac: in Chrome with its graphics chip and without one. Not on the public site yet

Part of [the demo site](demo-site.md). The owner asked for the performance to be optimized once the rest was finished.

## What people get
The same mountain. A fast computer spends about a quarter less on each picture, so it runs cooler. A slow one draws fewer pixels by itself until the mountain moves smoothly.

## How it works
1. **Smaller numbers.** The sky and the terrain, and the glow, are kept in 4 bytes a pixel instead of 8 (`web/light-store.ts`). A browser that can't draw into that format keeps the old one.
2. **A pace the computer can hold** (`core/pace.ts`). The page looks at 3 seconds of frames together. If the middle one took longer than 25 ms, the page goes straight to the size that should take 15 ms, and never under 0.22 times the pixels. 15, because most screens refresh every 16.7 ms and a frame that misses one waits for the next.
3. **If that didn't help, it is taken back,** and the page stops trying. Then the pixels weren't the reason: some browsers hold pages to 30 pictures a second to save the battery, and a softer picture would be a loss for nothing.

## Settled
- **Why not drop the edge smoothing, which costs half a frame?** Smoothing the finished picture instead (FXAA) takes 5.0 ms, not 9.5, but it changed 0.9% of the pixels clearly ([decisions.md](../decisions.md)).
- **Why not start low and go up?** Everyone would see the soft picture first. The people with a good computer are the ones who look longest.
- **Why never up again?** Each change is a visible jump. A page that goes up and down between two sizes is worse than one that stays a little soft.
- **What about a hidden tab?** No frames come while it is hidden, and one long gap doesn't move the middle one.
- **And a computer that is busy for a moment?** Two busy seconds change nothing. After a longer stretch the picture stays softer for that visit.
- **And a window that changes size?** The page keeps its share of the pixels and measures again.
- **Which hard blocks does it need?** None. Tests hold the pace: it never goes under the smallest size, never goes down on a computer that keeps up, and always settles.

## Done when
- A table of before and after in `site/README.md`, measured in Chrome on the owner's Mac.
- The picture before and after compared pixel by pixel.
- Seen to step down in a browser that draws without a graphics chip.
