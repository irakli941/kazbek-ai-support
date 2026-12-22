// Today on the live demo, as /api/live tells it: four counts and where other visitors' questions
// landed. No visitor's words come, only the help page that answered and how well it fitted.

import type { Lang } from "./answer";
import { type Fit, pageOf } from "./lights";
import type { Triple } from "./look";
import type { Visit } from "./visit";

export interface OtherLight {
  readonly page: string;
  readonly lang: Lang;
  // To the minute, as the counter wrote it.
  readonly at: string;
  readonly score: number;
  readonly refuseBelow: number;
}

export interface Today {
  readonly answered: number;
  readonly refunds: number;
  readonly stopped: number;
  readonly dollars: number;
  readonly lights: readonly OtherLight[];
}

// The reply's own limit.
export const MOST_OTHERS = 30;

// A row of zeros says the demo is dead, not that it is new: then there is no row.
export function hasNews(today: Today): boolean {
  return today.answered + today.refunds + today.stopped > 0;
}

// A real cost never reads as free.
export function dollars(amount: number): string {
  return amount > 0 && amount < 0.01 ? "<$0.01" : `$${amount.toFixed(2)}`;
}

// How many of the visitor's own typed questions lit each help page; replays are not theirs.
export function ownPages(visit: Visit): ReadonlyMap<string, number> {
  const pages = new Map<string, number>();
  for (const { reply, replay } of visit.asked) {
    const best = reply.kind === "told" && !replay ? reply.told.passages[0] : undefined;
    if (best) {
      const page = pageOf(best.id);
      pages.set(page, (pages.get(page) ?? 0) + 1);
    }
  }
  return pages;
}

export function keyOf({ page, lang, at }: OtherLight): string {
  return `${page} ${lang} ${at}`;
}

// The visitor's own questions come back in the reply a minute later. Among the lights that weren't
// there when the page first asked, the earliest one for each of their questions' pages is theirs.
// No clock is compared: the visitor's may be wrong.
function others(
  lights: readonly OtherLight[],
  own: ReadonlyMap<string, number>,
  before: ReadonlySet<string>,
): OtherLight[] {
  const left = new Map(own);
  return lights.filter((light) => {
    const mine = left.get(light.page) ?? 0;
    if (mine > 0 && !before.has(keyOf(light))) {
      left.set(light.page, mine - 1);
      return false;
    }
    return true;
  });
}

// Where the other visitors' lights stand: as a typed question would, an answer by its page and
// score, and one under the cut, where no model was asked, on the mist.
export function othersAt(
  today: Today,
  place: (fit: Fit, seed: string) => Triple,
  own: { readonly pages: ReadonlyMap<string, number>; readonly before: ReadonlySet<string> },
): readonly Triple[] {
  const oldestFirst = today.lights.toSorted((a, b) => Date.parse(a.at) - Date.parse(b.at));
  return others(oldestFirst, own.pages, own.before)
    .slice(-MOST_OTHERS)
    .map(({ page, at, score, refuseBelow }) =>
      place(
        { kind: score < refuseBelow ? "unknown" : "answer", refuseBelow, passages: [{ id: page, score }] },
        `${page} ${at}`,
      ),
    );
}
