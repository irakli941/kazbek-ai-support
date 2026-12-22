// The real mountain, built from the baked files as the page builds it.

import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { LOOK } from "../src/core/look";
import { unpack } from "../src/core/packing";
import { buildRelief, type Relief } from "../src/core/relief";
import { layWay, type Route, type Way } from "../src/core/route";
import { parseRoute } from "../src/services/route-file";
import { parseMeta } from "../src/services/terrain-files";

const FOLDER = new URL("../public/terrain/", import.meta.url);

function unzipped(name: string): Uint8Array {
  return gunzipSync(readFileSync(new URL(name, FOLDER)));
}

export function realMountain(): Relief {
  const meta = parseMeta(JSON.parse(readFileSync(new URL("terrain.json", FOLDER), "utf8")));
  const heights = unpack(unzipped("heights.pack"), meta.size, [meta.bits.heights]);
  const light = unpack(unzipped("light.pack"), meta.size, [meta.bits.sun, meta.bits.sky]);
  return buildRelief(meta, heights, light, {
    stretch: LOOK.stretch,
    sinkFrom: LOOK.sinkFrom,
    meshEvery: LOOK.meshEvery,
  });
}

export function realRoute(): Route {
  return parseRoute(JSON.parse(readFileSync(new URL("route.json", FOLDER), "utf8")));
}

export function realWay(mountain: Relief): Way {
  return layWay(mountain, realRoute());
}
