import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

interface GearSet {
  id: string;
  items: { sku: string; quantity: number }[];
}

interface Product {
  sku: string;
  slot: string;
  // biome-ignore lint/style/useNamingConvention: the shop's file names it so, and every part reads that file
  price_gel: number;
  specs: { crampons?: string; binding?: string };
}

function shopFile(name: string): unknown {
  return JSON.parse(readFileSync(fileURLToPath(new URL(`../../store/${name}`, import.meta.url)), "utf8"));
}

const { groups, sets } = shopFile("sets.json") as { groups: { slots: string[] }[]; sets: GearSet[] };
const sold = new Map((shopFile("products.json") as Product[]).map((product) => [product.sku, product]));
const slots = groups.flatMap((group) => group.slots);

function gear(set: GearSet): Product[] {
  return set.items.flatMap((item) => sold.get(item.sku) ?? []);
}

describe("the shop's three sets", () => {
  it("are Trail, Alpine and Summit, in the order of the way up", () => {
    expect(sets.map((set) => set.id)).toEqual(["trail", "alpine", "summit"]);
  });

  it("share no product, so a higher set is better gear and not only more of it", () => {
    const skus = sets.flatMap((set) => set.items.map((item) => item.sku));
    expect(new Set(skus).size).toBe(skus.length);
  });

  it("cost more in every slot the higher they go", () => {
    for (const slot of slots) {
      const prices = sets
        .flatMap((set) => gear(set).filter((product) => product.slot === slot))
        .map((product) => product.price_gel);
      expect(prices, slot).toEqual(prices.toSorted((one, other) => one - other));
      expect(new Set(prices).size, slot).toBe(prices.length);
    }
  });

  it.each(sets)("$id holds only things the shop sells, one for a slot, in the groups' order", (set) => {
    const places = gear(set).map((product) => slots.indexOf(product.slot));
    expect(places).toHaveLength(set.items.length);
    expect(places).not.toContain(-1);
    expect(places).toEqual([...new Set(places)].toSorted((one, other) => one - other));
    expect(set.items.every((item) => Number.isInteger(item.quantity) && item.quantity > 0)).toBe(true);
  });

  it.each(sets.slice(1))("$id has crampons that fit its boots", (set) => {
    const find = (slot: string) => gear(set).find((product) => product.slot === slot)?.specs;
    expect(find("crampons")?.binding).toBeDefined();
    expect(find("crampons")?.binding).toBe(find("boots")?.crampons);
  });
});
