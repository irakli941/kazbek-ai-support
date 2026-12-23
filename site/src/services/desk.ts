// The order agent, reached under the page's own address like the chatbot (ADR 0008). A visit is
// one visitor's own copy of the shop; its number goes in a header, which no link or form can set.

import type { Lang } from "../core/answer";
import type { Chat, Refund, Said } from "../core/desk";
import { DeskError } from "./desk-error";
import { count, type Fields, fields, oneOf, text } from "./json";

const ADDRESS = "/api/agent";
// A made-up customer in store/customers.json whose backpack isn't sent yet.
const GUEST = "C-101";
const PATIENCE_MS = 20_000;
const GONE = [404, 410];
const NO_ONE_BEHIND = [502, 503, 504];
const DONE_ALREADY = 409;
const TOO_MANY = 429;

function list<T>(from: Fields, key: string, each: (value: unknown) => T): T[] {
  const value = from[key];
  if (!Array.isArray(value)) {
    throw new TypeError(`"${key}" should be a list.`);
  }
  return value.map(each);
}

function refund(value: unknown): Refund {
  const from = fields(value, "A refund");
  return {
    id: count(from, "id"),
    order: text(from, "order"),
    amount: text(from, "amount"),
    why: text(from, "why").startsWith("return") ? "returned" : "cancelled",
    status: oneOf(from, "status", ["waiting", "paid", "declined"]),
  };
}

function said(value: unknown): Said {
  const from = fields(value, "A line of the chat");
  return { who: oneOf(from, "who", ["customer", "agent", "shop"]), text: text(from, "text") };
}

export function parseChat(value: unknown): Chat {
  const from = fields(value, "The agent's reply");
  const { waiting } = from;
  return {
    state: oneOf(from, "state", ["ready", "working", "failed"]),
    question: waiting === null ? undefined : text(from, "waiting"),
    said: list(from, "said", said),
    refunds: list(from, "refunds", refund),
  };
}

function read<T>(parse: (value: unknown) => T, value: unknown): T {
  try {
    return parse(value);
  } catch (error) {
    throw new DeskError({ kind: "broken", why: error instanceof Error ? error.message : "" }, { cause: error });
  }
}

const sleep = (ms: number): Promise<void> => new Promise((done) => setTimeout(done, ms));

export class Desk {
  readonly #send: typeof fetch;
  readonly #wait: (ms: number) => Promise<void>;
  #visit: string | undefined;
  #talk: string | undefined;

  constructor(send: typeof fetch = (...asked) => fetch(...asked), wait: (ms: number) => Promise<void> = sleep) {
    this.#send = send;
    this.#wait = wait;
  }

  // Whether an order agent is behind this page at all.
  readonly isThere = async (): Promise<boolean> => {
    const reply = await this.#send(`${ADDRESS}/people`, { signal: AbortSignal.timeout(PATIENCE_MS) }).catch(
      () => undefined,
    );
    // Too many requests from this address: the agent is there all the same.
    if (reply?.status === TOO_MANY) {
      return true;
    }
    return reply?.ok === true && (reply.headers.get("content-type") ?? "").includes("json");
  };

  readonly look = async (lang: Lang): Promise<Chat> =>
    read(parseChat, await this.#see(`/chats/${await this.#chat(lang)}?lang=${lang}`));

  // Looking uses up nothing, so its only limit is the one on requests a minute. The agent works on
  // meanwhile: wait and look again.
  readonly #see = async (path: string): Promise<unknown> => {
    try {
      return await this.#ask(path);
    } catch (error) {
      if (!(error instanceof DeskError && error.trouble.kind === "limit")) {
        throw error;
      }
      await this.#wait(error.trouble.seconds * 1000);
      return this.#see(path);
    }
  };

  // Whether the agent took it. While it still answers the message before, it doesn't.
  readonly say = async (words: string, lang: Lang): Promise<boolean> =>
    (await this.#ask(`/chats/${await this.#chat(lang)}/messages`, { text: words })) !== DONE_ALREADY;

  readonly confirm = async (agree: boolean, lang: Lang): Promise<void> => {
    await this.#ask(`/chats/${await this.#chat(lang)}/confirm`, { agree });
  };

  readonly again = async (lang: Lang): Promise<void> => {
    await this.#ask(`/chats/${await this.#chat(lang)}/again`, {});
  };

  readonly decide = async (id: number, approve: boolean): Promise<void> => {
    await this.#ask(`/refunds/${id}`, { approve });
  };

  readonly forget = (): void => {
    this.#visit = undefined;
    this.#talk = undefined;
  };

  readonly #chat = async (lang: Lang): Promise<string> => {
    const name = (from: string) => (value: unknown) => text(fields(value, "The reply"), from);
    // Kept as soon as it is there: a second try would use up another of the visitor's few visits.
    this.#visit ??= read(name("visit"), await this.#ask("/visits", {}));
    this.#talk ??= read(name("chat"), await this.#ask("/chats", { customer: GUEST, lang }));
    return this.#talk;
  };

  readonly #ask = async (path: string, body?: object): Promise<unknown> => {
    let reply: Response;
    try {
      reply = await this.#send(ADDRESS + path, {
        method: body ? "POST" : "GET",
        headers: { "X-Visit": this.#visit ?? "new", ...(body ? { "Content-Type": "application/json" } : {}) },
        ...(body ? { body: JSON.stringify(body) } : {}),
        signal: AbortSignal.timeout(PATIENCE_MS),
      });
    } catch (error) {
      throw new DeskError({ kind: "unreachable" }, { cause: error });
    }
    // Another tab or a second press did it first. The next look shows what is true now.
    if (reply.status === DONE_ALREADY) {
      return DONE_ALREADY;
    }
    if (NO_ONE_BEHIND.includes(reply.status)) {
      throw new DeskError({ kind: "unreachable" });
    }
    if (reply.status === TOO_MANY) {
      throw new DeskError({ kind: "limit", seconds: Number(reply.headers.get("Retry-After")) || 60 });
    }
    if (GONE.includes(reply.status)) {
      throw new DeskError({ kind: "ended" });
    }
    if (!reply.ok) {
      throw new DeskError({ kind: "broken", why: `The agent answered ${reply.status}.` });
    }
    return reply.json().catch(() => undefined);
  };
}
