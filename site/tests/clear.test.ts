import { describe, expect, it } from "vitest";
import { type Box, liftClear, pushClear } from "../src/core/clear";
import { seeded } from "./random";

const ALPINE: Box = { left: 480, right: 610, top: 310, bottom: 345 };

describe("a question's words near the names of the stops", () => {
  it("stay where they are when nothing is in the way", () => {
    expect(liftClear({ left: 100, right: 300, top: 310, bottom: 345 }, [ALPINE])).toBe(0);
  });

  it("go up until they are over the name they would cover, and over the next one too", () => {
    const words = { left: 540, right: 680, top: 308, bottom: 343 };
    expect(liftClear(words, [ALPINE])).toBe(39);
    const summit = { left: 440, right: 550, top: 250, bottom: 280 };
    expect(liftClear(words, [summit, ALPINE])).toBe(99);
  });

  it("stay where they are when over the names they would leave the window", () => {
    expect(liftClear({ left: 540, right: 680, top: 30, bottom: 65 }, [{ ...ALPINE, top: 20, bottom: 55 }])).toBe(0);
  });

  it("never lie on a name while they are lifted, wherever the signs are", () => {
    const random = seeded(7);
    const box = (): Box => {
      const [left, top] = [random() * 900, random() * 700];
      return { left, top, right: left + 60 + random() * 200, bottom: top + 25 + random() * 60 };
    };
    let lifted = 0;
    for (let run = 0; run < 2000; run++) {
      const words = box();
      const names = [box(), box(), box()];
      const lift = liftClear(words, names);
      expect(words.top - lift).toBeGreaterThanOrEqual(0);
      lifted += lift > 0 ? 1 : 0;
      for (const name of lift > 0 ? names : []) {
        const apart = words.right <= name.left || name.right <= words.left;
        expect(apart || words.bottom - lift <= name.top || name.bottom <= words.top - lift).toBe(true);
      }
    }
    expect(lifted).toBeGreaterThan(100);
  });
});

describe("a stop's name near the page's own words", () => {
  const words = { left: 44, right: 464, top: 540, bottom: 856 };
  const trail = { left: 260, right: 440, top: 570, bottom: 620 };

  it("goes to the right of them, and stays put when it isn't in the way", () => {
    expect(pushClear(trail, words, [ALPINE], 1440)).toBe(210);
    expect(pushClear({ ...trail, top: 480, bottom: 530 }, words, [ALPINE], 1440)).toBe(0);
  });

  it("has no room when an open card begins there, or another name stands there", () => {
    expect(pushClear(trail, words, [ALPINE], 600)).toBeUndefined();
    expect(pushClear(trail, words, [{ ...ALPINE, top: 580, bottom: 615 }], 1440)).toBeUndefined();
  });
});
