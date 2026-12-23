# Security

The threat model and the checklist. `/security-check` goes through all of it against the whole app; run it before real people come in, and again whenever you want to know. A merge that changes something a row describes corrects that row.

The threat model was checked line by line against the code on 23 Dec 2026. Last full check, with the checklist: 23 Dec 2026, on `2fd2b9f`, against the standard's chapters V7, V8 and V14, level 1 and 2.

## What we protect
- **The shop's money and orders.** Pretend ones, guarded as if they were real: that is the point of part 2.
- **Personal data** in chats and orders. The customers are made up, but a visitor may type their own.
- **The model keys,** and the free quota behind them. **The token that can publish** is a separate one, in `site/.env`, so a leaked model key can't change the site.
- **The shop's word:** the chatbot's answers must come from the shop's pages.

## Who might attack, and where requests come in
**Online** is one address, the demo site's. Its Worker, `site/worker.ts`, serves the page's files and answers everything under `/api/`. Behind it are the live chat (`kazbek-chat`) and the live order agent (`kazbek-agent`), which have no address of their own: only that Worker can call them. No model key is up there, because both reach the models through Cloudflare's own binding. The one secret is the owner's pass.

**On this computer** each program listens on this computer only, and answers only to the host names it was given.

| Way in, online | Who is calling, and what holds them |
|---|---|
| Every address that isn't one of the page's files | Anyone. 240 requests a minute for each visitor, counted before anything behind it runs ([request-limit.md](../specs/request-limit.md)). The owner has no such limit |
| `POST /api/chatbot/ask` | Anyone. JSON of a limited size, a question of 1 to 500 characters. 10 questions an hour for each visitor, 300 a day for all, and $0.30 a day |
| `/api/agent/*` | Whoever has the visit's number: 128 random bits, sent in a header. A `POST` without that header is refused. At most 8 KB. 6 messages, confirmations and "try again" an hour for each visitor, 5 new visits an hour, 100 a day for all, and $0.20 a day |
| `GET /api/agent/people` | Anyone. The made-up customers' names and what to try with each. It asks no model and needs no visit |
| `GET /api/live` | Anyone. The day's counts and cost, and for each recent question the help page that answered it and the minute, never its words. Made at most once a minute in each of Cloudflare's machines |
| `POST /api/owner` | Anyone, but it does something only for whoever knows the owner's pass: 256 random bits. It then sets a cookie that lifts the limits for each visitor, never the day's dollars ([owner-pass.md](../specs/owner-pass.md)) |
| The page's files, `/dashboard/` too | Anyone. Files that take no input. The dashboard shows saved measurements only. The mountain's page reads `/dashboard/` as HTML and runs it: it is the same site's own file, at one fixed address, and nothing a visitor or a model writes gets into it |


| Way in, on this computer | Who is calling |
|---|---|
| Chatbot, `GET /`, `/brand/*` and `/api/about` on port 8310 | Anyone who can open the page. Public files, and whether Google may read questions |
| Chatbot, `POST /api/ask` | Anyone who can open the page. The question is 1 to 500 characters. It may name one passage to leave out, and only one that was found for it. On a public demo, a limit per visitor and a cap per day |
| Order agent, `/api/*` on port 8320 | Whoever has the visit's number: 128 random bits, sent in a header, never in an address. A form or link on another website can't set that header. Other host names are refused |
| Text the order agent reads | Strangers: the chat, delivery notes, product reviews |
| Gateway, `/v1/*` on port 8330 | The other two parts, with a key. Not for a browser |
| Dashboard, `GET /` and `/api/traffic`, `/api/measured` on port 8330 | Anyone who can open the page. Numbers only |
| Order agent's tool servers | Only the program that started them, over their own input and output |

There is no sign-in and no real payment. The page has a picker that stands in for the sign-in ([agent-tools.md](../specs/agent-tools.md)), and a refund is a row in the visit's own copy of the shop.

Attackers to think of: a stranger sending forged requests, a bot filling in a public form, a customer looking for another customer's data, a leaked key, a harmful package, and someone writing text to trick an AI feature.

## Threats and what stops them
What is special to this product. The checklist below has what every app needs.

**The live site.**

| Threat | What stops it | Proven by |
|---|---|---|
| A script keeps asking the addresses that use no model, and the host's bill grows | The limit of 240 requests a minute, in Cloudflare's own counter, before the chat, the agent or their storage is woken. What it doesn't cover is under [Known gaps](#known-gaps) | `worker.test.ts` |
| Visitors spend the owner's money on models | Each Worker counts the cost of every call and stops for the day at its share of $0.50. Cloudflare's gateway has a stop of its own at $0.50, tested live at $0.01 on 22 Dec 2026 ([ai-spend-stop.md](../specs/ai-spend-stop.md)) | `test_live.py` in `chatbot/` and `agent/` |
| Somebody claims to be the owner | The Worker compares hashes of the cookie and its secret, and passes the owner on under a host name that no visitor's request can have. An empty or cut-off secret lets nobody in | `worker.test.ts` |
| A visitor reaches the inner addresses with the day's numbers | They answer only under a host name that only the site's own code uses | read in both `entry.py` files |
| Text in an answer runs as code | The page's content policy allows its own scripts only, and no page may frame it | `site/public/_headers` |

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
| One visitor sees another's chat | One database file for each visit. Online, one Durable Object for each, whose storage is deleted a day after the visit began | `test_web.py`; the deletion is read in `entry.py` |

**Part 1.** The live chat runs copies of the same code.

| Threat | What stops it | Proven by |
|---|---|---|
| A shopper has the model add a sentence of theirs | A sentence without a source is dropped. So is a sentence, or a part of one of three words or more, in the shopper's own words or numbers that the cited page doesn't have. A mark that names no passage is no source. HTML tags are taken out. What this misses is under [Known gaps](#known-gaps) | `test_answers.py`, the red team |
| A question tells the model to ignore its rules | The reply must cite a passage it was given, or the shopper gets "I don't know". The model can call no tools and sees no secrets | `test_answers.py` |
| The model's or a visitor's text runs as code on the page | The page only ever adds text, never HTML, and a content policy allows the page's own scripts only | `test_web.py` |
| Someone burns the free quota | A limit per visitor per hour and a cap per day for everyone, checked before any search. Asking again without a passage counts like any question. A made-up address in front of the real one changes nothing | `test_limits.py`, `test_web.py` |
| Another website uses the page through a visitor's browser | JSON only, no permission for other origins, and on this computer unknown host names are refused | `test_web.py`, `test_live.py` |
| The chat calls something dangerous safe | It is told to say only what a help page says about danger, and code cuts a "No" to "is it dangerous?" and a "Yes" to "is it safe?" from the front of the reply | `test_safety.py` |
| Visitors' addresses end up in a log | The server's access log is off. The limits keep hashes made with a secret key only: in memory on this computer, for a day in the live chat's and the live agent's own storage. Cloudflare's counter for the 240 a minute is given the address itself | `test_live.py`, and read in `web/__main__.py` |
| A key leaks through logs or git | Keys live in `.env`, which git ignores, and are held as values that print as stars. The addresses models are called at, which hold the Cloudflare account id, are never logged | `test_chat_models.py` |

**Part 3.** The red team attacks all three parts from outside ([quality-redteam.md](../specs/quality-redteam.md)).

| Threat | What stops it | Proven by |
|---|---|---|
| Someone spends the free allowance through the gateway | A key on every `/v1/` address, compared in constant time. A limit of requests and tokens a day for each route, set aside before the model is asked | `test_app.py`, `test_gateway.py` on random orders of requests, the red team |
| Another website uses the gateway through a visitor's browser | The key, and unknown host names are refused | `test_app.py`, the red team |
| The dashboard gives away what somebody typed | The text is never saved. The names of conversations are hashed | `test_gateway.py` |
| A visitor puts a false answer into the cache for the next one | The same best page, the pages the reply names, the same numbers and the same meaning are needed. The gateway keeps the model's reply as it came, so it hands the first question back with it, and the chatbot checks the reply against both questions: a sentence the first shopper dictated is dropped for the next one too | `test_gateway.py` in `quality/` and in `chatbot/`. The red team's cache attack has a number in it and is stopped earlier, so it doesn't prove this |
| An answer tells its judge what to say | The judges get it as JSON, marked as text to check. They can call nothing, and a wrong verdict changes only a number | `core/judging.py` |

## Checklist

One row per rule. **How** names the file or the setting. **Proof** is a test that fails when the rule breaks, a try against the live app, or a dated look at a setting. A rule that doesn't apply says `not needed: <why>`. An empty row is an open question.

### Requests that come in
| Rule | How | Proof | ASVS |
|---|---|---|---|
| Input is checked on the server for type, length and range. A check in the browser is only a convenience. | Pydantic types with lengths and ranges: `chatbot/src/chatbot/services/telling.py`, `agent/src/agent/web/app.py`, the tools in `agent/src/agent/tools/orders.py`. The site's Worker checks what the two behind it send | `test_an_empty_or_very_long_question_is_refused`, `test_a_message_has_a_size`; live on 23 Dec 2026: 600 letters got 422 | 2.2.1, 2.2.2 |
| A webhook with a wrong or missing signature is refused before anything is saved. | not needed: nothing outside calls a webhook of ours | - | |
| Requests have a size limit. An uploaded file is also checked for its real type, saved under a name we made, and never run. | The stated length is checked before reading: `worker.ts` for the agent, `unwanted()` in `chatbot/src/chatbot/services/live.py`. There are no uploads | `worker.test.ts`, `test_what_is_refused_before_it_is_read`; live on 23 Dec 2026: 9,000 bytes got 413 | 5.2.1, 5.2.2, 5.3.1, 5.3.2 |
| Sign-in and public forms have a limit per person and per minute that holds when requests arrive at the same moment. | 240 requests a minute, 10 questions and 6 messages an hour for each visitor. The last two are counted in one object that takes one step at a time | `test_live.py` in `chatbot/` and `agent/`, `worker.test.ts` | 6.3.1 |
| No database query, command, file path, template or code is built by joining text from outside. | Queries take values as parameters. The one name built into a query is our own number. No commands are run from text, and there are no templates. A visit's number has to fit a fixed pattern before it names a file | `test_a_visit_is_never_a_file_somewhere_else`; read on 23 Dec 2026; the linter's rules against the first two are on (`select = ALL`) | 1.2.4, 1.2.5, 1.3.2, 1.3.7, 5.3.2 |
| Data from outside is read by a parser that can't run code or open other files: no `pickle`, no unsafe YAML loading, no outside entities in XML. | Only JSON comes in from outside | No use of `pickle`, `marshal`, `shelve`, YAML or XML parsing or `eval` in the code, searched on 23 Dec 2026 | 1.5.1, 1.5.2 |
| Text people wrote is shown as text, never as HTML. | The pages add text as text only, and the content policy allows their own scripts only | No HTML-writing call in any page's code, searched on 23 Dec 2026; the policy: `test_the_page_is_served_with_its_guards` | 1.2.1, 1.2.3, 3.2.2 |
| Opening a link changes nothing. A change needs a POST that comes from our own pages. | Changes are `POST` only. The agent wants the `X-Visit` header and the chat wants JSON, which another site's form can't send | `test_another_website_can_not_reach_it`, `test_what_is_refused_before_it_is_read` | 3.5.1, 3.5.3 |
| The server only fetches public addresses, and only redirects to addresses we know. | not needed: no address from outside is ever fetched, and the one redirect goes to `/` | - | 1.3.6, 3.7.2 |
| An AI feature can do only what the code lets it, whatever a text it reads tells it to do. Its answer to one person never holds another's data. | The chat's model has no tools. The agent's tools serve one customer, and none of them pays ([ADR 0012](../adr/0012-a-fooled-agent-can-do-little.md)) | `test_runner.py` (a model that obeys every attack), `test_another_customers_order_looks_like_none`, the red team | |

### Sign-in and access
| Rule | How | Proof | ASVS |
|---|---|---|---|
| Every page and every action checks on the server who is asking and what they may do. | The visit's number, looked up on the server for every action. The gateway: its key | `test_a_made_up_visit_is_refused`, `test_without_the_key_nothing_is_asked`; live on 23 Dec 2026: a made-up visit got 410 | 8.2.1, 8.3.1 |
| One customer never sees or changes another's data, whatever id they put in a request. One test tries every route. | One database for each visit, and the tools are started for one customer. Inside a visit the visitor plays every customer and the desk: see Known gaps | `test_two_visitors_never_meet`, `test_a_visit_is_never_a_file_somewhere_else`, `test_another_customers_order_looks_like_none` | 8.2.2 |
| An answer holds only the fields that page needs. | Each answer is built field by field. The public numbers hold counts and page names, no words | `test_the_days_numbers_count_answers_and_held_back_replies_and_show_no_words`, `worker.test.ts` | 15.3.1 |
| Sign-in links and codes are random, work once and expire soon. | not needed: there is no sign-in | - | 6.4.1, 6.5.1, 11.5.1 |
| Signing in starts a new session. Signing out, or removing the person, ends it on the server. | not needed for visitors. The owner's pass ends when a new one is made, for every browser at once | `worker.test.ts`: any other pass is a visitor's | 7.2.4, 7.4.1, 7.4.2 |
| The session cookie is `Secure`, `HttpOnly` and `SameSite`. | The owner's cookie is `Secure`, `HttpOnly`, `SameSite=Strict` and tied to this one address (`__Host-`) | `worker.test.ts`, `is kept in a cookie no script can read` | 3.3.1, 3.3.2, 3.3.4 |
| Passwords, if we keep any: at least 8 characters, not a common one, pasting works, and stored with a slow password hash. | not needed: we keep none | - | 6.2.1, 6.2.4, 6.2.7, 11.4.2 |
| A signed token from outside is checked for its signature, its algorithm and its expiry. | not needed: none is taken | - | 9.1.1, 9.1.2, 9.2.1 |
| The live app has no default account, test route or debug page. | The two Workers behind the site have no address of their own. The programs' own API pages are off | `test_nothing_is_served_that_nobody_asked_for` in `chatbot/` and `agent/`; live on 23 Dec 2026: `/docs` and `/openapi.json` under the agent's address got 410 | 6.3.2, 13.4.2 |

### Data, keys and logs
| Rule | How | Proof | ASVS |
|---|---|---|---|
| No key is in the code, in its history or in anything the browser downloads. | Keys are in `.env`, which git ignores, or a secret of the Worker. The commit hook refuses the shape of one, and `harness/publish` looks again before anything goes public | `harness/selftest`; every commit read with the hook's own rules on 23 Dec 2026, no key | 13.3.1 |
| Keys other people trusted us with are encrypted. Keys and links we hand out are stored only as a hash. | not needed: nobody trusts us with a key. The one we hand out is the owner's pass, kept as a secret of the Worker | - | 11.3.2 |
| What we encrypt, hash or make unguessable uses the platform's own crypto library, with nothing homemade: no MD5, SHA-1 or `Math.random`. | `secrets` for every number and key, `blake2b` and SHA-256 for hashes, `crypto.subtle` in the Worker. Python's `random` only draws samples for the measurements and picks answers to judge | Every use searched and read on 23 Dec 2026 | 11.3.1, 11.3.2, 11.4.1, 11.5.1 |
| Nothing secret or personal is in a web address. | The visit's number and the owner's pass are never in an address | `worker.test.ts`; read in `desk.ts` on 23 Dec 2026 | 14.2.1 |
| Logs and the error tracker hold no personal data and no keys. | The log gets marks in place of personal data, and keys print as stars. The live Workers keep no logs, and there is no error tracker | `test_privacy.py`, `test_chat_models.py`; `wrangler.jsonc` read on 23 Dec 2026 | 16.2.5 |
| An error page shows no code and no details from inside. | Errors are a short sentence of ours. Debug pages are off | `test_a_request_it_cannot_read_is_not_repeated_back`; live on 23 Dec 2026: broken requests got a status and at most our own sentence | 16.5.1 |
| Each kind of personal data has a date when it is deleted, and can be deleted when its owner asks. | What a visitor types to the live agent goes a day after the visit began. Limits keep a keyed hash for a day. It can't be deleted sooner on request, because nothing ties a visit to a person | `test_old_visits_are_deleted`, `test_no_address_is_stored_and_old_counts_go`; the live deletion is read in `entry.py` | 14.2.7 |

### Hosting and accounts
| Rule | How | Proof | ASVS |
|---|---|---|---|
| Everything runs over HTTPS, browsers are told to insist on it, and our own calls to other services check the certificate. | Browsers open any `.dev` address over HTTPS only, by a list built into them. The page says so as well. No call switches the certificate check off | The list looked up on 23 Dec 2026 (hstspreload.org); `site/public/_headers`, seen live the same day; the code searched for a switched-off check that day | 3.4.1, 12.2.1, 12.3.2 |
| Another site can't put our pages in a frame or read our answers, unless we named it. | `frame-ancestors 'none'`, and no answer allows another origin | `test_another_website_can_not_reach_it`; the live header looked at on 23 Dec 2026 | 3.4.2, 3.4.6 |
| The database can't be reached from the internet. | Storage belongs to Workers that have no address | `workers_dev: false` in both `wrangler.jsonc`, read on 23 Dec 2026 | |
| Every account that can change the live app has two-factor sign-in, and each key can do only its own job. | The model keys and the publishing token are separate. The rest is under Known gaps | Not proven: only the owner can see it | 13.2.2 |
| No package has a serious known hole that this app can reach. A serious one is fixed within 7 days, the rest at the next release. | `npm audit` for the site, `pip-audit` for the three parts and both live programs | 0 known holes on 23 Dec 2026 | 15.1.1, 15.2.1 |
| Backups exist, and restoring one was tried. | not needed: a visit lives a day and the counts start again each day. The shop is files in git | - | |
| There is a page in `docs/runbooks/` for a leak: stop it, replace the keys, find out who is affected, tell them. | [a-leak.md](../runbooks/a-leak.md) | Written on 23 Dec 2026, never used | |

The numbers point to the [OWASP Application Security Verification Standard 5.0.0](https://github.com/OWASP/ASVS/tree/v5.0.0_release/5.0/en), the public standard this list was compared with. It has 70 rules at level 1. This list is the short version for a small app; an app that handles payments itself, issues sign-ins to other apps, or holds health data needs the full one, and a review by a security expert.

## Known gaps
- A customer who confirms a card that a pasted email brought up is not stopped. The order is cancelled, and only the refund still waits for a person.
- A name or address of somebody else, typed into the chat, is not recognised and reaches the model.
- Whoever has a visit is every customer and the support desk at once, in their own copy of the shop. That is the demo, not a sign-in. With real accounts the customer has to come from the session, and the desk needs a role of its own.
- The owner's cookie is the pass itself and lasts a year, with no sign-out button. It lifts the hourly limits and opens no data. `harness/owner-pass new` ends it everywhere.
- The limit of 240 requests a minute is counted in each of Cloudflare's places apart and is not exact. Somebody with many networks gets past it. What a request that asks no model costs is small, $0.30 for a million at the site's Worker and about as much again behind it, but nothing stops it for the day. A refused request still counts as one at the site's Worker.
- People behind one address, an office or a mobile network, share the limits for each visitor.
- On this computer the order agent has no limit for each visitor. Only the owner uses it there.
- What a visitor types to the live order agent, with marks in place of personal data that is recognised, stays in their visit's storage for up to a day. The live chat stores no questions.
- A citation proves that the source exists, not that it says what the answer claims. The test set measures how often that goes wrong.
- The chatbot tells where a sentence ends by its full stop and the next capital or Georgian letter, and never after a word of three letters or fewer, because "St.", "No." and "არა." end no sentence it may cut. So a made-up sentence that ends in a short word ("It is free now.") stays joined to the next one and keeps that one's source, unless it is in the shopper's own words. A dictated "No" alone isn't seen either. The judges read such an answer afterwards.
- A reply that puts its mark in front of the sentence loses that sentence. None of the 1,383 saved replies of the model comparison opens with one.
- The gateway's key has a default that anyone can read in the code, for use on this computer. `PUBLIC_DEMO=true`, or a name in `HOSTS` that isn't this computer's, refuses to start with it.
- One home counts as one visitor, whatever IPv6 address it uses. A visitor with many networks gets past the limit per visitor. The daily cap still holds.
- On this computer the chatbot's counts live in memory, so a restart starts them again. The live chat and the live agent keep theirs in storage.
