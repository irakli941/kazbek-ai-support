// Loads the baked route and checks it before the page draws it.

import type { Route } from "../core/route";
import { STOP_IDS } from "../core/stops";
import { count, type Fields, fields, oneOf, text } from "./json";

const URL_OF_ROUTE = `${import.meta.env.BASE_URL}terrain/route.json`;

function list(from: Fields, key: string): readonly unknown[] {
  const value = from[key];
  if (!Array.isArray(value)) {
    throw new TypeError(`"${key}" should be a list.`);
  }
  return value;
}

function point(value: unknown): readonly [number, number] {
  const [east, south] = Array.isArray(value) ? (value as unknown[]) : [];
  if (!(Number.isFinite(east) && Number.isFinite(south))) {
    throw new TypeError("A point should be two numbers.");
  }
  return [Number(east), Number(south)];
}

export function parseRoute(value: unknown): Route {
  const from = fields(value, "route.json");
  const points = list(from, "points").map(point);
  const found = new Map(
    list(from, "stops").map((each) => {
      const stop = fields(each, "A stop");
      return [oneOf(stop, "set", STOP_IDS), count(stop, "point")];
    }),
  );
  const [trail, alpine, summit] = STOP_IDS.map((id) => {
    const at = found.get(id);
    if (at === undefined || !(at in points)) {
      throw new TypeError(`The ${id} stop is not one of the points.`);
    }
    return at;
  }) as [number, number, number];
  const source = fields(from.source, "source");
  return {
    points,
    stops: { trail, alpine, summit },
    credit: { text: text(source, "credit"), url: text(source, "url") },
  };
}

export async function loadRoute(): Promise<Route> {
  const reply = await fetch(URL_OF_ROUTE);
  if (!reply.ok) {
    throw new Error(`Could not load route.json (${reply.status}).`);
  }
  return parseRoute(await reply.json());
}
