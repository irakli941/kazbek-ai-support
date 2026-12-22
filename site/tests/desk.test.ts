import { describe, expect, it } from "vitest";
import {
  type Chat,
  deskScreen,
  type Errand,
  NO_ERRAND,
  news,
  paperFor,
  settled,
  unsent,
  waitingRefund,
} from "../src/core/desk";
import { DESK_WORDS } from "../src/core/desk-words";
import { share, signs } from "../src/core/swipe";
import { Desk, parseChat } from "../src/services/desk";
import { DeskError } from "../src/services/desk-error";
import { seeded } from "./random";

const EN = DESK_WORDS.en;
const HEARD: Chat = {
  state: "ready",
  question: undefined,
  said: [{ who: "agent", text: "It is on its way." }],
  refunds: [],
};

function errand(chat: Partial<Chat>, more: Partial<Errand> = {}): Errand {
  return { ...NO_ERRAND, chat: { ...HEARD, ...chat }, ...more };
}

describe("a swipe", () => {
  it("signs near the end of the track, and on a flick", () => {
    expect(signs({ at: 260, length: 300, speed: 0 })).toBe(true);
    expect(signs({ at: 120, length: 300, speed: 1.2 })).toBe(true);
  });

  it("doesn't sign when let go half-way, on a nudge, or while pulled back", () => {
    expect(signs({ at: 150, length: 300, speed: 0 })).toBe(false);
    expect(signs({ at: 10, length: 300, speed: 3 })).toBe(false);
    expect(signs({ at: 280, length: 300, speed: -0.8 })).toBe(false);
  });

  it("never pays from the first third of the track, however fast", () => {
    const random = seeded(7);
    for (let turn = 0; turn < 500; turn++) {
      const length = 100 + random() * 300;
      expect(signs({ at: random() * 0.29 * length, length, speed: random() * 20 - 5 })).toBe(false);
    }
  });

  it("stays on the track", () => {
    expect(share({ at: -20, length: 300 })).toBe(0);
    expect(share({ at: 900, length: 300 })).toBe(1);
    expect(share({ at: 10, length: 0 })).toBe(0);
  });
});

describe("the order card", () => {
  it("offers what else to ask once the agent answered and nothing waits", () => {
    expect(deskScreen(errand({}), EN).offers).toEqual(EN.offers);
    expect(deskScreen(errand({ said: [] }), EN).offers).toEqual([]);
    expect(deskScreen(errand({ state: "working" }), EN).offers).toEqual([]);
    expect(deskScreen(errand({ question: "Cancel order NO-1004?" }), EN).offers).toEqual([]);
    expect(deskScreen(errand({}, { sending: true }), EN).offers).toEqual([]);
  });

  it("shows the agent's question only when it is the customer's turn", () => {
    expect(deskScreen(errand({ question: "Cancel?" }), EN).question).toBe("Cancel?");
    expect(deskScreen(errand({ question: "Cancel?", state: "working" }), EN).question).toBeUndefined();
  });

  it("says what went wrong and how to go on", () => {
    expect(deskScreen(errand({ state: "failed" }), EN)).toMatchObject({ says: EN.failed, retry: "again" });
    expect(deskScreen(errand({}, { trouble: { kind: "unreachable" } }), EN).retry).toBe("look");
    expect(deskScreen(errand({}, { trouble: { kind: "ended" } }), EN).retry).toBe("restart");
  });

  it("tells a listener only what is new", () => {
    const said = [{ who: "agent", text: "It waits in Tbilisi." }] as const;
    expect(news(errand({ said }), EN)).toBe("It waits in Tbilisi.");
    expect(news(errand({ said, state: "working" }), EN)).toBe(EN.working);
    expect(news(errand({ said, question: "Cancel?" }), EN)).toBe("Cancel?");
  });

  it("offers nothing that was already said", () => {
    const [first = "", ...rest] = EN.offers;
    expect(deskScreen(errand({ said: [{ who: "customer", text: first }] }), EN).offers).toEqual(rest);
  });

  it("says the light's words only to an agent that has heard nothing", () => {
    expect(unsent({ ...HEARD, said: [] })).toBe(true);
    expect(unsent({ ...HEARD, said: [], state: "working" })).toBe(false);
    expect(unsent(HEARD)).toBe(false);
  });

  it("brings the receipt while the refund waits, and is settled once it is signed or declined", () => {
    const refund = { id: 1, order: "NO-1004", amount: "$159", why: "cancelled", status: "waiting" } as const;
    const waiting = errand({ refunds: [refund] });
    expect(waitingRefund(waiting)).toEqual(refund);
    expect(settled(waiting)).toBe(false);
    expect(news(waiting, EN)).toContain("$159");
    for (const status of ["paid", "declined"] as const) {
      const decided = errand({ refunds: [{ ...refund, status }] });
      expect(waitingRefund(decided)).toBeUndefined();
      expect(settled(decided)).toBe(true);
      expect(deskScreen(decided, EN).rows[0]?.status).toBe(EN.refund[status]);
    }
  });
});

function replies(answers: Readonly<Record<string, () => Response>>): { desk: Desk; asked: Request[] } {
  const asked: Request[] = [];
  const desk = new Desk((path, options) => {
    const request = new Request(`http://site${path}`, options);
    asked.push(request);
    const answer = answers[new URL(request.url).pathname.replace("/api/agent", "")];
    return answer ? Promise.resolve(answer()) : Promise.reject(new TypeError("no network"));
  });
  return { desk, asked };
}

const VISIT = {
  "/visits": () => Response.json({ visit: "v".repeat(22) }),
  "/chats": () => Response.json({ chat: "c1" }),
};

describe("the order agent's client", () => {
  it("starts one visit for a made-up customer with an order", async () => {
    const { desk, asked } = replies({ ...VISIT, "/chats/c1/messages": () => new Response(null, { status: 202 }) });
    await desk.say("Cancel it", "en");
    await desk.say("And the boots", "en");
    expect(asked.map((request) => new URL(request.url).pathname)).toEqual([
      "/api/agent/visits",
      "/api/agent/chats",
      "/api/agent/chats/c1/messages",
      "/api/agent/chats/c1/messages",
    ]);
    expect(await asked[1]?.json()).toMatchObject({ customer: "C-101" });
    expect(asked[2]?.headers.get("X-Visit")).toBe("v".repeat(22));
  });

  it("knows whether there is an agent behind the page", async () => {
    const there = (answer: () => Response): Promise<boolean> => replies({ "/people": answer }).desk.isThere();
    expect(await there(() => Response.json([]))).toBe(true);
    expect(await there(() => new Response("", { status: 502 }))).toBe(false);
    // A site without the agent may answer every address with its own page.
    expect(await there(() => new Response("<html>", { headers: { "Content-Type": "text/html" } }))).toBe(false);
    expect(await replies({}).desk.isThere()).toBe(false);
  });

  it("tells a stopped agent, an ended visit and a broken reply apart", async () => {
    const trouble = (answer?: () => Response): Promise<unknown> => {
      const { desk } = replies({ ...VISIT, ...(answer ? { "/chats/c1": answer } : {}) });
      return desk.look("en").catch((error: unknown) => (error instanceof DeskError ? error.trouble.kind : error));
    };
    expect(await trouble()).toBe("unreachable");
    expect(await trouble(() => new Response("", { status: 502 }))).toBe("unreachable");
    expect(await trouble(() => new Response("{}", { status: 410 }))).toBe("ended");
    expect(await trouble(() => Response.json({ state: "asleep" }))).toBe("broken");
  });

  it("takes an answer that was given already for done", async () => {
    const { desk } = replies({ ...VISIT, "/refunds/1": () => new Response("{}", { status: 409 }) });
    await expect(desk.decide(1, true)).resolves.toBeUndefined();
  });

  it("says when the agent was too busy to take a message", async () => {
    const answers = [409, 202];
    const { desk } = replies({
      ...VISIT,
      "/chats/c1/messages": () => new Response("null", { status: answers.shift() ?? 500 }),
    });
    expect(await desk.say("Cancel it", "en")).toBe(false);
    expect(await desk.say("Cancel it", "en")).toBe(true);
  });

  it("reads the agent's own account of the chat", () => {
    const chat = parseChat(
      JSON.parse(`{
        "state": "ready", "waiting": "Cancel order NO-1004?", "said": [{"who": "agent", "text": "Hello"}],
        "refunds": [{"id": 1, "order": "NO-1004", "amount": "$159", "why": "order cancelled", "status": "waiting"}]
      }`),
    );
    expect(chat.question).toBe("Cancel order NO-1004?");
    expect(chat.refunds[0]).toMatchObject({ status: "waiting", why: "cancelled" });
  });
});

describe("the demo's limit at the order agent", () => {
  it("tells the demo's limit, with when it opens again, in both languages", async () => {
    const limited = () =>
      new Response('{"detail":"demo limit reached"}', { status: 429, headers: { "Retry-After": "300" } });
    const { desk } = replies({ ...VISIT, "/chats/c1": limited });
    const trouble = await desk
      .look("en")
      .catch((error: unknown) => (error instanceof DeskError ? error.trouble : error));
    expect(trouble).toEqual({ kind: "limit", seconds: 300 });
    expect(deskScreen(errand({}, { trouble: { kind: "limit", seconds: 300 } }), EN).says).toContain("5 minutes");
    expect(deskScreen(errand({}, { trouble: { kind: "limit", seconds: 300 } }), DESK_WORDS.ka).says).toContain(
      "5 წუთში",
    );
  });
});

describe("the paper to sign", () => {
  const Refund = { id: 1, order: "NO-1004", amount: "420 GEL", why: "cancelled", status: "waiting" } as const;
  const waiting = { refunds: [Refund] };

  it("lies there while a refund waits, also while the signature is on its way", () => {
    expect(paperFor(errand(waiting), false)).toEqual(Refund);
    expect(paperFor(errand(waiting, { sending: true }), true)).toEqual(Refund);
    expect(paperFor(errand({}), false)).toBeUndefined();
  });

  it("gives way to what went wrong, and comes back only when the agent has answered", () => {
    const trouble = { kind: "unreachable" } as const;
    expect(paperFor(errand(waiting, { trouble }), true)).toBeUndefined();
    expect(paperFor(errand(waiting, { sending: true }), false)).toBeUndefined();
    expect(paperFor(errand(waiting), false)).toEqual(Refund);
  });
});
