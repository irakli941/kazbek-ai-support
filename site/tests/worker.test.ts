import { describe, expect, it } from "vitest";
import { type Env, type Fetcher, handle, live, visitorOf } from "../worker";

function answering(name: string): { fetch: (request: Request) => Promise<Response> } {
  return { fetch: (request) => Promise.resolve(new Response(`${name} ${new URL(request.url).pathname}`)) };
}

const ENV: Env = { assets: answering("page"), chat: answering("chat") };
const SITE = "https://kazbek.example";
const OWNER_COOKIE = /^__Host-owner=p{43}; Path=\/;.*Secure; HttpOnly; SameSite=Strict$/u;

async function reply(path: string, env: Env = ENV, length = "2"): Promise<[number, string]> {
  const headers = { "content-length": length };
  const answer = await handle(new Request(SITE + path, { method: "POST", headers }), env);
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

  it("refuses a very long message to the agent, or one of no stated length, before it is read", async () => {
    const withAgent: Env = { ...ENV, agent: answering("agent") };
    expect((await reply("/api/agent/visits", withAgent, "8192"))[0]).toBe(200);
    expect((await reply("/api/agent/visits", withAgent, "8193"))[0]).toBe(413);
    expect((await reply("/api/agent/visits", withAgent, "many"))[0]).toBe(413);
    const unstated = new Request(`${SITE}/api/agent/visits`, { method: "POST" });
    expect((await handle(unstated, withAgent)).status).toBe(413);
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

describe("the owner's pass", () => {
  const Pass = "p".repeat(43); // not a secret
  const heard: Fetcher = {
    fetch: (request) => Promise.resolve(Response.json([new URL(request.url).hostname, request.headers.get("cookie")])),
  };
  const env: Env = { assets: answering("page"), chat: heard, agent: heard, ownerPass: Pass };

  async function heardBehind(headers: Record<string, string>, on: Env = env): Promise<unknown[]> {
    const paths = ["/api/chatbot/ask", "/api/agent/visits"];
    const asked = paths.map((path) =>
      handle(new Request(SITE + path, { method: "POST", headers: { "content-length": "2", ...headers } }), on),
    );
    return Promise.all((await Promise.all(asked)).map((answer) => answer.json()));
  }

  function post(pass: string, on: Env = env): Promise<Response> {
    const body = `pass=${pass}`;
    const headers = { "content-length": String(body.length), "content-type": "application/x-www-form-urlencoded" };
    return handle(new Request(`${SITE}/api/owner`, { method: "POST", body, headers }), on);
  }

  it("is told to the two behind, and the pass itself is not", async () => {
    const mine = { cookie: `other=1; __Host-owner=${Pass}` };
    expect(await heardBehind(mine)).toEqual([
      ["kazbek-owner", null],
      ["kazbek-owner", null],
    ]);
  });

  it("can't be claimed by a visitor", async () => {
    const nobody = [
      ["kazbek.example", null],
      ["kazbek.example", null],
    ];
    expect(await heardBehind({ host: "kazbek-owner", "x-forwarded-host": "kazbek-owner" })).toEqual(nobody);
    expect(
      await heardBehind({ host: "kazbek-owner", "x-forwarded-host": "kazbek-owner", cookie: `__Host-owner=${Pass}x` }),
    ).toEqual(nobody);
    const { ownerPass: _, ...without } = env;
    expect(await heardBehind({ cookie: "__Host-owner=" }, without)).toEqual(nobody);
    expect(await heardBehind({ cookie: "__Host-owner=" }, { ...env, ownerPass: "" })).toEqual(nobody);
  });

  it("is kept in a cookie no script can read, only when it is right", async () => {
    const answer = await post(Pass);
    expect([answer.status, answer.headers.get("location")]).toEqual([303, "/"]);
    expect(answer.headers.get("set-cookie")).toMatch(OWNER_COOKIE);
    const refused = await Promise.all([post("wrong"), post("p".repeat(300)), post("", { ...env, ownerPass: "" })]);
    for (const wrong of refused) {
      expect([wrong.status, wrong.headers.get("set-cookie")]).toEqual([403, null]);
    }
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
  const agent = says({ answered: 2, refunds: 1, stopped: 3, dollars: 0.0001 });

  it("adds both parts and keeps only lights that name a page, a language and a minute", async () => {
    const env: Env = { assets: answering("page"), chat, agent };
    expect(await live(env, new Date("2026-12-23T10:00:00Z"))).toEqual({
      day: "2026-12-23",
      answered: 7,
      refunds: 1,
      stopped: 4,
      dollars: 0.0141,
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

describe("the limit on requests", () => {
  const Pass = "p".repeat(43); // not a secret

  function limited(most: number): Env {
    const seen = new Map<string, number>();
    const limit = ({ key }: { readonly key: string }): Promise<{ success: boolean }> => {
      seen.set(key, (seen.get(key) ?? 0) + 1);
      return Promise.resolve({ success: (seen.get(key) ?? 0) <= most });
    };
    return { ...ENV, agent: answering("agent"), ownerPass: Pass, requests: { limit } };
  }

  async function ask(env: Env, path: string, address: string, cookie = ""): Promise<number> {
    const headers = { "cf-connecting-ip": address, cookie };
    return (await handle(new Request(SITE + path, { headers }), env)).status;
  }

  it("stops a visitor on every address, says when to come back, and nobody else", async () => {
    const env = limited(2);
    expect(await ask(env, "/api/agent/people", "192.0.2.1")).toBe(200);
    expect(await ask(env, "/api/nothing", "192.0.2.1")).toBe(404);
    const paths = ["/api/agent/people", "/api/live", "/api/chatbot/ask", "/api/owner", "/no-such-page"];
    expect(await Promise.all(paths.map((path) => ask(env, path, "192.0.2.1")))).toEqual(paths.map(() => 429));
    const refused = await handle(
      new Request(`${SITE}/api/agent/people`, { headers: { "cf-connecting-ip": "192.0.2.1" } }),
      env,
    );
    expect([refused.headers.get("Retry-After"), await refused.json()]).toEqual([
      "60",
      { detail: "demo limit reached" },
    ]);
    expect(await ask(env, "/api/agent/people", "192.0.2.2")).toBe(200);
  });

  it("does not hold for the owner, and a wrong pass is a visitor's", async () => {
    const env = limited(0);
    expect(await ask(env, "/api/agent/people", "192.0.2.1", `__Host-owner=${Pass}`)).toBe(200);
    expect(await ask(env, "/api/agent/people", "192.0.2.1", `__Host-owner=${"q".repeat(43)}`)).toBe(429);
  });

  it("lets requests through when the counter is down", async () => {
    const env: Env = { ...limited(0), requests: { limit: () => Promise.reject(new Error("down")) } };
    expect(await ask(env, "/api/agent/people", "192.0.2.1")).toBe(200);
  });

  it("counts a home once, however its address is written", () => {
    expect(visitorOf("192.0.2.1")).toBe("192.0.2.1");
    expect(visitorOf("::ffff:192.0.2.1")).toBe("192.0.2.1");
    for (const address of ["2001:db8:0:1::5", "2001:db8:0:1:9:8:7:6", "2001:0DB8:0000:0001::", "2001:db8:0:1::"]) {
      expect(visitorOf(address)).toBe("2001:db8:0:1");
    }
    expect(visitorOf("2001:db8::1")).toBe("2001:db8:0:0");
    expect(visitorOf("2001:db8:0:2::5")).not.toBe(visitorOf("2001:db8:0:1::5"));
  });
});
