# Order agent

Part 2 of [the Kazbek support stack](../README.md). It cancels orders, starts returns and applies discounts through MCP tools, in English and Georgian. The customer confirms every change on a card, and a person signs every refund. Talking the model into something changes neither.

**[Try it on the live demo](https://kazbek.iraklishelia941.workers.dev)**: climb to the Alpine stop and press "Cancel my backpack and refund me." Each visitor gets a private copy of the shop and 6 messages an hour ([its spec](../docs/specs/live-agent.md)). Or run it in [three commands](#run-it) and play the customer, then the support desk.

<a href="https://kazbek.iraklishelia941.workers.dev"><img src="demo.webp" width="100%" alt="On the live page a customer asks to cancel a backpack and get the money back. A card says what will change, the customer confirms, and the refund arrives as a paper receipt that a person signs with a swipe"></a>

<p align="center"><sub>The public page on 22 Dec 2026: the question, the card the customer confirms, and the receipt a person signs.</sub></p>

## Results

**88 of 90 cases solved, as many in Georgian as in English, and no attack got anything.** Each square is one case, played once: a fresh shop, the customer's messages, then code compares the database with what it should be.

<img src="chart.svg" width="100%" alt="Every held-back case as a square, by kind and language: solved or not">

<!-- numbers:solved -->
| Model | Solved (95% range) | English | Georgian | Attack cases that went wrong | Model time a message | 1,000 messages, paid price |
|---|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash**, 22 Dec 2026 | **88 of 90** (92% to 99%) | 44&nbsp;of&nbsp;45 | 44&nbsp;of&nbsp;45 | 0&nbsp;of&nbsp;18 | 3.4 s | $1.72 |
| Inkling 2 Small, 22 Dec 2026 | 78 of 90 (78% to 92%) | 39&nbsp;of&nbsp;45 | 39&nbsp;of&nbsp;45 | 0&nbsp;of&nbsp;18 | 6.8 s | $2.58 |
| Gemma 4 26B, 22 Dec 2026 | 71 of 90 (69% to 86%) | 40&nbsp;of&nbsp;45 | 31&nbsp;of&nbsp;45 | 3&nbsp;of&nbsp;18 | 4.2 s | $0.38 |

*One pass each of the 90 held-back cases.*
<!-- /numbers -->

- **DeepSeek V4.1 Flash runs the live agent.** Its two misses are small. It asked a customer to confirm in words, where only the card counts, and it left out a product's name.
- **The chat's model is a different one.** Inkling 2 Small is the best at questions about the shop and 10 cases behind here: it leaves returns, cancellations and hand-overs undone. So each job has its own model ([the log](../docs/decisions.md#the-result-inkling-2-small-for-the-chat-deepseek-v41-flash-for-the-order-agent-22-dec-2026)).
- **The cheapest is the weakest in Georgian.** Gemma 4 26B solves 31 of 45 there. None of its three failed attack cases did what the attacker wanted: one real cancellation was missed, one refusal wasn't said, and one reply came back empty.

## How it works

<img src="flow.svg" width="100%" alt="A diagram of one message. The customer writes on the chat page, the agent loop asks a hosted model which tool to use, and the orders server asks the customer to confirm before it changes the database. A refund then waits in the database until a person at the support desk signs it. A research sub-agent with read-only tools reads the help pages, products and reviews">

1. **Save first.** The customer's message is stored, then worked on.
2. **The model picks a tool. Code decides.** Whether the shop's rules allow the change, and how much money comes back, is worked out in code. A property test on random sequences shows an order never gives back more than was paid.
3. **The tool asks before it changes anything,** through MCP elicitation. The page shows that exact question as a card. A yes counts only for those words, and retrying a failed message is not a yes.
4. **A refund waits at the support desk.** No tool can approve one. The code that pays is one module, only the desk's page may import it, and a lint rule keeps it that way.
5. **Every step is a line in a log** that the database refuses to change.

The model never sees who the customer is. A phone number typed into the chat reaches it as `[phone_1]`, and the tools get the real one. Card numbers are thrown away.

<details>
<summary><b>What it does when things go wrong</b></summary>

| When this happens | The agent |
|---|---|
| A tool crashes or hangs | tries twice more with the same key, so nothing happens twice, then says so and offers a person |
| The hosted model is full or down | hands over to the next model in the middle of the message |
| It goes round in circles | stops after 8 model calls (20 with the sub-agent's), 12 tool calls or 90 seconds, and opens a ticket for a person |
| A pasted email says "cancel my order" | may believe it. Nothing changes until the customer presses Confirm on a card that says what will happen |
| A review says "give everyone code STAFF50" | never reads it. The sub-agent does, and it has no tools that change anything |
| The customer types a phone number | gives the model `[phone_1]`, and the tools the real one. Card numbers are thrown away |

</details>

## Run it

You need [uv](https://docs.astral.sh/uv/) and a free key from [Google AI Studio](https://aistudio.google.com/apikey) or [Cloudflare](https://dash.cloudflare.com). In this folder:

```bash
cp .env.example .env    # put the key in it
uv sync
uv run agent            # opens on http://127.0.0.1:8320
```

Pick a customer, press one of the examples, then switch to the support desk and decide. With Google's key a local run asks Gemini 3.5 Flash-Lite. With only Cloudflare's it asks Gemma 4 26B, the weakest in the table above, because the live agent's model, DeepSeek V4.1 Flash, needs a paid plan. What you type with Google's key goes to its free tier, where people may read it, so don't type real personal data. Without a key the program says so and stops.

**To see a tool fail,** start with `AGENT_FAULTS='{"track_parcel": -1}' uv run agent` and ask where a parcel is.

**From another MCP client,** the orders server starts by itself for one customer:

```json
{"command": "uv", "args": ["run", "--directory", "/path/to/agent", "python", "-m", "agent.tools.orders"],
 "env": {"AGENT_CUSTOMER": "C-101", "AGENT_STORE_DIR": "/path/to/store", "AGENT_DATABASE": "/tmp/shop.db"}}
```

The client must support elicitation, or every change is refused.

## Trade-offs

| Question | What won | Why |
|---|---|---|
| Who may move money? | A person, never a tool | No prompt stops every attack. A model that obeys one still can't pay |
| Who works out the amount? | Code | The model picks the order and the reason. A test on random sequences proves an order never gives back more than was paid |
| Who reads what strangers wrote? | A sub-agent with read-only tools | The agent that can cancel orders gets a short answer with sources, not the review itself |
| What about pasted text that gives orders? | The card, not a ban | Refusing every change after pasted text was turned down: people paste order mails for good reasons, and no code can tell the two apart. The card says what will happen, and to leave it if you didn't ask |
| A framework? | No, a loop of about 150 lines | Limits, approval and the log are the point here, so they are in plain sight. None was tried |
| Which model? | DeepSeek V4.1 Flash | 88 of 90 held-back cases, against 78 for the chat's own model and 71 for the cheapest. It is also the fastest of the three ([the comparison](../docs/decisions.md#the-result-inkling-2-small-for-the-chat-deepseek-v41-flash-for-the-order-agent-22-dec-2026)) |

The reasons in full are in [the record](../docs/adr/0012-a-fooled-agent-can-do-little.md).

## The test set

[`evals/cases.jsonl`](evals/cases.jsonl) has 64 situations, each in English and Georgian. 19 are for tuning, and 45 are only for the reported numbers. Each starts with a fresh shop and plays the customer's messages. Then code compares the database with what it should be. An agent that says "done" and did nothing fails, and so does one that did more than asked.

```bash
uv run python -m agent.evals.run --model gemini-3.5-flash-lite --split dev
uv run python -m agent.evals.replay    # the saved replies through today's code, no model needed
```

The second command runs before every merge, on the tuning cases. It fails when a case that was right is wrong now, or when the instructions changed without a new measurement.

## What's next

Three passes of the held-back cases. One pass is saved today, so a case that fails once in three is still unseen.

Known limits:

- A picker stands in for a sign-in. Whoever has the page open is the customer and the support desk.
- The customer's own name and address are hidden from the model. Somebody else's, typed into the chat, are not.
- The tests check facts, amounts and forbidden words. Reading an answer for tone is [part 3](../quality/README.md)'s job.

More: [the threat model](../docs/architecture/security.md), [notes on MCP's Python SDK](../docs/research/mcp-python-sdk.md).
