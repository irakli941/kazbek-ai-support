import { describe, expect, it } from "vitest";
import { mistNoise } from "../src/core/noise";

const SIZE = 64;

// The biggest jump between two pixels that are neighbours in the picture, per channel.
function biggestStep(pixels: Uint8Array, from: (row: number) => number, to: (row: number) => number): number {
  let biggest = 0;
  for (let row = 0; row < SIZE; row++) {
    for (let channel = 0; channel < 3; channel++) {
      const a = pixels[(row * SIZE + from(row)) * 4 + channel] ?? 0;
      const b = pixels[(row * SIZE + to(row)) * 4 + channel] ?? 0;
      biggest = Math.max(biggest, Math.abs(a - b));
    }
  }
  return biggest;
}

describe("the mist's noise", () => {
  it("is the same picture every time, and another one for another seed", () => {
    expect(mistNoise(SIZE)).toEqual(mistNoise(SIZE));
    expect(mistNoise(SIZE, 1)).not.toEqual(mistNoise(SIZE, 2));
  });

  it("fills four bytes a pixel and is fully opaque", () => {
    const pixels = mistNoise(SIZE);
    expect(pixels.length).toBe(SIZE * SIZE * 4);
    expect(pixels[3]).toBe(255);
    expect(pixels.at(-1)).toBe(255);
  });

  it("repeats without a seam: the last column meets the first as smoothly as any two neighbours", () => {
    const pixels = mistNoise(SIZE);
    const inside = biggestStep(
      pixels,
      () => SIZE / 2,
      () => SIZE / 2 + 1,
    );
    const acrossTheEdge = biggestStep(
      pixels,
      () => SIZE - 1,
      () => 0,
    );
    expect(acrossTheEdge).toBeLessThanOrEqual(inside * 2 + 8);
  });

  it("uses most of the range from dark to light", () => {
    const pixels = mistNoise(SIZE);
    const reds = Array.from({ length: SIZE * SIZE }, (_, i) => pixels[i * 4] ?? 0);
    expect(Math.min(...reds)).toBeLessThan(90);
    expect(Math.max(...reds)).toBeGreaterThan(165);
  });
});
