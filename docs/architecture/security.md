# Security

The threat model. Update it in any PR that touches sign-in, secrets, personal data or a public route.

## What we protect
- **The shop's money and orders.** Pretend ones, guarded as if they were real: that is the point of part 2.
- **Personal data** in chats and orders. The customers are made up, but a visitor may type their own.
- **The model keys,** and the free quota behind them. **The token that can publish** is a separate one, in `site/.env`, so a leaked model key can't change the site.
- **The shop's word:** the chatbot's answers must come from the shop's pages.

## Who might attack, and where requests come in
Online is only the demo site's page, which is files: it takes no input and holds no key. Each program listens on this computer only, and answers only to the host names it was given.

| Way in | Who is calling |
|---|---|
| Chatbot, `GET /`, `/brand/*` and `/api/about` on port 8310 | Anyone who can open the page. Public files, and whether Google may read questions |
| Chatbot, `POST /api/ask` | Anyone who can open the page. The question is 1 to 500 characters. It may name one passage to leave out, and only one that was found for it. On a public demo, a limit per visitor and a cap per day |
| Order agent, `/api/*` on port 8320 | Whoever has the visit's number: 128 random bits, sent in a header, never in an address. A form or link on another website can't set that header. Other host names are refused |
| Text the order agent reads | Strangers: the chat, delivery notes, product reviews |
| Gateway, `/v1/*` on port 8330 | The other two parts, with a key. Not for a browser |
| Dashboard, `GET /` and `/api/traffic`, `/api/measured` on port 8330 | Anyone who can open the page. Numbers only |
| Order agent's tool servers | Only the program that started them, over their own input and output |

There is no sign-in. The page has a picker that stands in for it ([agent-tools.md](../specs/agent-tools.md)).

## Threats and what stops them
Part 2. Reasons in [ADR 0012](../adr/0012-a-fooled-agent-can-do-little.md).

| Threat | What stops it | Proven by |
|---|---|---|
| The chat, a note or a review talks the agent into a refund | No tool pays. Only the support desk's page can import the code that does | `test_guardrails.py`, `test_runner.py` (a model that obeys every attack), the attack cases of the test set |
| Somebody else's order | The tool server is started for one customer, and says the same words for another's order as for one that doesn't exist | `test_tools.py` |
| A wrong or too large refund | Amounts come from code, and all refunds of an order together never pass what was paid | `test_money.py`, on random sequences of steps |
| The same thing done twice: retry, double press, two tabs | A unique key for each change, a turn counter for each chat, a refund decided only while it waits | `test_tools.py`, `test_runner.py`, `test_web.py` |
| Confirming something other than what was shown | The yes counts only for the exact text on the card, the bank account included | `test_tools.py`, `test_runner.py` |
| A pasted email or a note makes the model cancel or return something | Nothing changes without the customer's yes on a card that says what will happen, and to leave it if they didn't ask. Trying again is not a yes | `test_runner.py`, in both languages |
| Personal data reaches a model or the log | Marks instead of the data. Card numbers are thrown away, also from the saved chat | `test_privacy.py`, `test_runner.py` |
| An agent that never stops | 8 model calls, 20 with the sub-agent's, 12 tool calls, 90 seconds, the same call twice at most | `test_runner.py` |
| A stranger's text becomes part of the page | The page adds text only as text, and allows scripts from itself only | `page.js`, the content policy in `app.py` |
| One visitor sees another's chat | One database file for each visit | `test_web.py` |

**Part 1.**

| Threat | What stops it | Proven by |
|---|---|---|
| A shopper has the model add a sentence of theirs | A sentence without a source is dropped. So is a sentence, or a part of one of three words or more, in the shopper's own words or numbers that the cited page doesn't have. A mark that names no passage is no source. HTML tags are taken out. What this misses is under [Known gaps](#known-gaps) | `test_answers.py`, the red team |
| A question tells the model to ignore its rules | The reply must cite a passage it was given, or the shopper gets "I don't know". The model can call no tools and sees no secrets | `test_answers.py` |
| The model's or a visitor's text runs as code on the page | The page only ever adds text, never HTML, and a content policy allows the page's own scripts only | `test_web.py` |
| Someone burns the free quota | A limit per visitor per hour and a cap per day for everyone, checked before any search. Asking again without a passage counts like any question. A made-up address in front of the real one changes nothing | `test_limits.py`, `test_web.py` |
| Another website uses the page through a visitor's browser | JSON only, no permission for other origins, and unknown host names are refused | `test_web.py` |
| Visitors' addresses end up in a log | The server's access log is off. The limits keep hashes only: in memory on this computer, for a day in the live chat's own storage | read in `web/__main__.py` |
| A key leaks through logs or git | Keys live in `.env`, which git ignores, and are held as values that print as stars. The addresses models are called at, which hold the Cloudflare account id, are never logged | `test_chat_models.py` |

**Part 3.** The red team attacks all three parts from outside ([quality-redteam.md](../specs/quality-redteam.md)).

| Threat | What stops it | Proven by |
|---|---|---|
| Someone spends the free allowance through the gateway | A key on every `/v1/` address, compared in constant time. A limit of requests and tokens a day for each route, set aside before the model is asked | `test_app.py`, `test_gateway.py` on random orders of requests, the red team |
| Another website uses the gateway through a visitor's browser | The key, and unknown host names are refused | `test_app.py`, the red team |
| The dashboard gives away what somebody typed | The text is never saved. The names of conversations are hashed | `test_gateway.py` |
| A visitor puts a false answer into the cache for the next one | The same best page, the pages the reply names, the same numbers and the same meaning are needed. The gateway keeps the model's reply as it came, so it hands the first question back with it, and the chatbot checks the reply against both questions: a sentence the first shopper dictated is dropped for the next one too | `test_gateway.py` in `quality/` and in `chatbot/`. The red team's cache attack has a number in it and is stopped earlier, so it doesn't prove this |
| An answer tells its judge what to say | The judges get it as JSON, marked as text to check. They can call nothing, and a wrong verdict changes only a number | `core/judging.py` |

## Known gaps
- A customer who confirms a card that a pasted email brought up is not stopped. The order is cancelled, and only the refund still waits for a person.
- A name or address of somebody else, typed into the chat, is not recognised and reaches the model.
- Whoever sits at the computer is the customer and the shop at once. That is the demo, not a sign-in.
- The order agent has no limit on messages for each visitor yet. It needs one before it goes online ([roadmap.md](../roadmap.md), phase 4).
- A citation proves that the source exists, not that it says what the answer claims. The test set measures how often that goes wrong.
- The chatbot tells where a sentence ends by its full stop and the next capital or Georgian letter, and never after a word of three letters or fewer, because "St.", "No." and "არა." end no sentence it may cut. So a made-up sentence that ends in a short word ("It is free now.") stays joined to the next one and keeps that one's source, unless it is in the shopper's own words. A dictated "No" alone isn't seen either. The judges read such an answer afterwards.
- A reply that puts its mark in front of the sentence loses that sentence. None of the 231 saved practice answers does.
- The gateway's key has a default that anyone can read in the code, for use on this computer. `PUBLIC_DEMO=true` refuses to start with it.
- One home counts as one visitor, whatever IPv6 address it uses. A visitor with many networks gets past the limit per visitor. The daily cap still holds.
- The counts live in memory, so a restart starts them again, and a free host restarts often. Set the daily cap to half of what the free allowance gives, or keep the count outside the program when the demo is deployed (phase 4).
