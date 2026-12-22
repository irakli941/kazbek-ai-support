// Asks the chatbot, and checks what it says before the page uses it. The page reaches it under
// its own address; the dev server, and later the host, pass the request on (ADR 0008).

import type { FoundPassage, Lang, ModelUse, Told } from "../core/answer";
import { count, fields, maybeCount, oneOf, text } from "./json";

const ADDRESS = "/api/chatbot/ask";
const TOO_MANY = 429;
const NOT_AMONG_THE_FOUND = 422;
const NOT_THERE = 503;
// What an address in between answers when the chatbot behind it is stopped or silent.
const NO_ONE_BEHIND = [502, 504];
// The chatbot tries its models one after another; past this it will not answer any more.
const PATIENCE_MS = 60_000;

export type Asked =
  | { readonly kind: "told"; readonly told: Told }
  // The demo's limit is reached; it opens again in this many seconds.
  | { readonly kind: "limit"; readonly seconds: number }
  | { readonly kind: "no-model" }
  // The passage to leave out is no longer found for this question.
  | { readonly kind: "gone" }
  | { readonly kind: "unreachable" }
  // No reply came in time.
  | { readonly kind: "late" }
  | { readonly kind: "broken"; readonly why: string };

const LANGS: readonly Lang[] = ["en", "ka"];

function passage(value: unknown): FoundPassage {
  const from = fields(value, "A passage");
  return {
    id: text(from, "id"),
    title: text(from, "title"),
    text: text(from, "text"),
    lang: oneOf(from, "lang", LANGS),
    score: count(from, "score"),
    byKeywords: maybeCount(from, "by_keywords"),
    byMeaning: maybeCount(from, "by_meaning"),
    cited: maybeCount(from, "cited"),
  };
}

function model(value: unknown): ModelUse | undefined {
  if (value === null || value === undefined) {
    return;
  }
  const from = fields(value, '"model"');
  return {
    name: text(from, "name"),
    seconds: count(from, "seconds"),
    tokensRead: count(from, "tokens_read"),
    tokensWritten: count(from, "tokens_written"),
    dollars: maybeCount(from, "dollars"),
  };
}

export function parseTold(value: unknown): Told {
  const from = fields(value, "The chatbot's reply");
  const { passages, model: used } = from;
  if (!Array.isArray(passages)) {
    throw new TypeError('"passages" should be a list.');
  }
  return {
    kind: oneOf(from, "kind", ["answer", "unknown"]),
    text: text(from, "text"),
    lang: oneOf(from, "lang", LANGS),
    searched: text(from, "searched"),
    how: oneOf(from, "how", ["typed", "georgian", "reworded"]),
    passages: passages.map(passage),
    refuseBelow: count(from, "refuse_below"),
    model: model(used),
    seconds: count(from, "seconds"),
  };
}

// The chatbot gives a reason with its own failures. A host answering for a stopped one doesn't.
async function saysWhy(reply: Response): Promise<boolean> {
  try {
    return typeof fields(await reply.json(), "The reply").detail === "string";
  } catch {
    return false;
  }
}

async function read(reply: Response): Promise<Asked> {
  if (reply.status === TOO_MANY) {
    return { kind: "limit", seconds: Number(reply.headers.get("Retry-After")) || 60 };
  }
  if (reply.status === NOT_AMONG_THE_FOUND) {
    return { kind: "gone" };
  }
  if (NO_ONE_BEHIND.includes(reply.status)) {
    return { kind: "unreachable" };
  }
  if (reply.status === NOT_THERE) {
    return { kind: (await saysWhy(reply)) ? "no-model" : "unreachable" };
  }
  if (!reply.ok) {
    return { kind: "broken", why: `The chatbot answered ${reply.status}.` };
  }
  try {
    return { kind: "told", told: parseTold(await reply.json()) };
  } catch (error) {
    return { kind: "broken", why: error instanceof Error ? error.message : "The reply could not be read." };
  }
}

export interface Question {
  readonly question: string;
  // One of the passages found for this question, to see the answer without it.
  readonly without?: string;
}

// Until the chatbot is on the free host, the public page answers its ready questions with replies
// the real chatbot gave on 21 Dec 2026, saved in public/saved/answers.json.
let answering: typeof fetch = (...asked) => fetch(...asked);

// Fetched on the first question, so the mountain never waits for it. If it doesn't arrive, the card
// says the chatbot can't be reached, and the next question fetches it again.
async function loadSaved(): Promise<Readonly<Record<string, unknown>>> {
  const reply = await fetch(`${import.meta.env.BASE_URL}saved/answers.json`);
  if (!reply.ok) {
    throw new TypeError(`The saved answers did not arrive (${reply.status}).`);
  }
  return fields(await reply.json(), "The saved answers");
}

let saved: Promise<Readonly<Record<string, unknown>>> | undefined;

async function savedAnswer(question: string): Promise<unknown> {
  saved ??= loadSaved();
  try {
    return (await saved)[question];
  } catch (error) {
    saved = undefined;
    throw error;
  }
}

// For Replay: the saved answer to a question, or nothing when it isn't there or doesn't arrive.
export async function savedTold(question: string): Promise<Told | undefined> {
  const found = await savedAnswer(question).catch(() => undefined);
  return found === undefined ? undefined : parseTold(found);
}

// The saved answer when there is one. Any other question goes to the chatbot when `orLive`, and
// is answered "not saved" when not.
export function answerFromSaved(orLive: boolean): void {
  const live = answering;
  answering = async (address, init) => {
    const { question, without } = JSON.parse(String(init?.body)) as Question;
    const found = without === undefined ? await savedAnswer(question) : undefined;
    if (found === undefined && orLive) {
      return live(address, init);
    }
    const [body, status] =
      found === undefined ? [{ detail: "No answer was saved for this question." }, NOT_THERE] : [found, 200];
    // Not Response.json: Safari before 17 lacks it.
    return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
  };
}

export async function ask(asked: Question, send: typeof fetch = answering): Promise<Asked> {
  let reply: Response;
  try {
    reply = await send(ADDRESS, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(asked),
      signal: AbortSignal.timeout(PATIENCE_MS),
    });
  } catch (error) {
    return { kind: error instanceof DOMException && error.name === "TimeoutError" ? "late" : "unreachable" };
  }
  return read(reply);
}
