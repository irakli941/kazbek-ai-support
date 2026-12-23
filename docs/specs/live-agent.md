# The live order agent: the support agent on the public page
Status: tested live (22 Dec 2026: published, and on the main page since that evening. Tested live: a cancel, the shopper's yes, the desk's approval and the refund paid, in English and in Georgian. In Georgian the agent first asked which order was meant. Left: a second browser, the cost of one message measured live)

Part of [the demo site](demo-site.md). It is the agent of [agent-tools.md](agent-tools.md), with the rules of [agent-safety.md](agent-safety.md), put on the host the way [live-chat.md](live-chat.md) put the chatbot there.

## What people get
On the live mountain a visitor can be one of the shop's customers. They can ask about their orders, cancel one, return boots and get a refund approved by sliding the desk's approval. Everything they change is their own copy of the shop and is gone the next day. When the visitor's or the day's allowance is used up, the page says "Demo limit reached" and when it opens again.

## How it works
1. **A Worker of its own, `kazbek-agent`, with no public address.** The site's Worker passes `/api/agent/*` to it through a service binding, the way it passes the chat. Keeping it apart from `kazbek-chat` keeps the two parts apart there too (ADR 0008).
2. **One Durable Object for each visit.** `POST /api/agent/visits` makes a random visit id in the Worker. Every later request names it in `X-Visit`, and goes to the object with that name. The object runs the agent's own FastAPI app (`agent/web/app.py`) as it is. Its database is the agent's SQLite file in the object's `/tmp`, copied from the shop's seed at the start.
3. **The copy lasts a day.** After each change the object saves the database file in its own storage, because it forgets `/tmp` when nobody has asked for a minute. At the start it reads it back. An alarm 24 hours after the visit began deletes the storage. Another visit never sees it.
4. **The shop's day is the real one, in Tbilisi.** Orders and promo codes are moved by the days since 21 Dec 2026 when a visit begins, so what was ordered "today" still is. A visit that goes on past midnight stays in the day it began. The tests and the agent on a computer keep the fixed day.
5. **The tools are the agent's MCP server, in memory.** `runner.open_toolbox` already takes an `MCPServer` instead of a program to start. The host has no threads, so a tool that isn't `async` runs directly. That is one patch in the host's entry file, and the proof showed that the tools then work.
6. **Models:** DeepSeek V4.1 Flash on Cloudflare through the binding and the gateway `kazbek-demo`, with Inkling 2 Small and Gemma 4 26B behind it. A small transport sends the agent's model requests to the binding, the same as the chat's. The order comes from the model comparison ([decisions.md](../decisions.md)).
7. **Messages are answered in the background, as on the Mac.** The page sends a message, gets 202 and asks for the conversation every second. Those requests keep the object awake while it works.

## Rules it must follow
- **The agent's safety rules don't change:** one customer's data, no refund tool, amounts from code, the shopper confirms every change, a person approves every refund, the limits per message, the log that can't be edited, personal data swapped for marks.
- **Money:** the demo's $0.50 a day at the gateway is for the chat and the agent together. Each Worker also counts its own spend: the chat stops at $0.30, the agent at $0.20, in one object for all visits ([ai-spend-stop.md](ai-spend-stop.md)). A message can call the model up to 20 times, so the agent counts each call, not each message.
- **Per visitor:** 6 messages an hour, counted by the same keyed hash of the address as the chat. New visits from one address count together, so a reload is no way round it.
- **The day:** at most 100 new visits.
- **Take first, then ask**, and nothing is stored about the visitor but the hash and the visit's own copy.
- **Off until tested live** (ADR 0005).

## Edge cases
- The first message to a sleeping object waits for the program to start: 5.7 s in the proof. The page shows that it is working.
- The object is stopped in the middle of a message: at the next start the message is marked failed with the reason, as on the Mac, and the visitor can send it again.
- An old visit id after the day: the object has no copy and answers 404, and the page starts a new visit.
- A visit id the Worker didn't make: refused, because only the shape `[\w-]{22}` is accepted and an unknown one has no copy.

## Settled while grilling
- **One object for all visits, or one each?** One each. A copy per visitor is the requirement, an object's storage is private to it, and the free plan allows SQLite objects without a limit on their number. One object for all would be one queue for every visitor's slow model calls.
- **Can the program fit the host?** Yes. The proof uploaded 19.9 MB and started in 733 ms.
- **Does the background message survive?** It does while the page keeps asking. If the visitor closes the page, the message may stop, and the next start marks it failed. That is the rule we already have.
- **Should the desk need a sign-in?** No. Whoever has the page open is the customer and the desk, as on the Mac (agent/README.md). Each visitor can only approve refunds in their own copy.
- **Which hard blocks does this need?** None new. It sends no messages, charges nothing real and touches none of the owner's accounts. The demo's refunds are rows in the visit's copy.
- **Can it be tested before Cloudflare opens?** Yes. A stand-in model that answers from a script (list the orders, start a return, wait for the shopper's yes) runs the whole path, in the tests and on a throwaway Worker.

## Done when
Live, at `?ask`: a visitor returns boots, confirms, approves the refund at the desk and sees the receipt. A second browser has its own untouched copy. The visitor's limit and the demo limit show their messages. The cost of one message is measured, in English and Georgian. Written down with the date.
