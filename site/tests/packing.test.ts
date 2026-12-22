import { describe, expect, it } from "vitest";
import { unpack } from "../src/core/packing";
import { seeded } from "./random";

const U16 = 65_535;

// tools/packing.py in short: the difference from the row above, then from the point before, folded
// so that small steps either way are small numbers, and all low bytes before all high ones.
function pack(grids: readonly (readonly number[])[], size: number): Uint8Array {
  const points = size * size;
  const bytes = new Uint8Array(points * 2 * grids.length);
  for (const [index, grid] of grids.entries()) {
    const at = (row: number, col: number): number => (row < 0 || col < 0 ? 0 : (grid[row * size + col] ?? 0));
    for (let i = 0; i < points; i++) {
      const [row, col] = [Math.floor(i / size), i % size];
      const step = at(row, col) - at(row - 1, col) - at(row, col - 1) + at(row - 1, col - 1);
      const folded = step < 0 ? -2 * step - 1 : 2 * step;
      bytes[index * points * 2 + i] = folded % 256;
      bytes[index * points * 2 + points + i] = Math.floor(folded / 256);
    }
  }
  return bytes;
}

describe("the terrain's packing", () => {
  it("gives every point back, whatever the numbers are", () => {
    const random = seeded(7);
    for (let round = 0; round < 40; round++) {
      const size = 2 + Math.floor(random() * 12);
      const bits = [1 + Math.floor(random() * 14), 1 + Math.floor(random() * 14)];
      const grids = bits.map((kept) => Array.from({ length: size * size }, () => Math.floor(random() * 2 ** kept)));
      const values = unpack(pack(grids, size), size, bits);
      for (const [index, grid] of grids.entries()) {
        const scale = U16 / (2 ** (bits[index] ?? 0) - 1);
        const own = Array.from(grid.keys(), (point) => values[point * 2 + index]);
        expect(own).toEqual(grid.map((value) => Math.round(value * scale)));
      }
    }
  });

  it("refuses a file of the wrong length", () => {
    expect(() => unpack(new Uint8Array(31), 4, [8])).toThrow("don't match terrain.json");
  });
});
