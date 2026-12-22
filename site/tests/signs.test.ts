import { describe, expect, it } from "vitest";
import type { Told } from "../src/core/answer";
import type { Triple } from "../src/core/look";
import { signsOf } from "../src/core/signs";
import { REFUND, STOP_IDS, STOPS } from "../src/core/stops";
import { ARRIVING, formOfReady, openStop, type Visit, visitAfter } from "../src/core/visit";

const TOLD: Told = {
  kind: "answer",
  text: "Thirty days.",
  lang: "en",
  searched: "",
  how: "typed",
  passages: [],
  refuseBelow: 0.003,
  model: undefined,
  seconds: 1,
};
const PLACES: Readonly<Record<"trail" | "alpine" | "summit", Triple>> = {
  trail: [1, 2, 3],
  alpine: [2, 3, 4],
  summit: [0, 5, 0],
};

function answered(question: string): Visit {
  const place = { position: [0, 5, 0] as const, known: true };
  return visitAfter(visitAfter(ARRIVING, { kind: "asked", question }), { kind: "told", question, told: TOLD, place });
}

describe("what stands on the mountain", () => {
  it("is the three stops, also when their questions are answered, and the one that is open is chosen", () => {
    expect(signsOf(ARRIVING, PLACES).map(({ key }) => key)).toEqual(["stop:trail", "stop:alpine", "stop:summit"]);
    for (const id of STOP_IDS) {
      for (const { words } of STOPS[id].questions.filter(({ asks }) => asks === "shop")) {
        for (const question of [words.en, words.ka]) {
          const signs = signsOf(answered(question), PLACES);
          expect(signs).toHaveLength(3);
          expect(signs.filter(({ chosen }) => chosen).map(({ key }) => key)).toEqual([`stop:${id}`]);
        }
      }
    }
  });

  it("has a light of its own for a typed question that is answered, whatever its words", () => {
    for (const question of ["Do you sell tents?", "summit", REFUND.words.en]) {
      const signs = signsOf(answered(question), PLACES);
      expect(new Set(signs.map(({ key }) => key)).size).toBe(4);
      expect(signs.filter(({ chosen }) => chosen).map(({ at }) => at)).toEqual([{ question }]);
    }
  });
});

describe("a stop", () => {
  it("stays open behind its questions and behind the order agent", () => {
    expect(openStop(visitAfter(ARRIVING, { kind: "stop", stop: "trail" }))).toBe("trail");
    expect(openStop(answered(STOPS.summit.questions[0]?.words.en ?? ""))).toBe("summit");
    expect(openStop(visitAfter(ARRIVING, { kind: "order" }))).toBe("alpine");
    expect(openStop(answered("Do you sell tents?"))).toBeUndefined();
  });

  it("knows how its questions went, in whichever language they were asked", () => {
    const [ready = REFUND, other = REFUND] = STOPS.trail.questions;
    const visit = answered(ready.words.ka);
    expect(formOfReady(visit, ready, false)).toBe("answered");
    expect(formOfReady(visit, other, false)).toBe("waiting");
    expect([formOfReady(visit, REFUND, false), formOfReady(visit, REFUND, true)]).toEqual(["waiting", "answered"]);
  });

  it("once reached stays reached, whichever lower one is opened after it", () => {
    let visit = ARRIVING;
    const highest: Visit["reached"][] = [];
    for (const stop of ["alpine", "trail", "summit", "alpine"] as const) {
      visit = visitAfter(visit, { kind: "stop", stop });
      highest.push(visit.reached);
    }
    expect(highest).toEqual(["alpine", "alpine", "summit", "summit"]);
  });
});
