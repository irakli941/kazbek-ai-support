import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { describe, expect, it } from "vitest";
import { unpack } from "../src/core/packing";
import { parseMeta } from "../src/services/terrain-files";

const FOLDER = new URL("../public/terrain/", import.meta.url);

function baked(): unknown {
  return JSON.parse(readFileSync(new URL("terrain.json", FOLDER), "utf8"));
}

function without(key: string): Record<string, unknown> {
  const meta = baked() as Record<string, unknown>;
  delete meta[key];
  return meta;
}

describe("the baked terrain", () => {
  it("is read as the page expects it", () => {
    const meta = parseMeta(baked());
    expect(meta.size).toBe(1024);
    expect(meta.highestMetres).toBeGreaterThan(5000);
    expect(meta.lowestMetres).toBeLessThan(meta.highestMetres);
    expect(meta.angleRange[0]).toBeLessThan(meta.angleRange[1]);
  });

  it("unpacks to the grids terrain.json promises", () => {
    const { size, bits } = parseMeta(baked());
    const heights = unpack(gunzipSync(readFileSync(new URL("heights.pack", FOLDER))), size, [bits.heights]);
    const light = unpack(gunzipSync(readFileSync(new URL("light.pack", FOLDER))), size, [bits.sun, bits.sky]);
    expect(heights.length).toBe(size * size);
    expect(light.length).toBe(size * size * 2);
    // The heights run from the lowest point to the highest, which is near the middle: the summit.
    expect(heights.reduce((low, height) => Math.min(low, height))).toBe(0);
    const top = heights.indexOf(65_535);
    expect(Math.abs((top % size) - size / 2)).toBeLessThan(size / 16);
    expect(Math.abs(Math.floor(top / size) - size / 2)).toBeLessThan(size / 16);
  });

  it("names where each data set came from, with the credit its licence asks for", () => {
    const { sources } = parseMeta(baked());
    expect(sources.map((source) => source.what)).toEqual(["Elevation", "Satellite picture"]);
    for (const source of sources) {
      expect(source.url.startsWith("https://")).toBe(true);
      expect(source.credit.length).toBeGreaterThan(20);
    }
    // The tiles around Kazbek are made from these two sets, and each asks to be named.
    expect(sources[0]?.credit).toContain("EU-DEM");
    expect(sources[0]?.credit).toContain("U.S. Geological Survey");
    expect(sources[1]?.credit).toContain("Copernicus Sentinel data");
  });
});

describe("the page itself", () => {
  // Written into the page, not added by the program, so they are there on a phone, while the
  // mountain loads and when it can't be drawn.
  it("carries every credit in its own markup, with its link", () => {
    const page = readFileSync(new URL("../index.html", import.meta.url), "utf8");
    for (const source of parseMeta(baked()).sources) {
      expect(page).toContain(source.credit);
      expect(page).toContain(`href="${source.url}"`);
    }
  });

  it("never hides the credits in a narrow window", () => {
    const styles = readFileSync(new URL("../src/web/style.css", import.meta.url), "utf8");
    const creditRules = [...styles.matchAll(/\.credit[^{]*\{[^}]*\}/gu)].map((rule) => rule[0]);
    expect(creditRules.length).toBeGreaterThan(0);
    for (const rule of creditRules) {
      expect(rule).not.toContain("display: none");
    }
  });
});

describe("a terrain.json that is wrong", () => {
  it.each([
    ["not an object", 7, "should be an object"],
    ["no size", without("size"), '"size" should be a number'],
    ["no summit", without("summit"), '"summit" should be an object'],
    ["no sources", without("sources"), '"sources" should be a list'],
    ["no bits", without("bits"), '"bits" should be an object'],
    ["too many bits", { ...(baked() as object), bits: { heights: 40, sun: 10, sky: 8 } }, "bits from 1 to 16"],
    ["a size of zero", { ...(baked() as object), size: 0 }, "whole number from 2 to 4096"],
    ["heights upside down", { ...(baked() as object), lowestMetres: 6000 }, '"lowestMetres" should be below'],
    ["angles upside down", { ...(baked() as object), angleRange: [70, -20] }, "the lower one first"],
    [
      "a source without a credit",
      { ...(baked() as object), sources: [{ what: "x", name: "y", url: "z" }] },
      '"credit" should be text',
    ],
  ])("is refused with a reason: %s", (_name, value, reason) => {
    expect(() => parseMeta(value)).toThrow(reason);
  });
});
