# The demo site, step 2: asking a question on the mountain
Status: tested live on 22 Dec 2026, a typed question in each language on the public page in Chrome (how the page looks, and what a visitor does on it, is in [demo-site-lights.md](demo-site-lights.md), which wins where the two differ)

Part of [the demo site](demo-site.md). The chatbot it asks is described in [chatbot-answers.md](chatbot-answers.md) and [chatbot-why.md](chatbot-why.md).

## What people get
A visitor types a question about the shop, in English or Georgian. The mountain turns, the question lands on it as a light, and the answer opens. Pressing a light opens "Why this answer" for it.

Where a light lands means something. Each of the shop's help pages has its own side of the mountain, and the better the page fits the question, the higher the light sits. A question the shop's pages can't answer lands down in the mist, pale. After a few questions the mountain shows what the chatbot knows well and what it doesn't.

## How it works
1. The page sends the question to the chatbot's own address, `POST /api/ask`, and gets back the answer and how it came about. The page reaches it under its own address, `/api/chatbot/ask`: the dev server passes it on to the chatbot on port 8310, and at publish time the host does the same. The chatbot is not changed and doesn't know about the site ([ADR 0008](../adr/0008-parts-share-only-the-shop.md)).
2. `site/src/services/chatbot.ts` checks the reply's shape before anything else sees it.
3. `site/src/core/lights.ts` works out the light's place from the reply alone:

| From the reply | Becomes |
|---|---|
| The page of the best passage, such as `returns` | The side of the mountain: a bearing from the summit, always the same for that page, among those the first view shows. If a ridge hides the light there, it moves over until it shows |
| The best passage's score, 0 to 1 | The height: from just above the mist at the limit under which no model is asked, to the summit at 0.999. It follows the score's logit, which spreads real scores over the mountain ([decisions.md](../decisions.md)) |
| "I don't know" | An empty ring on the mist, on the side of the page that came closest |
| The question's own text | A small sideways shift, so two questions from one page don't sit on each other |

4. The view turns until the light's side faces the visitor, the light comes down onto its place, and the answer opens.
5. Lights stay for the visit. A reload starts with an empty mountain; the page stores nothing.
6. Pressing a light opens its answer again, with "Why this answer": what was searched for, the five passages and their scores, the cited ones, the model, its time, tokens and cost. Taking a cited passage out asks again without it and shows both answers, as on the chat page.

Every light is also a button that a keyboard and a screen reader reach.

**How a light looks.** One rule for the mountain and the dashboard: every light is orange, and its form says its state. Answered is a solid heart in a soft glow, "I don't know" an empty snow-white ring. It arrives with one pulse of 0.9 seconds and then stays still. The mountain hides a light behind it.

**Other visitors' lights** come with step 4. They need a shared feed, which the live numbers need too. Until then a visitor sees their own lights.

## Rules it must follow
- **Text from a model or a visitor goes on the page as text, never as HTML.** A test fails when the site's code uses `innerHTML` or one of its relatives.
- **Validate at the edge.** A reply that isn't shaped as the chatbot promises is a failure the visitor can read, not a half-drawn answer.
- **The free allowance.** The chatbot's own limits count every question, also one asked again without a passage. The site adds no way round them and says when the limit opens again.
- **No made-up numbers.** The panel shows what the reply holds. Where the reply has no tokens or no price, it says so.
- **Failures are visible.** The limit reached, no model answering, no connection and no reply within a minute each get their own sentence. The question stays in the card, with "Try again".
- **Never freeze the Mac ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md)).** The chatbot loads the search models. While building, the site answers from replies saved once from the real chatbot; the chatbot itself is started through `harness/heavy` only for the live test.

## Edge cases
- **The chatbot isn't running:** the field says the page can't reach it.
- **A question sent twice, or while one is on its way:** each question is asked once. A second one doesn't wait for the first; the card shows the one asked last.
- **A light behind a ridge,** while the view stands at a stop: it is hidden, as a real light would be. Closing the card brings the first view back, which shows it.
- **Two lights on one spot:** the sideways shift separates them. A press takes the nearest one.
- **A very long answer, or Georgian:** the answer scrolls inside its own frame; the mountain stays in view.
- **Less motion asked for:** the view doesn't turn by itself. The light appears in place, and the answer opens at once.

## Settled while grilling
- **CORS on the chatbot, or one address?** One address. The chatbot stays unchanged, the page keeps a strict content policy, and the visitor's browser talks to one place.
- **Does the site need its own server now?** No. Only shared lights and live numbers need one, and both are step 4.
- **Why not a random spot?** A random spot is decoration. A place worked out from the page and the score is a picture of the chatbot's knowledge, and it costs nothing more.
- **Why does the page set the side, not the passage?** There are 31 pages and several hundred passages. Thirty-one sides can be told apart; hundreds can't.
- **What if pages are added later?** The side comes from the page's name alone, so the others stay where they are.
- **What does the height use when the answer cites the second-best passage?** Still the best score. It is the number the chatbot itself goes by when it decides whether to ask a model.
- **Are the lights saved?** No. The chatbot keeps no questions, and neither does the site.
- **Which language are the page's own words in?** English or Georgian, by a switch that starts from the browser's language. The answer comes in the language of the question, as the chatbot decides.
- **Which hard blocks does this need?** None new.
- **Behind a flag ([ADR 0005](../adr/0005-unproven-features-ship-off.md))?** Until it is tested live, the field shows only when the address ends in `?ask`.

## Done when
In Chrome on the owner's Mac, with the real chatbot and its hosted model, in English and in Georgian:
1. A question that the pages answer lands as a light on its page's side, the view turns to it, and the answer opens with its sources.
2. A question the pages don't answer lands in the mist and says "I don't know".
3. Pressing a light opens "Why this answer" with the search, five passages, the cited ones, model, time, tokens and cost.
4. Taking a cited passage out shows both answers.
5. With the chatbot stopped, the field says it can't be reached and keeps the question.

**Tried so far, 21 Dec 2026.** In the in-app browser on the owner's Mac, with the real chatbot (Gemma 4 26B on Cloudflare) started through `harness/heavy`, four questions were asked from the browser's console with the building tool `ask()`: one in English, one in Georgian, one in Georgian typed in Latin letters, and one the pages don't answer. Each went through the site's own address, came back checked, and landed where its page and score say: returns at 0.98 just under the summit, the winter tent at 0.93 a little lower, delivery at 0.42 lower still, and the Wi-Fi question as a ring out on the mist. The view turned to each. With the chatbot stopped, the same tool said the chatbot can't be reached. Not tried, because not built: the field, the answer, the panel, a press on a light in the page.
