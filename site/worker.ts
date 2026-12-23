// The site's own Worker (ADR 0016). It serves the page's files, hands the chat's questions to
// `kazbek-chat` and the order agent's requests to `kazbek-agent`. Neither has an address of its own
// (docs/specs/live-chat.md, docs/specs/live-agent.md). It also answers `/api/live`, the day's numbers
// and other visitors' lights, from both (docs/specs/live-numbers.md).

export interface Fetcher {
  readonly fetch: (request: Request) => Promise<Response>;
}

export interface Env {
  readonly assets: Fetcher;
  // Bound only once `kazbek-chat` is published: Cloudflare refuses a binding to a Worker that isn't there.
  readonly chat?: Fetcher;
  readonly agent?: Fetcher;
  // The owner's pass, a secret of this Worker (docs/specs/owner-pass.md). Without it nobody has one.
  readonly ownerPass?: string;
  // Cloudflare's own counter, set in wrangler.jsonc (docs/specs/request-limit.md).
  readonly requests?: RequestLimit;
}

export interface RequestLimit {
  readonly limit: (one: { readonly key: string }) => Promise<{ readonly success: boolean }>;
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

const OWNER_ADDRESS = "/api/owner";
const OWNER_HOST = "kazbek-owner";
const OWNER_COOKIE = "__Host-owner";
const SHORTEST_PASS = 32; // an empty or cut-off secret must not let everybody in
const PASS_FORM_LARGEST = 200;
const A_YEAR = 31_536_000;
const IPV6_GROUPS = 8;
const BEFORE_IPV4 = /^.*:/u; // of an IPv4 address written as an IPv6 one
const LEADING_ZEROS = /^0+(?=.)/u;
const AGENT_LARGEST = 8192; // bytes, as in agent/live/src/entry.py
const LIMIT_SECONDS = 60; // the limiter's own period, in wrangler.jsonc

async function isPass(sent: string | undefined, env: Env): Promise<boolean> {
  const pass = env.ownerPass ?? "";
  if (sent === undefined || pass.length < SHORTEST_PASS) {
    return false;
  }
  // Hashes are compared, so the time it takes tells nothing about the pass.
  const [one, two] = await Promise.all(
    [sent, pass].map(async (text) => {
      const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
      return new Uint8Array(hash).join();
    }),
  );
  return one === two;
}

function cookieOf(request: Request): string | undefined {
  const cookies = (request.headers.get("cookie") ?? "").split(";").map((cookie) => cookie.trim());
  return cookies.find((cookie) => cookie.startsWith(`${OWNER_COOKIE}=`))?.slice(OWNER_COOKIE.length + 1);
}

// The owner's browser posts the pass once, from a file on the owner's computer, and keeps it as a
// cookie no script can read. The pass is never in an address, where logs and history would keep it.
async function letOwnerIn(request: Request, env: Env): Promise<Response> {
  const length = Number(request.headers.get("content-length") ?? Number.NaN);
  const form = length <= PASS_FORM_LARGEST ? new URLSearchParams(await request.text()) : new URLSearchParams();
  const pass = form.get("pass") ?? undefined;
  if (pass === undefined || !(await isPass(pass, env))) {
    return new Response(null, { status: 403 });
  }
  const cookie = `${OWNER_COOKIE}=${pass}; Path=/; Max-Age=${A_YEAR}; Secure; HttpOnly; SameSite=Strict`;
  return new Response(null, {
    status: 303,
    headers: new Headers([
      ["location", "/"],
      ["set-cookie", cookie],
    ]),
  });
}

// The owner's requests go on under a host name of their own, which is how the two behind this Worker
// know them. A visitor can send any header, but the host name of a visitor's request is the site's.
// The cookie stays here: neither of them needs it.
async function passOn(to: Fetcher, request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  if (await isPass(cookieOf(request), env)) {
    url.hostname = OWNER_HOST;
  }
  const passed = new Request(url, request);
  passed.headers.delete("cookie");
  try {
    return await to.fetch(passed);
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
  // An answer costs hundredths of a cent. Whole cents would tell the page the day was free.
  const dollars = Number((count(chat.dollars) + count(agent.dollars)).toFixed(6));
  return {
    day: now.toISOString().slice(0, 10),
    answered: count(chat.answered) + count(agent.answered),
    refunds: count(agent.refunds),
    stopped: count(chat.stopped) + count(agent.stopped),
    dollars,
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

// Who counts as one visitor. A home has every IPv6 address behind its first 64 bits.
export function visitorOf(address: string): string {
  if (!address.includes(":") || address.includes(".")) {
    return address.replace(BEFORE_IPV4, "");
  }
  const [front = "", back] = address.toLowerCase().split("::");
  const groups = front ? front.split(":") : [];
  if (back !== undefined) {
    const after = back ? back.split(":") : [];
    groups.push(...new Array<string>(Math.max(0, IPV6_GROUPS - groups.length - after.length)).fill("0"), ...after);
  }
  return groups
    .slice(0, IPV6_GROUPS / 2)
    .map((group) => group.replace(LEADING_ZEROS, ""))
    .join(":");
}

// The day's dollars and the hourly limits guard what asks a model. This guards the rest, before any
// of it runs. If the counter itself is down the request goes on: those limits still hold.
async function tooMany(request: Request, env: Env): Promise<boolean> {
  if (!env.requests || (await isPass(cookieOf(request), env))) {
    return false;
  }
  try {
    const key = visitorOf(request.headers.get("cf-connecting-ip") ?? "");
    return !(await env.requests.limit({ key })).success;
  } catch {
    return false;
  }
}

export async function handle(request: Request, env: Env): Promise<Response> {
  const { pathname } = new URL(request.url);
  // An address with no file behind it starts this Worker too, so it counts as well.
  if (await tooMany(request, env)) {
    const headers = { "Retry-After": String(LIMIT_SECONDS), "Cache-Control": "no-store" };
    return Response.json({ detail: "demo limit reached" }, { status: 429, headers });
  }
  if (pathname === LIVE_ADDRESS && request.method === "GET") {
    return liveReply(env);
  }
  if (pathname === CHAT_ADDRESS) {
    return env.chat ? passOn(env.chat, request, env) : new Response(null, { status: NO_ONE_BEHIND });
  }
  if (pathname.startsWith(AGENT_ADDRESSES) && env.agent) {
    if (request.method === "POST" && !(Number(request.headers.get("content-length") ?? Number.NaN) <= AGENT_LARGEST)) {
      return new Response(null, { status: 413 }); // before anybody reads it
    }
    return passOn(env.agent, request, env);
  }
  if (pathname === OWNER_ADDRESS && request.method === "POST") {
    return letOwnerIn(request, env);
  }
  // Without an order agent the page leaves the refund out.
  if (pathname.startsWith("/api/")) {
    return new Response(null, { status: NOT_FOUND });
  }
  return env.assets.fetch(request);
}

export default { fetch: handle };
