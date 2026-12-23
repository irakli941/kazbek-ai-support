# The live chat: the chatbot on a free host
Status: tested live (22 Dec 2026: published, and typed questions are on the main page. Asked live in English, Georgian and Latin letters, with sources; "I don't know" for a question the pages don't cover; the visitor's limit refused more questions. Left: the answers on the practice questions, from the comparison)

Part of [the demo site](demo-site.md). It answers behind [demo-site-asking.md](demo-site-asking.md), with the rules of [chatbot-answers.md](chatbot-answers.md).

## What people get
Anyone who opens the live mountain can ask the shop's chatbot a question, in English, Georgian or Georgian in Latin letters, and get the same kind of checked, sourced answer as on the owner's Mac. When the free allowance for the visitor or the day is used up, the page says so in a friendly sentence with the time it opens again.

## How it works
1. The page asks its own address, `/api/chatbot/ask`. The site's Worker `kazbek` passes that to a second Worker, `kazbek-chat`, which has no public address of its own.
2. `kazbek-chat` hands the question to one Durable Object, a small program with its own storage. The free plan stops an ordinary Worker after 10 ms of computing, but not a Durable Object: it ran for 3 to 4 seconds in our test ([decisions.md](../decisions.md)).
3. The object runs the chatbot's own Python: `chatbot/src/chatbot/core/` as it is, and the `Assistant`'s steps. `services/live.py` puts them together for the host, and `live/src/entry.py` gives it the host's models and storage. The chat models go through the checks they have on the Mac: only the way the request travels is another, Cloudflare's binding instead of an address with a key. What answers is different: the question's meaning comes from bge-m3 on Cloudflare, and the answer from Gemma 4 26B on Cloudflare, with GLM 4.7 Flash behind it.
4. Search is keywords and meaning, merged by rank, best five. There is no reranker: the one we use isn't hosted, and the one that is hosted made Georgian worse ([decisions.md](../decisions.md)).
5. The passages' vectors are made once with the hosted bge-m3 by a build script and shipped with the program. The script refuses to publish when the pages have changed since.
6. The reply has the shape the chatbot's `/api/ask` has today, so the page needs no second reader.

## Rules it must follow
- **Free only.** 10,000 neurons a day for the whole account, shared with our own measuring; then errors, never a bill. An answer takes about 7. The day's cap is 300 questions, about 2,100 neurons.
- **Per visitor:** 10 questions an hour, counted by a keyed hash of the address. For IPv6 that is the first 64 bits, because one home has all the addresses behind them. The address itself is never stored. The counts and the hash's key are in the object's storage, because it forgets its memory when nobody asks: a new key would give everyone a fresh start. The key is made once, by the object.
- **Take first, then ask.** A question is counted before any model is called, so a failing model can't be used to go round the limit.
- **No Gemini.** Google's terms allow only its paid tier for visitors from Europe ([gemini.md](../platforms/gemini.md)).
- **Questions are not stored or logged.** Logs hold the model, the time and the reason of a failure.
- **Off until tested live** ([ADR 0005](../adr/0005-unproven-features-ship-off.md)): the page showed the field only at `?ask` until 22 Dec 2026.

## Edge cases
- The day's neurons used up by our own measuring: Cloudflare answers 429, and the page says the demo limit is reached and when it opens again, 04:00 in Georgia. Going over the 10,000 kept the block on past 04:00 on 22 Dec 2026 ([decisions.md](../decisions.md)), so the page's time can then be too early.
- The first question after a quiet time: the object has to start, about 4 seconds in our test. The page shows that it is working.
- Two questions at once: the object takes them in turn while each waits for its model; the count can't be passed twice.
- Empty or longer than 500 characters: refused before it is counted. Not JSON, or more than 8 kB: refused before it is read, so another site can't ask in its visitors' names and nobody can choke the one program.

## Settled while grilling
- **Rewrite the chatbot in TypeScript for the host, or run the Python?** Run the Python. A rewrite is a second chatbot to keep right, and its numbers wouldn't be the measured one's. Tried on 21 Dec 2026: the unchanged core read a Georgian question typed in Latin letters and searched 191 passages in a Durable Object, in 0.13 to 0.17 s a call and 4.3 s for the first.
- **One Worker or two?** Two. The parts don't import each other ([ADR 0008](../adr/0008-parts-share-only-the-shop.md)), and the page can be published without the chat.
- **What says "I don't know" without a reranker's score?** The model, which already replies NOT_IN_PAGES, and the citation check. The meaning score can't: on the practice questions the unanswerable ones score 0.45 to 0.63 and answerable ones go down to 0.44. Only under 0.4, where no practice question with an answer lies, is no model asked. The cost is one model call for most questions the pages don't answer.
- **Is it as good as the one on the Mac?** Search is a little weaker, most in Georgian. The README says so, with both numbers, and the live version is measured on the same questions before it is on.
- **What sets a light's height, which uses the reranker's score?** Open until the live scores are measured. The meaning scores lie close together, so by today's rule every light would sit low. The page must not present a meaning score as if it were the reranker's.
- **Can someone use up the day for everyone?** One home or phone can't: 10 an hour, 240 a day at most. Someone with many networks can, and then the page says the demo limit is reached. It costs nothing.
- **Which hard blocks does this need?** None new. The chat Worker gets no key: the models are reached through Cloudflare's own binding.

## Tried so far, 21 Dec 2026
A throwaway copy of the Worker was published and deleted again:
- With the real models, whose free day was used up: "demo limit reached", with the wait until 00:00 UTC.
- With a stand-in that waits half a second and gives a fixed reply: an answer with its passages in 0.9 to 1.4 s, 2.6 s for the first. Three questions at once all came back. The 11th in the hour was refused, also counting those asked before the program was replaced.

A throwaway copy of the site's Worker, with the chat behind it, on 22 Dec 2026: the page loaded, `/api/agent/` answered 404, so the refund stays hidden, a question that wasn't JSON got 415, and a question typed on the page at `?ask` showed "The demo's free limit is used up", because Cloudflare's free models were still blocked. The wait it gave was in minutes, 1230 of them; it is now told in hours past 90 minutes.

## Done when
On the live address, in a real browser, with the date written down:
1. One question each in English, Georgian and Latin letters is answered with sources that open.
2. A question the pages don't answer gets "I don't know".
3. The eleventh question in an hour gets the friendly limit message and the time.
4. The practice questions have been run through the hosted search and answers, and the table is in decisions.md.
