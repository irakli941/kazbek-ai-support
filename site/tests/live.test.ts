import { describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import type { Fit } from "../src/core/lights";
import { dollars, hasNews, keyOf, MOST_OTHERS, othersAt, ownPages, type Today } from "../src/core/live";
import type { Triple } from "../src/core/look";
import { ARRIVING, type Visit } from "../src/core/visit";
import { askToday, parseToday } from "../src/services/live";

// As the Worker sends it, with its own key names.
const REPLY = JSON.parse(
  '{"day":"2026-12-23","answered":12,"refunds":3,"stopped":2,"dollars":0.04,' +
    '"lights":[{"page":"returns","lang":"ka","at":"2026-12-23T09:41Z","score":0.93,"refuse_below":0.0005}]}',
) as { readonly lights: readonly object[] };

const light = (page: string, at: string) => ({ page, lang: "en", at, score: 0.9, refuseBelow: 0.001 }) as const;
const today = (lights: Today["lights"]): Today => ({ answered: 1, refunds: 0, stopped: 0, dollars: 0, lights });
const ORIGIN: Triple = [0, 0, 0];

function told(page: string): Told {
  const passage = { id: `${page}#one`, title: "", text: "", lang: "en", score: 0.9, byKeywords: undefined } as const;
  return {
    kind: "answer",
    text: "",
    lang: "en",
    searched: "",
    how: "typed",
    passages: [passage],
    refuseBelow: 0.001,
    model: undefined,
    seconds: 1,
  } as unknown as Told;
}

describe("today's numbers", () => {
  it("reads the Worker's reply, and leaves out a light it can't place", () => {
    const read = parseToday({ ...REPLY, lights: [...REPLY.lights, { page: "returns", lang: "ka", at: "x" }] });
    expect(read).toEqual({
      answered: 12,
      refunds: 3,
      stopped: 2,
      dollars: 0.04,
      lights: [{ page: "returns", lang: "ka", at: "2026-12-23T09:41Z", score: 0.93, refuseBelow: 0.0005 }],
    });
  });

  it("is no reply when the Worker has none, fails, or says something else", async () => {
    expect(await askToday(() => Promise.resolve(Response.json(REPLY)))).toBeDefined();
    expect(await askToday(() => Promise.resolve(new Response("", { status: 404 })))).toBeUndefined();
    expect(await askToday(() => Promise.reject(new TypeError("offline")))).toBeUndefined();
    expect(await askToday(() => Promise.resolve(Response.json({ answered: "many" })))).toBeUndefined();
    expect(await askToday(() => Promise.resolve(new Response("<html>")))).toBeUndefined();
  });

  it("says later when there were too many requests, so the numbers stay", async () => {
    expect(await askToday(() => Promise.resolve(new Response("", { status: 429 })))).toBe("later");
  });

  it("shows no row while nothing happened today", () => {
    expect(hasNews({ answered: 0, refunds: 0, stopped: 0, dollars: 0, lights: [] })).toBe(false);
    expect(hasNews({ answered: 0, refunds: 0, stopped: 1, dollars: 0, lights: [] })).toBe(true);
  });

  it("never shows a real cost as free", () => {
    expect(dollars(0)).toBe("$0.00");
    expect(dollars(0.004)).toBe("<$0.01");
    expect(dollars(0.04)).toBe("$0.04");
    expect(dollars(1.235)).toBe("$1.24");
  });
});

// The seed of each light placed, in order.
function seedsOf(lights: Today["lights"], pages: ReadonlyMap<string, number>, before: ReadonlySet<string>): string[] {
  const seeds: string[] = [];
  othersAt(
    today(lights),
    (_, seed) => {
      seeds.push(seed);
      return ORIGIN;
    },
    { pages, before },
  );
  return seeds;
}

describe("other visitors' lights", () => {
  it("land as a typed question about the same help page would, and one under the cut on the mist", () => {
    const asked: Fit[] = [];
    const under = { ...light("returns", "2026-12-23T09:42Z"), score: 0.0001 };
    othersAt(
      today([light("returns", "2026-12-23T09:41Z"), under]),
      (fit) => {
        asked.push(fit);
        return ORIGIN;
      },
      { pages: new Map(), before: new Set() },
    );
    expect(asked).toEqual([
      { kind: "answer", refuseBelow: 0.001, passages: [{ id: "returns", score: 0.9 }] },
      { kind: "unknown", refuseBelow: 0.001, passages: [{ id: "returns", score: 0.0001 }] },
    ]);
  });

  it("leave out one new light for each of the visitor's own questions, and keep the rest", () => {
    const old = light("returns", "2026-12-23T08:59Z");
    const lights = [
      light("returns", "2026-12-23T09:07Z"),
      old,
      light("returns", "2026-12-23T09:05Z"),
      light("delivery", "2026-12-23T09:05Z"),
    ];
    expect(seedsOf(lights, new Map([["returns", 1]]), new Set([keyOf(old)]))).toEqual([
      "returns 2026-12-23T08:59Z",
      "delivery 2026-12-23T09:05Z",
      "returns 2026-12-23T09:07Z",
    ]);
  });

  it("are at most the reply's own limit, the newest, whatever order they come in", () => {
    const lights = Array.from({ length: 40 }, (_, i) => light(`page-${i}`, `2026-12-23T09:${String(i + 10)}Z`));
    const seeds = seedsOf(lights.toReversed(), new Map(), new Set());
    expect(seeds).toHaveLength(MOST_OTHERS);
    expect(seeds[0]).toBe("page-10 2026-12-23T09:20Z");
    expect(seeds.at(-1)).toBe("page-39 2026-12-23T09:49Z");
  });

  it("know the visitor's own pages, and a replay is not the visitor's", () => {
    const place = { position: ORIGIN, known: true };
    const visit: Visit = {
      ...ARRIVING,
      asked: [
        { question: "a", reply: { kind: "told", told: told("returns"), place } },
        { question: "b", reply: { kind: "told", told: told("delivery"), place }, replay: true },
        { question: "c", reply: { kind: "waiting" } },
      ],
    };
    expect(ownPages(visit)).toEqual(new Map([["returns", 1]]));
  });
});
