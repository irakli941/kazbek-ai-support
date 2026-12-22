import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { ask, parseTold } from "../src/services/chatbot";

// Replies of the real chatbot, saved on 21 Dec 2026 with Gemma 4 26B on Cloudflare.
const FOLDER = new URL("replies/", import.meta.url);

function saved(name: string): unknown {
  return JSON.parse(readFileSync(new URL(`${name}.json`, FOLDER), "utf8"));
}

function changed(name: string, change: (reply: Record<string, unknown>) => void): unknown {
  const reply = saved(name) as Record<string, unknown>;
  change(reply);
  return reply;
}

function replying(status: number, body: unknown, headers: Record<string, string> = {}): typeof fetch {
  return () => Promise.resolve(Response.json(body, { status, headers }));
}

describe("the chatbot's real replies", () => {
  it("are all read without complaint", () => {
    const names = readdirSync(FOLDER).map((file) => file.replace(".json", ""));
    expect(names.length).toBeGreaterThanOrEqual(4);
    for (const name of names) {
      const told = parseTold(saved(name));
      expect(told.passages.length).toBe(5);
      expect(told.refuseBelow).toBeGreaterThan(0);
    }
  });

  it("an answer names its cited passages and its model", () => {
    const told = parseTold(saved("returns-en"));
    expect(told.kind).toBe("answer");
    expect(told.passages[0]?.id).toBe("returns#window");
    expect(told.passages[0]?.cited).toBe(1);
    expect(told.model?.tokensRead).toBeGreaterThan(0);
  });

  it('an "I don\'t know" has no model, because none was asked', () => {
    const told = parseTold(saved("unknown-en"));
    expect(told.kind).toBe("unknown");
    expect(told.model).toBeUndefined();
    expect(told.passages.every((passage) => passage.cited === undefined)).toBe(true);
  });

  it("Georgian in Latin letters says how it was read", () => {
    const told = parseTold(saved("tent-latin"));
    expect(told.how).toBe("georgian");
    expect(told.lang).toBe("ka");
  });
});

describe("a reply that is not what the chatbot promises", () => {
  it.each([
    ["not an object", [], "should be an object"],
    [
      "an unheard-of kind",
      changed("returns-en", (reply) => Object.assign(reply, { kind: "maybe" })),
      '"kind" should be one of',
    ],
    ["no text", changed("returns-en", (reply) => Object.assign(reply, { text: 5 })), '"text" should be text'],
    [
      "passages that are no list",
      changed("returns-en", (reply) => Object.assign(reply, { passages: "x" })),
      '"passages" should be a list',
    ],
    [
      "a score that is no number",
      changed("returns-en", (reply) => Object.assign(reply, { passages: [{ id: "a" }] })),
      "should be",
    ],
    [
      "tokens below zero",
      changed("returns-en", (reply) =>
        Object.assign(reply, { model: JSON.parse('{"name":"m","seconds":1,"tokens_read":-1,"tokens_written":1}') }),
      ),
      '"tokens_read" should be a number',
    ],
  ])("is refused with a reason: %s", (_name, value, reason) => {
    expect(() => parseTold(value)).toThrow(reason);
  });
});

describe("asking", () => {
  it("sends the question, and the passage to leave out, to the page's own address", async () => {
    const sent: { address: unknown; body: unknown }[] = [];
    const send: typeof fetch = (address, options) => {
      sent.push({ address, body: JSON.parse(String(options?.body)) });
      return Promise.resolve(Response.json(saved("returns-en")));
    };
    const asked = await ask({ question: "How long?", without: "returns#window" }, send);
    expect(asked.kind).toBe("told");
    expect(sent).toEqual([{ address: "/api/chatbot/ask", body: { question: "How long?", without: "returns#window" } }]);
  });

  it("says when the demo's limit opens again", async () => {
    const asked = await ask(
      { question: "q" },
      replying(429, { detail: "demo limit reached" }, { "Retry-After": "840" }),
    );
    expect(asked).toEqual({ kind: "limit", seconds: 840 });
  });

  it("tells apart: no model answered, the passage is gone, the chatbot can't be reached", async () => {
    expect(await ask({ question: "q" }, replying(503, { detail: "no model answered" }))).toEqual({ kind: "no-model" });
    expect(await ask({ question: "q" }, replying(422, { detail: "x" }))).toEqual({ kind: "gone" });
    const down: typeof fetch = () => Promise.reject(new TypeError("Failed to fetch"));
    expect(await ask({ question: "q" }, down)).toEqual({ kind: "unreachable" });
  });

  it("says it can't reach the chatbot when the address in between answers for a stopped one", async () => {
    // The page asks through its own address, so a stopped chatbot comes back as a status.
    const gateway = (): Promise<Response> => Promise.resolve(new Response("", { status: 502 }));
    expect(await ask({ question: "q" }, gateway)).toEqual({ kind: "unreachable" });
    const timedOut = (): Promise<Response> => Promise.resolve(new Response("", { status: 504 }));
    expect(await ask({ question: "q" }, timedOut)).toEqual({ kind: "unreachable" });
    const hostDown = (): Promise<Response> => Promise.resolve(new Response("Service Unavailable", { status: 503 }));
    expect(await ask({ question: "q" }, hostDown)).toEqual({ kind: "unreachable" });
  });

  it("gives up on a question that gets no reply, and says so", async () => {
    let signal: AbortSignal | null | undefined;
    const never: typeof fetch = (_address, init) => {
      signal = init?.signal;
      return Promise.reject(new DOMException("The operation timed out.", "TimeoutError"));
    };
    expect(await ask({ question: "q" }, never)).toEqual({ kind: "late" });
    expect(signal).toBeInstanceOf(AbortSignal);
  });

  it("calls a reply it can't read broken, with the reason, and never half an answer", async () => {
    const asked = await ask({ question: "q" }, replying(200, { kind: "answer" }));
    expect(asked).toEqual({ kind: "broken", why: '"passages" should be a list.' });
    expect(await ask({ question: "q" }, replying(500, {}))).toEqual({
      kind: "broken",
      why: "The chatbot answered 500.",
    });
  });
});
