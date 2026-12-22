import { describe, expect, it } from "vitest";
import { cameraAt } from "../src/core/camera";
import { hidden, inWindow } from "../src/core/pick";
import { heightAt } from "../src/core/relief";
import { langOf, nextStop, ORDER_STOP, REFUND, STOP_IDS, STOPS, stopOf } from "../src/core/stops";
import { FIRST_VIEW, STOP_VIEWS, SWAY } from "../src/core/view";
import { checkQuestion } from "../src/core/visit";
import { parseRoute } from "../src/services/route-file";
import { realMountain, realRoute, realWay } from "./mountain";

const LANGS = ["en", "ka"] as const;
const READY = STOP_IDS.flatMap((id) => STOPS[id].questions.map((ready) => ({ id, ...ready })));
const mountain = realMountain();
const way = realWay(mountain);

describe("the questions at the stops", () => {
  it("can all be sent, each is different, and one goes to the order agent", () => {
    for (const lang of LANGS) {
      const questions = READY.map(({ words }) => words[lang]);
      expect(questions.every((question) => checkQuestion(question).ok)).toBe(true);
      expect(new Set(questions).size).toBe(READY.length);
    }
    expect(READY.filter(({ asks }) => asks === "order")).toHaveLength(1);
  });

  it("are in the page's language, every one", () => {
    for (const lang of LANGS) {
      expect(READY.map(({ words }) => words[lang]).filter((words) => langOf(words) !== lang)).toEqual([]);
    }
  });

  it("know their stop in either language; a typed question has none, also when it has the refund's words", () => {
    for (const { id, asks, words } of READY) {
      const at = asks === "shop" ? id : undefined;
      expect([stopOf(words.en), stopOf(words.ka)]).toEqual([at, at]);
    }
    expect(STOPS[ORDER_STOP].questions).toContain(REFUND);
    expect(stopOf("Do you sell tents?")).toBeUndefined();
  });

  it("lead up to the summit, where the way ends", () => {
    expect([nextStop("trail"), nextStop("alpine"), nextStop("summit")]).toEqual(["alpine", "summit", undefined]);
  });
});

describe("the real route", () => {
  it("has its stops within 50 m of the heights on the maps", () => {
    const metres = { trail: 2940, alpine: 3650, summit: 5054 };
    for (const id of STOP_IDS) {
      const [, y] = way.stops[id].position;
      expect(Math.abs((y / mountain.stretch) * 1000 - metres[id])).toBeLessThan(50);
      expect(STOPS[id].place.en.replaceAll(",", "")).toContain(String(metres[id]));
      expect(STOPS[id].place.ka).toContain(String(metres[id]));
    }
  });

  it("climbs from stop to stop, ends at the top, and lies on the ground everywhere", () => {
    const { trail, alpine, summit } = way.stops;
    expect(way.along[0]).toBe(0);
    expect(trail.along).toBeGreaterThan(0);
    expect(alpine.along).toBeGreaterThan(trail.along);
    expect(summit.along).toBe(1);
    for (const [x, y, z] of way.points) {
      expect(y - heightAt(mountain, x, z)).toBeCloseTo(0.03, 6);
    }
  });

  it("is refused when its file is broken, and says where", () => {
    const source = { credit: "Maps", url: "https://example.com" };
    expect(() => parseRoute({})).toThrow("points");
    expect(() => parseRoute({ points: [[1, "2"]], stops: [], source })).toThrow("point");
    expect(() => parseRoute({ points: [[1, 2]], stops: [{ set: "trail", point: 4 }], source })).toThrow("trail");
    expect(realRoute().credit.text).toContain("OpenStreetMap");
  });
});

describe("the three stops", () => {
  it("stay in sight however the view sways, in a wide window and on a phone", () => {
    for (const aspect of [0.46, 1.33, 1.6, 2.1]) {
      const pane = { width: 1000 * aspect, height: 1000, left: 0, up: 0 };
      // The view turns back a little after it has passed the end of its sway.
      for (let share = -1.12; share <= 1.12; share += 0.14) {
        const camera = cameraAt({ ...FIRST_VIEW, turn: SWAY.around + SWAY.reach * share }, aspect, FIRST_VIEW.frame);
        for (const id of STOP_IDS) {
          const { position } = way.stops[id];
          const { x, y } = inWindow(camera, pane, position);
          expect([id, share, hidden(mountain, camera, position)]).toEqual([id, share, false]);
          expect(x > 0 && x < pane.width && y > 0 && y < pane.height).toBe(true);
        }
      }
    }
  });

  it("each show in front of the visitor when they are chosen, beside the card", () => {
    const pane = { width: 1440, height: 900, left: 222, up: 0 };
    for (const id of STOP_IDS) {
      const view = STOP_VIEWS[id];
      const camera = cameraAt(view, 1.6, view.frame);
      const { x, y } = inWindow(camera, pane, way.stops[id].position);
      expect([id, hidden(mountain, camera, way.stops[id].position)]).toEqual([id, false]);
      expect(x > 60 && x < 760 && y > 110 && y < 620).toBe(true);
    }
  });
});

describe("the saved answers on the public page", () => {
  it("hold an answer for every question the shop's assistant is asked at a stop, in both languages", async () => {
    const { readFile } = await import("node:fs/promises");
    const saved = JSON.parse(await readFile(new URL("../public/saved/answers.json", import.meta.url), "utf8"));
    const { parseTold } = await import("../src/services/chatbot");
    const shop = STOP_IDS.flatMap((id) => STOPS[id].questions).filter(({ asks }) => asks === "shop");
    expect(shop).toHaveLength(8);
    for (const { words } of shop) {
      expect(parseTold(saved[words.en]).lang).toBe("en");
      expect(parseTold(saved[words.ka]).lang).toBe("ka");
    }
  });
});
