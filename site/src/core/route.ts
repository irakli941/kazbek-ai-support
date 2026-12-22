// The real way up Kazbek, from Gergeti church to the summit, laid on the drawn mountain.

import type { Triple } from "./look";
import { heightAt, type Relief } from "./relief";
import type { StopId } from "./stops";

export interface Route {
  // Kilometres east and south of the summit.
  readonly points: readonly (readonly [number, number])[];
  // Each stop's place in `points`.
  readonly stops: Readonly<Record<StopId, number>>;
  readonly credit: { readonly text: string; readonly url: string };
}

const ABOVE_GROUND_KM = 0.03;

export interface Way {
  readonly points: readonly Triple[];
  // How far along the route each point is, from 0 to 1.
  readonly along: readonly number[];
  readonly km: number;
  readonly stops: Readonly<Record<StopId, { readonly position: Triple; readonly along: number }>>;
}

export function layWay(relief: Relief, route: Route): Way {
  const points = route.points.map(
    ([east, south]): Triple => [east, heightAt(relief, east, south) + ABOVE_GROUND_KM, south],
  );
  const covered = [0];
  for (const [index, point] of points.slice(1).entries()) {
    const before = points[index] ?? point;
    covered.push((covered[index] ?? 0) + Math.hypot(point[0] - before[0], point[2] - before[2]));
  }
  const km = covered.at(-1) ?? 1;
  const along = covered.map((each) => each / km);
  const stop = (id: StopId): Way["stops"][StopId] => {
    const at = route.stops[id];
    return { position: points[at] ?? [0, 0, 0], along: along[at] ?? 0 };
  };
  return { points, along, km, stops: { trail: stop("trail"), alpine: stop("alpine"), summit: stop("summit") } };
}
