// What stands on the mountain now: the three stops, the questions the visitor typed, and the replayed ones.

import type { Triple } from "./look";
import { STOP_IDS, type StopId, stopOf } from "./stops";
import { openStop, type Visit } from "./visit";

export interface Sign {
  // Its own among all signs, also when a visitor types the name of a stop.
  readonly key: string;
  readonly at: { readonly stop: StopId } | { readonly question: string };
  readonly position: Triple;
  readonly chosen: boolean;
  readonly replay: boolean;
}

export function signsOf(visit: Visit, places: Readonly<Record<StopId, Triple>>): readonly Sign[] {
  const at = openStop(visit);
  const stops = STOP_IDS.map((id) => ({
    key: `stop:${id}`,
    at: { stop: id },
    position: places[id],
    chosen: id === at,
    replay: false,
  }));
  const typed = visit.asked.flatMap(({ question, reply, replay }, index) =>
    reply.kind === "told" && stopOf(question) === undefined
      ? [
          {
            key: `asked:${question}`,
            at: { question },
            position: reply.place.position,
            chosen: index === visit.open,
            replay: replay === true,
          },
        ]
      : [],
  );
  return [...stops, ...typed];
}
