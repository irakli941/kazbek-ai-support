import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PUBLIC, switchesFor, underFor } from "../src/core/switches";
import { WORDS } from "../src/core/words";

const TOLD = JSON.parse(readFileSync(new URL("replies/returns-en.json", import.meta.url), "utf8")) as Record<
  string,
  unknown
>;
const SAVED_QUESTION = "Can I return boots I wore once?";

// The page's own fetch: the saved answers, and a chatbot that answers anything with the same reply.
function serve(): string[] {
  const asked: string[] = [];
  vi.stubGlobal("fetch", (address: string) => {
    asked.push(address);
    const body = address.endsWith("answers.json") ? { [SAVED_QUESTION]: TOLD } : TOLD;
    return Promise.resolve(Response.json(body));
  });
  return asked;
}

async function chatbot(orLive: boolean): Promise<typeof import("../src/services/chatbot")> {
  vi.resetModules();
  const module = await import("../src/services/chatbot");
  module.answerFromSaved(orLive);
  return module;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("what the public page does live", () => {
  it("is what PUBLIC says, and everything at ?ask", () => {
    expect(switchesFor("")).toEqual({ ...PUBLIC, testing: false });
    expect(switchesFor("?lang=ka")).toEqual({ ...PUBLIC, testing: false });
    expect(switchesFor("?ask&lang=ka")).toEqual({ chat: true, agent: true, live: true, testing: true });
  });

  it("answers a saved question from the saved answers, with the chat on or off", async () => {
    const asked = serve();
    const on = await chatbot(true);
    expect((await on.ask({ question: SAVED_QUESTION })).kind).toBe("told");
    const off = await chatbot(false);
    expect((await off.ask({ question: SAVED_QUESTION })).kind).toBe("told");
    expect(asked.some((address) => address.includes("/api/"))).toBe(false);
  });

  it("asks the chatbot a typed question only with the chat on", async () => {
    const asked = serve();
    const on = await chatbot(true);
    expect((await on.ask({ question: "Do you ship to Batumi?" })).kind).toBe("told");
    expect(asked.filter((address) => address.includes("/api/"))).toHaveLength(1);
    const off = await chatbot(false);
    // As the page shows it: nothing saved, and no model to ask.
    expect((await off.ask({ question: "Do you ship to Batumi?" })).kind).toBe("no-model");
  });

  it("says the stops' answers are saved whenever they are", () => {
    const { en } = WORDS;
    expect(underFor({ ...PUBLIC, chat: true, agent: false, testing: false }, en)).toBe(en.underTyping);
    // The refund is the one question at a stop that is answered live.
    expect(underFor({ ...PUBLIC, chat: true, agent: true, testing: false }, en)).toBe(en.underRefund);
    expect(underFor({ ...PUBLIC, chat: false, testing: false }, en)).toBe(en.underSaved);
    expect(underFor(switchesFor("?ask"), en)).toBe(en.under);
  });
});
