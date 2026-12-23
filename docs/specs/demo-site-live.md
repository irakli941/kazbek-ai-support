# The demo site: today's numbers and other visitors' lights
Status: tested live on 22 Dec 2026, on the public page in Chrome, all but the dollars, which the reply gave as 0

The page's side of the live numbers (`live-numbers.md`, on the live-chat thread's branch), step 4 of [the demo site](demo-site.md). The live-chat thread builds `GET /api/live`; this page draws it.

## What people get
Between the words at the foot of the page and the question field, one quiet row for today: questions answered, refunds approved, what the checks stopped, and what the demo's AI cost, in dollars. Other visitors' questions stand on the mountain as small lights, where a typed question about the same help page would land, with no words. A small dot in the row says what those lights are.

## How it works
- The page asks `/api/live` when it opens and once a minute while it is shown, and not while the tab is hidden; it asks at once when the tab comes back.
- **Nothing to show, nothing shown.** The row is hidden while answered, refunds and stopped are all zero, and when the reply is missing, slow or can't be read. A row of zeros says "dead", not "new"; the stops and Replay already show what the demo does.
- Dollars show with two decimals, and an amount above zero but under a cent as "<$0.01", so a real cost never reads as free.
- **A visitor's light lands as a typed one would:** the same side for its help page and the same height for its score (`placeLight` in `core/lights.ts`, with the reply's `score` and `refuse_below`). A score under the cut is a question no model was asked, and lands on the mist like a typed one. The light's time stands in for the question in its small sideways spread, since no words come.
- **Other visitors' lights differ from Replay and from one's own:** smaller, with the heart and no glow, no sign, and they can't be pressed, since there is nothing to open. Replay keeps its signs marked "Replay"; one's own questions keep theirs.
- At most 30 such lights, the newest, whatever order the reply sends them in. The visitor's own question comes back in the reply a minute later: among the lights that weren't there when the page first heard, the earliest one for each of the visitor's own questions' pages is left out, one per question, so a question doesn't show twice and nobody else's is hidden for long. No clock is compared, since the visitor's may be wrong.
- Behind `?ask`, like the live chat and the order agent, until it is tested live ([ADR 0005](../adr/0005-unproven-features-ship-off.md)).

## Settled while grilling
- **Where does the row go?** Under the intro, where the page says what this is: the numbers are what it did today. Not the top corner, which holds the way out (test results) and the language, and not the right foot, which holds the credits. On a phone the same place, and it hides with the intro when a card opens.
- **What if only some reply fields come?** The reply is parsed at the edge (`services/live.ts`); a reply that doesn't parse counts as none. A light without `score` or `refuse_below` is left out, never placed at a guessed height.
- **"Today" in whose day?** UTC, as the counters count. The row says "today" and nothing more; a visitor in Tbilisi at 03:00 sees yesterday's evening counted with today's morning, which matters to nobody.
- **Can the row be made to lie?** It only reads. It shows the counts as they come, never adds to them.
- **Hard blocks?** None: one GET to our own Worker, nothing sent about the visitor.
- **Heavy job ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md))?** No.

## Done when
On the published demo at `?ask`: a question asked in one browser shows in another as a small light, and the row counts it, within two minutes, at 1,440 by 900 and 390 by 844, in English and Georgian. Written down with the date. Until then: tests with a scripted reply (`site/tests/live.test.ts`), and a local look with a stand-in `/api/live`.
