// The site's own Worker (ADR 0016). It serves the page's files, hands the chat's questions to
// `kazbek-chat` and the order agent's requests to `kazbek-agent`. Neither has an address of its own
// (docs/specs/live-chat.md, docs/specs/live-agent.md). It also answers `/api/live`, the day's numbers
// and other visitors' lights, from both (docs/specs/live-numbers.md).

interface Fetcher {
  readonly fetch: (request: Request) => Promise<Response>;
}

export interface Env {
  readonly assets: Fetcher;
  // Bound only once `kazbek-chat` is published: Cloudflare refuses a binding to a Worker that isn't there.
  readonly chat?: Fetcher;
  readonly agent?: Fetcher;
}

const CHAT_ADDRESS = "/api/chatbot/ask";
const LIVE_ADDRESS = "/api/live";
const PAGE = /^[a-z0-9-]{1,40}$/u;
const MINUTE = /^\d{4}-\d\d-\d\dT\d\d:\d\dZ$/u;
const TITLE_LONGEST = 80;
const LIVE_SECONDS = 60; // the counters are asked at most once a minute, whoever is watching
const AGENT_ADDRESSES = "/api/agent/";
const NOT_FOUND = 404;
// What the page reads as "the chatbot can't be reached" (src/services/chatbot.ts).
const NO_ONE_BEHIND = 502;

async function passOn(to: Fetcher, request: Request): Promise<Response> {
  try {
    return await to.fetch(request);
  } catch {
    return new Response(null, { status: NO_ONE_BEHIND });
  }
}

// Where the page puts a typed question's light, and the help page's title in its language. None of
// it comes from what the visitor typed. The names are the chat's, as its answers have them.
const LIGHT_KEYS = ["page", "title", "lang", "at", "score", "refuse_below"] as const;
export type Light = Readonly<Record<(typeof LIGHT_KEYS)[number], string | number>>;

export interface Live {
  readonly day: string;
  readonly answered: number;
  readonly refunds: number;
  readonly stopped: number;
  readonly dollars: number;
  readonly lights: readonly Light[];
}

// What the two Workers send is checked here, at the edge: a count is a whole number, a light names
// one of the shop's pages and a minute, nothing else.
async function partOf(part: Fetcher | undefined, address: string): Promise<Record<string, unknown>> {
  if (!part) {
    return {};
  }
  try {
    const reply = await part.fetch(new Request(address));
    const read: unknown = reply.ok ? await reply.json() : {};
    return typeof read === "object" && read !== null ? (read as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

function count(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : 0;
}

function isShare(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1;
}

function lights(value: unknown): Light[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((light: unknown) => {
    const sent = (typeof light === "object" && light !== null ? light : {}) as Record<string, unknown>;
    const { page, title, lang, at, score } = sent;
    const fine =
      typeof page === "string" &&
      PAGE.test(page) &&
      (lang === "en" || lang === "ka") &&
      typeof at === "string" &&
      MINUTE.test(at) &&
      typeof title === "string" &&
      title.length > 0 &&
      title.length <= TITLE_LONGEST &&
      isShare(score) &&
      isShare(sent.refuse_below);
    return fine ? [Object.fromEntries(LIGHT_KEYS.map((key) => [key, sent[key]])) as Light] : [];
  });
}

export async function live(env: Env, now: Date = new Date()): Promise<Live> {
  const [chat, agent] = await Promise.all([
    // These host names reach no one from outside: the two answer `/api/live` only to them.
    partOf(env.chat, "https://kazbek-chat/api/live"),
    partOf(env.agent, "https://kazbek-agent/api/agent/live"),
  ]);
  const cents = Math.round((count(chat.dollars) + count(agent.dollars)) * 100) / 100;
  return {
    day: now.toISOString().slice(0, 10),
    answered: count(chat.answered) + count(agent.answered),
    refunds: count(agent.refunds),
    stopped: count(chat.stopped) + count(agent.stopped),
    dollars: cents,
    lights: lights(chat.lights),
  };
}

// Kept in memory for a minute: Cloudflare's cache does nothing on a workers.dev address.
let kept: { readonly until: number; readonly body: string } | undefined;

async function liveReply(env: Env, now: number = Date.now()): Promise<Response> {
  if (!kept || kept.until <= now) {
    kept = { until: now + LIVE_SECONDS * 1000, body: JSON.stringify(await live(env, new Date(now))) };
  }
  return new Response(kept.body, {
    headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${LIVE_SECONDS}` },
  });
}

export function handle(request: Request, env: Env): Promise<Response> {
  const { pathname } = new URL(request.url);
  if (pathname === LIVE_ADDRESS && request.method === "GET") {
    return liveReply(env);
  }
  if (pathname === CHAT_ADDRESS) {
    return env.chat ? passOn(env.chat, request) : Promise.resolve(new Response(null, { status: NO_ONE_BEHIND }));
  }
  if (pathname.startsWith(AGENT_ADDRESSES) && env.agent) {
    return passOn(env.agent, request);
  }
  // Without an order agent the page leaves the refund out.
  if (pathname.startsWith("/api/")) {
    return Promise.resolve(new Response(null, { status: NOT_FOUND }));
  }
  return env.assets.fetch(request);
}

export default { fetch: handle };
