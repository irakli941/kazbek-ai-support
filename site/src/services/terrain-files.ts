// Loads the baked terrain files and checks them before anything inside trusts them.

import { unpack } from "../core/packing";
import type { TerrainMeta, TerrainSource } from "../core/relief";

export interface TerrainFiles {
  readonly meta: TerrainMeta;
  readonly heights: Uint16Array;
  readonly light: Uint16Array;
}

// Not in TerrainFiles: it can be on its way while the others are still being read.
export const GROUND_URL = `${import.meta.env.BASE_URL}terrain/ground.webp`;
const FOLDER = `${import.meta.env.BASE_URL}terrain/`;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function number(record: Record<string, unknown>, key: string): number {
  const value = record[key];
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error(`terrain.json: "${key}" should be a number.`);
  }
  return value;
}

function text(record: Record<string, unknown>, key: string): string {
  const value = record[key];
  if (typeof value !== "string") {
    throw new Error(`terrain.json: "${key}" should be text.`);
  }
  return value;
}

function bitCount(record: Record<string, unknown>, key: string): number {
  const value = number(record, key);
  if (!Number.isInteger(value) || value < 1 || value > 16) {
    throw new Error(`terrain.json: "${key}" should be a whole number of bits from 1 to 16.`);
  }
  return value;
}

function source(value: unknown): TerrainSource {
  if (!isRecord(value)) {
    throw new Error('terrain.json: each of "sources" should be an object.');
  }
  return {
    what: text(value, "what"),
    name: text(value, "name"),
    url: text(value, "url"),
    credit: text(value, "credit"),
  };
}

export function parseMeta(value: unknown): TerrainMeta {
  if (!isRecord(value)) {
    throw new Error("terrain.json should be an object.");
  }
  const { summit, angleRange, sources, bits } = value;
  if (!isRecord(summit)) {
    throw new Error('terrain.json: "summit" should be an object.');
  }
  if (!Array.isArray(angleRange) || angleRange.length !== 2) {
    throw new Error('terrain.json: "angleRange" should be two numbers.');
  }
  const [low, high] = angleRange as unknown[];
  if (typeof low !== "number" || typeof high !== "number" || !(low < high)) {
    throw new Error('terrain.json: "angleRange" should be two numbers, the lower one first.');
  }
  if (!isRecord(bits)) {
    throw new Error('terrain.json: "bits" should be an object.');
  }
  if (!Array.isArray(sources)) {
    throw new Error('terrain.json: "sources" should be a list.');
  }
  const size = number(value, "size");
  if (!Number.isInteger(size) || size < 2 || size > 4096) {
    throw new Error('terrain.json: "size" should be a whole number from 2 to 4096.');
  }
  const lowestMetres = number(value, "lowestMetres");
  const highestMetres = number(value, "highestMetres");
  if (!(lowestMetres < highestMetres)) {
    throw new Error('terrain.json: "lowestMetres" should be below "highestMetres".');
  }
  return {
    size,
    spanMetres: number(value, "spanMetres"),
    lowestMetres,
    highestMetres,
    summit: { lat: number(summit, "lat"), lon: number(summit, "lon") },
    sunAzimuth: number(value, "sunAzimuth"),
    angleRange: [low, high],
    bits: { heights: bitCount(bits, "heights"), sun: bitCount(bits, "sun"), sky: bitCount(bits, "sky") },
    sources: sources.map(source),
  };
}

async function unzipped(response: Response): Promise<Uint8Array> {
  if (!response.body) {
    throw new Error("A terrain file came back empty.");
  }
  const plain = response.body.pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(plain).arrayBuffer());
}

async function get(name: string): Promise<Response> {
  const response = await fetch(FOLDER + name);
  if (!response.ok) {
    throw new Error(`Could not load ${name} (${response.status}).`);
  }
  return response;
}

export async function loadTerrain(): Promise<TerrainFiles> {
  const [metaResponse, heightsResponse, lightResponse] = await Promise.all([
    get("terrain.json"),
    get("heights.pack"),
    get("light.pack"),
  ]);
  const [facts, heights, light] = await Promise.all([
    metaResponse.json(),
    unzipped(heightsResponse),
    unzipped(lightResponse),
  ]);
  const meta = parseMeta(facts);
  return {
    meta,
    heights: unpack(heights, meta.size, [meta.bits.heights]),
    light: unpack(light, meta.size, [meta.bits.sun, meta.bits.sky]),
  };
}
