// Reads the terrain's numbers back, after unzipping. tools/packing.py writes them and says how.

const U16 = 65_535;

// One entry of `bits` for each grid in the file. The result holds the grids side by side: the
// first point of each, then the second of each.
export function unpack(bytes: Uint8Array, size: number, bits: readonly number[]): Uint16Array {
  const points = size * size;
  if (bytes.length !== points * 2 * bits.length) {
    throw new Error(`The terrain files don't match terrain.json: expected ${size} x ${size} points.`);
  }
  const values = new Uint16Array(points * bits.length);
  const above = new Int32Array(size);
  for (const [grid, kept] of bits.entries()) {
    const low = grid * points * 2;
    const scale = U16 / (2 ** kept - 1);
    above.fill(0);
    for (let row = 0; row < size; row++) {
      let sum = 0;
      for (let col = 0; col < size; col++) {
        const at = low + row * size + col;
        const folded = (bytes[at] ?? 0) + (bytes[at + points] ?? 0) * 256;
        sum += folded % 2 === 1 ? -(folded + 1) / 2 : folded / 2;
        const value = (above[col] ?? 0) + sum;
        above[col] = value;
        values[(row * size + col) * bits.length + grid] = Math.round(value * scale);
      }
    }
  }
  return values;
}
