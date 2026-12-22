import { describe, expect, it } from "vitest";
import { buildRelief, type TerrainMeta } from "../src/core/relief";

const SIZE = 8;
const U16 = 65_535;
const meta: TerrainMeta = {
  size: SIZE,
  spanMetres: 8000,
  lowestMetres: 1000,
  highestMetres: 5000,
  summit: { lat: 42.7, lon: 44.5 },
  sunAzimuth: 105,
  angleRange: [-20, 70],
  bits: { heights: 14, sun: 10, sky: 8 },
  sources: [],
};
const options = { stretch: 1.5, sinkFrom: 0.7, meshEvery: 1 };

function flat(height: number): Uint16Array {
  return new Uint16Array(SIZE * SIZE).fill(height);
}

// Every point sees the whole sky and has level ground towards the sun.
function openSky(): Uint16Array {
  const light = new Uint16Array(SIZE * SIZE * 2);
  for (let i = 0; i < SIZE * SIZE; i++) {
    light[i * 2] = Math.round((20 / 90) * U16);
    light[i * 2 + 1] = U16;
  }
  return light;
}

describe("the mountain's shape", () => {
  it("lays the points out in kilometres, north row first, centred on the summit", () => {
    const relief = buildRelief(meta, flat(0), openSky(), options);
    expect(relief.spanKm).toBe(8);
    expect(relief.meshSize).toBe(SIZE);
    // The first point is the north-west one: half a cell in from the corner.
    expect(relief.positions[0]).toBeCloseTo(-3.5, 6);
    expect(relief.positions[2]).toBeCloseTo(-3.5, 6);
    expect(relief.uvs[0]).toBeCloseTo(0.5 / SIZE, 6);
    const last = SIZE * SIZE - 1;
    expect(relief.positions[last * 3]).toBeCloseTo(3.5, 6);
    expect(relief.positions[last * 3 + 2]).toBeCloseTo(3.5, 6);
  });

  it("draws heights stretched, and lets the land sink to the lowest ground at the edge", () => {
    const relief = buildRelief(meta, flat(U16), openSky(), options);
    const middle = (SIZE / 2) * SIZE + SIZE / 2;
    expect(relief.positions[middle * 3 + 1]).toBeCloseTo(5 * 1.5, 4);
    // A corner is further out than the edge, so it has sunk all the way.
    expect(relief.positions[1]).toBeCloseTo(1 * 1.5, 4);
  });

  it("reads the light: level ground towards the sun, and the whole sky seen", () => {
    const relief = buildRelief(meta, flat(0), openSky(), options);
    const middle = (SIZE / 2) * SIZE + SIZE / 2;
    expect(relief.surface[middle * 4]).toBeCloseTo(0, 6);
    expect(relief.surface[middle * 4 + 1]).toBeCloseTo(0, 6);
    expect(relief.surface[middle * 4 + 2]).toBeCloseTo(0, 3);
    expect(relief.surface[middle * 4 + 3]).toBe(1);
  });

  it("tilts the surface away from higher ground", () => {
    const heights = new Uint16Array(SIZE * SIZE);
    for (let row = 0; row < SIZE; row++) {
      for (let col = 0; col < SIZE; col++) {
        // Rising towards the east.
        heights[row * SIZE + col] = Math.round((col / (SIZE - 1)) * U16);
      }
    }
    const relief = buildRelief(meta, heights, openSky(), { ...options, sinkFrom: 0.99 });
    const middle = (SIZE / 2) * SIZE + SIZE / 2;
    expect(relief.surface[middle * 4]).toBeLessThan(-0.1);
    expect(relief.surface[middle * 4 + 1]).toBeCloseTo(0, 6);
  });

  it("joins the points into two triangles a cell, all inside the mesh", () => {
    const relief = buildRelief(meta, flat(0), openSky(), { ...options, meshEvery: 2 });
    expect(relief.meshSize).toBe(4);
    expect(relief.indices.length).toBe(3 * 3 * 6);
    expect(Math.max(...relief.indices)).toBe(4 * 4 - 1);
    expect(relief.positions.length).toBe(4 * 4 * 3);
  });

  it("refuses files that don't match terrain.json, and says so", () => {
    expect(() => buildRelief(meta, new Uint16Array(10), openSky(), options)).toThrow("expected 8 x 8 points");
  });
});
