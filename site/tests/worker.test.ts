import { describe, expect, it } from "vitest";
import { type Env, handle, live } from "../worker";

function answering(name: string): { fetch: (request: Request) => Promise<Response> } {
  return { fetch: (request) => Promise.resolve(new Response(`${name} ${new URL(request.url).pathname}`)) };
}

const ENV: Env = { assets: answering("page"), chat: answering("chat") };
const SITE = "https://kazbek.example";

async function reply(path: string, env: Env = ENV): Promise<[number, string]> {
  const answer = await handle(new Request(SITE + path, { method: "POST" }), env);
  return [answer.status, await answer.text()];
}

describe("the site's Worker", () => {
  it("hands the chat's questions to the chat, unchanged", async () => {
    expect(await reply("/api/chatbot/ask")).toEqual([200, "chat /api/chatbot/ask"]);
  });

  it("serves everything else from the page's files", async () => {
    expect(await reply("/")).toEqual([200, "page /"]);
    expect(await reply("/assets/main.js")).toEqual([200, "page /assets/main.js"]);
  });

  it("hands the order agent's requests to the agent, unchanged", async () => {
    const withAgent: Env = { ...ENV, agent: answering("agent") };
    expect(await reply("/api/agent/chats/a1/messages", withAgent)).toEqual([200, "agent /api/agent/chats/a1/messages"]);
    expect((await reply("/api/agentx", withAgent))[0]).toBe(404);
    const gone: Env = { ...ENV, agent: { fetch: () => Promise.reject(new Error("no such Worker")) } };
    expect((await reply("/api/agent/people", gone))[0]).toBe(502);
  });

  it("has no order agent until it is bound, and no other address under /api/", async () => {
    expect((await reply("/api/agent/visits"))[0]).toBe(404);
    expect((await reply("/api/chatbot/other"))[0]).toBe(404);
  });

  it("says the chat can't be reached when it isn't there", async () => {
    const gone: Env = { ...ENV, chat: { fetch: () => Promise.reject(new Error("no such Worker")) } };
    expect((await reply("/api/chatbot/ask", gone))[0]).toBe(502);
    expect((await reply("/api/chatbot/ask", { assets: ENV.assets }))[0]).toBe(502);
  });
});

// The chat's own names, as it sends them.
function light(page: string, title: string, lang: string, score: number): unknown {
  return JSON.parse(
    JSON.stringify({ page, title, lang, at: "2026-12-23T09:41Z", score }).replace("}", ',"refuse_below":0.4}'),
  );
}

describe("the day's numbers", () => {
  function says(body: unknown): { fetch: (request: Request) => Promise<Response> } {
    return { fetch: () => Promise.resolve(Response.json(body)) };
  }

  const chat = says({
    answered: 5,
    stopped: 1,
    dollars: 0.014,
    lights: [
      light("returns", "დაბრუნება", "ka", 0.93),
      light("returns", "Returns", "en", 3),
      { page: "<b>hi</b>", lang: "en", at: "2026-12-23T09:42Z" },
      { page: "ship", lang: "fr", at: "2026-12-23T09:43Z" },
      { page: "ship", lang: "en", at: "yesterday", text: "my words" },
    ],
  });
  const agent = says({ answered: 2, refunds: 1, stopped: 3, dollars: 0.005 });

  it("adds both parts and keeps only lights that name a page, a language and a minute", async () => {
    const env: Env = { assets: answering("page"), chat, agent };
    expect(await live(env, new Date("2026-12-23T10:00:00Z"))).toEqual({
      day: "2026-12-23",
      answered: 7,
      refunds: 1,
      stopped: 4,
      dollars: 0.02,
      lights: [light("returns", "დაბრუნება", "ka", 0.93)],
    });
  });

  it("counts a part that isn't there, or sends nonsense, as zero", async () => {
    const broken: Env = { assets: answering("page"), chat: says({ answered: "lots", stopped: -2, lights: "x" }) };
    expect(await live(broken, new Date("2026-12-23T10:00:00Z"))).toEqual({
      day: "2026-12-23",
      answered: 0,
      refunds: 0,
      stopped: 0,
      dollars: 0,
      lights: [],
    });
    const gone: Env = { assets: answering("page"), agent: { fetch: () => Promise.reject(new Error("no")) } };
    expect((await live(gone)).answered).toBe(0);
  });

  it("is answered at /api/live, for reading only", async () => {
    const env: Env = { assets: answering("page"), chat, agent };
    const got = await handle(new Request(`${SITE}/api/live`), env);
    expect(got.headers.get("Cache-Control")).toBe("public, max-age=60");
    expect(((await got.json()) as { answered: number }).answered).toBe(7);
    expect((await handle(new Request(`${SITE}/api/live`, { method: "POST" }), env)).status).toBe(404);
    let asked = 0;
    const counting: Env = {
      assets: answering("page"),
      chat: { fetch: () => Promise.resolve(Response.json({ answered: ++asked })) },
    };
    await handle(new Request(`${SITE}/api/live`), counting);
    expect(asked).toBe(0); // the minute-old reply is still kept
  });
});
