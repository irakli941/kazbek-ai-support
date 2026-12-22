// The mountain's shape, worked out from the baked files. World units are kilometres: x is east,
// z is south, y is up, and the summit stands on the y axis.

export interface TerrainSource {
  readonly what: string;
  readonly name: string;
  readonly url: string;
  readonly credit: string;
}

export interface TerrainMeta {
  readonly size: number;
  readonly spanMetres: number;
  readonly lowestMetres: number;
  readonly highestMetres: number;
  readonly summit: { readonly lat: number; readonly lon: number };
  readonly sunAzimuth: number;
  readonly angleRange: readonly [number, number];
  // How finely each grid is stored (tools/packing.py).
  readonly bits: { readonly heights: number; readonly sun: number; readonly sky: number };
  readonly sources: readonly TerrainSource[];
}

export interface ReliefOptions {
  // Heights are drawn this many times taller than they are, as relief maps do.
  readonly stretch: number;
  // From this share of the way to the edge, the land sinks into the mist, so the square the
  // data was cut to is never seen.
  readonly sinkFrom: number;
  // The mesh takes every nth point. The light is worked out for every point all the same.
  readonly meshEvery: number;
}

export interface Relief {
  readonly size: number;
  readonly spanKm: number;
  readonly stretch: number;
  readonly meshSize: number;
  readonly positions: Float32Array;
  readonly uvs: Float32Array;
  readonly indices: Uint32Array;
  // Four numbers for every point, north row first: the surface normal's east and south parts,
  // the slope up to the highest ground towards the sun (a point is lit when the sun's own slope
  // is above it), and the share of the sky the point sees.
  readonly surface: Float32Array;
}

const U16 = 65_535;

function smoothstep(from: number, to: number, value: number): number {
  const t = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return t * t * (3 - 2 * t);
}

// The numbers every step below needs, worked out once.
interface Grid {
  readonly size: number;
  readonly step: number;
  readonly half: number;
  readonly stretch: number;
}

// Each point is the middle of its cell, as in the pictures the data came from.
function along(grid: Grid, index: number): number {
  return (index + 0.5) * grid.step - grid.half;
}

// The height each point is drawn at: stretched, and sunk into the mist towards the edge.
function drawnHeights(meta: TerrainMeta, heights: Uint16Array, sinkFrom: number, grid: Grid): Float32Array {
  const lowKm = meta.lowestMetres / 1000;
  const rangeKm = (meta.highestMetres - meta.lowestMetres) / 1000;
  const drawn = new Float32Array(grid.size * grid.size);
  for (let row = 0; row < grid.size; row++) {
    for (let col = 0; col < grid.size; col++) {
      const i = row * grid.size + col;
      const trueKm = lowKm + ((heights[i] ?? 0) / U16) * rangeKm;
      const fromCentre = Math.hypot(along(grid, col), along(grid, row)) / grid.half;
      const sink = smoothstep(sinkFrom, 1, fromCentre);
      drawn[i] = (lowKm + (trueKm - lowKm) * (1 - sink)) * grid.stretch;
    }
  }
  return drawn;
}

function surfaceOf(
  angles: readonly [number, number],
  light: Uint16Array,
  drawn: Float32Array,
  grid: Grid,
): Float32Array {
  const { size, step, stretch } = grid;
  const [angleLow, angleHigh] = angles;
  const surface = new Float32Array(size * size * 4);
  const y = (row: number, col: number): number => drawn[row * size + col] ?? 0;
  for (let row = 0; row < size; row++) {
    const north = Math.max(row - 1, 0);
    const south = Math.min(row + 1, size - 1);
    for (let col = 0; col < size; col++) {
      const west = Math.max(col - 1, 0);
      const east = Math.min(col + 1, size - 1);
      const dx = (y(row, east) - y(row, west)) / ((east - west) * step);
      const dz = (y(south, col) - y(north, col)) / ((south - north) * step);
      const length = Math.hypot(dx, 1, dz);
      const i = row * size + col;
      const degrees = angleLow + ((light[i * 2] ?? 0) / U16) * (angleHigh - angleLow);
      surface[i * 4] = -dx / length;
      surface[i * 4 + 1] = -dz / length;
      surface[i * 4 + 2] = Math.tan((degrees * Math.PI) / 180) * stretch;
      surface[i * 4 + 3] = (light[i * 2 + 1] ?? 0) / U16;
    }
  }
  return surface;
}

interface MeshPoints {
  readonly meshSize: number;
  readonly positions: Float32Array;
  readonly uvs: Float32Array;
}

function meshOf(drawn: Float32Array, every: number, grid: Grid): MeshPoints {
  const { size } = grid;
  const meshSize = Math.floor((size - 1) / every) + 1;
  const positions = new Float32Array(meshSize * meshSize * 3);
  const uvs = new Float32Array(meshSize * meshSize * 2);
  for (let row = 0; row < meshSize; row++) {
    for (let col = 0; col < meshSize; col++) {
      const i = row * meshSize + col;
      positions[i * 3] = along(grid, col * every);
      positions[i * 3 + 1] = drawn[row * every * size + col * every] ?? 0;
      positions[i * 3 + 2] = along(grid, row * every);
      uvs[i * 2] = (col * every + 0.5) / size;
      uvs[i * 2 + 1] = (row * every + 0.5) / size;
    }
  }
  return { meshSize, positions, uvs };
}

export function buildRelief(
  meta: TerrainMeta,
  heights: Uint16Array,
  light: Uint16Array,
  options: ReliefOptions,
): Relief {
  const { size } = meta;
  if (heights.length !== size * size || light.length !== size * size * 2) {
    throw new Error(`The terrain files don't match terrain.json: expected ${size} x ${size} points.`);
  }
  const spanKm = meta.spanMetres / 1000;
  const grid: Grid = { size, step: spanKm / size, half: spanKm / 2, stretch: options.stretch };
  const drawn = drawnHeights(meta, heights, options.sinkFrom, grid);
  const mesh = meshOf(drawn, options.meshEvery, grid);
  return {
    size,
    spanKm,
    stretch: options.stretch,
    ...mesh,
    indices: gridIndices(mesh.meshSize),
    surface: surfaceOf(meta.angleRange, light, drawn, grid),
  };
}

// The drawn height of the ground at a place, between the mesh's points. Outside the square it is
// the height at the nearest edge.
export function heightAt(relief: Relief, east: number, south: number): number {
  const { meshSize, positions } = relief;
  const first = positions[0] ?? 0;
  const spacing = (positions[3] ?? 0) - first;
  const last = meshSize - 1;
  const col = Math.min(last, Math.max(0, (east - first) / spacing));
  const row = Math.min(last, Math.max(0, (south - first) / spacing));
  const col0 = Math.min(last - 1, Math.floor(col));
  const row0 = Math.min(last - 1, Math.floor(row));
  const y = (r: number, c: number): number => positions[(r * meshSize + c) * 3 + 1] ?? 0;
  const across = col - col0;
  const down = row - row0;
  const north = y(row0, col0) * (1 - across) + y(row0, col0 + 1) * across;
  const southern = y(row0 + 1, col0) * (1 - across) + y(row0 + 1, col0 + 1) * across;
  return north * (1 - down) + southern * down;
}

function gridIndices(size: number): Uint32Array {
  const indices = new Uint32Array((size - 1) * (size - 1) * 6);
  let at = 0;
  for (let row = 0; row < size - 1; row++) {
    for (let col = 0; col < size - 1; col++) {
      const a = row * size + col;
      const b = a + 1;
      const c = a + size;
      const d = c + 1;
      indices[at++] = a;
      indices[at++] = c;
      indices[at++] = b;
      indices[at++] = b;
      indices[at++] = c;
      indices[at++] = d;
    }
  }
  return indices;
}
