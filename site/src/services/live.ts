// Asks the site's Worker for today's numbers. Anything but a good reply is no reply: the row
// simply doesn't show.

import type { Lang } from "../core/answer";
import type { OtherLight, Today } from "../core/live";
import { count, type Fields, fields, oneOf, text } from "./json";

const ADDRESS = "/api/live";
const PATIENCE_MS = 10_000;
const TOO_MANY = 429;
const LANGS: readonly Lang[] = ["en", "ka"];

function light(value: unknown): OtherLight {
  const from = fields(value, "A light");
  return {
    page: text(from, "page"),
    lang: oneOf(from, "lang", LANGS),
    at: text(from, "at"),
    score: count(from, "score"),
    refuseBelow: count(from, "refuse_below"),
  };
}

// A light that can't be placed is left out; the numbers still count.
function lights(from: Fields): OtherLight[] {
  const value = from.lights;
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((each) => {
    try {
      return [light(each)];
    } catch {
      return [];
    }
  });
}

export function parseToday(value: unknown): Today {
  const from = fields(value, "Today's numbers");
  return {
    answered: count(from, "answered"),
    refunds: count(from, "refunds"),
    stopped: count(from, "stopped"),
    dollars: count(from, "dollars"),
    lights: lights(from),
  };
}

// "later": too many requests from this address, so the numbers the page has still stand.
export async function askToday(send: typeof fetch = fetch): Promise<Today | "later" | undefined> {
  try {
    const reply = await send(ADDRESS, { signal: AbortSignal.timeout(PATIENCE_MS) });
    if (reply.status === TOO_MANY) {
      return "later";
    }
    return reply.ok ? parseToday(await reply.json()) : undefined;
  } catch {
    return undefined;
  }
}
