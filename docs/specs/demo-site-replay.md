# The demo site: Replay
Status: tested live (22 Dec 2026): on the public page, in Chrome, two replayed lights came by themselves within 18 seconds and one opened its answer marked "Replay"; also at `?ask`.

## What people get
When nobody is asking, the mountain plays saved questions by itself, so a visitor who only watches still sees what the assistant does. Each one lands as a light, its words show for five seconds marked "Replay", and pressing it opens the answer in the card, marked "Replay" there too. This is step 5 of [the demo site](demo-site.md), and [product.md](../product.md) asks for it.

## How it works
- The questions are eight per language in `site/src/core/replay.ts`, played in the page's language, round the list. They are none of the stops' questions.
- Their answers are the live chat's own program's from 22 Dec 2026 (Inkling 2 Small on Cloudflare), saved in `site/public/saved/answers.json` beside the stops' answers. After a change to the shop's pages, `chatbot.services.save_answers` asks them all again. "Why this answer" shows each one's model and time as they were.
- The first plays after 6 seconds of quiet, then one every 9 seconds. Anything the visitor does (a press, a key, the wheel) holds it for 20 seconds. None plays while the card is open.
- On a phone (under 900 px wide) a replayed question is a light only: its words would lie over the stops' names. The card still says "Replay". On a wide screen its words pass under the stops' names.
- At most 4 replayed lights stand at once; the oldest that isn't open leaves. A question already on the mountain isn't played again, and the visitor's own questions never leave.
- The schedule is pure (`core/replay.ts`) and the lights go through `visitAfter` like every other change (`core/visit.ts`).

## Settled while grilling
- **Which questions?** Product.md says "saved test questions". The chatbot's test questions have no saved answers in the page's shape; replaying them would need fresh model calls, and the owner wants no models on the Mac and the free hosted quota for the measurements. So Replay uses questions the real chatbot answered on 21 Dec, of the kind the test set asks. When the live chat runs, its own answers can replace them.
- **Open the card by itself?** No. A card that opens on its own takes the screen from someone who is reading; a light with a few seconds of words shows the same thing and waits to be pressed.
- **Other visitors' lights?** Not here: they need the shared feed that comes with the live chat (the live-chat thread's work).
- **Hard blocks?** None. It reads a file the page already has and sends nothing.
- **Heavy job ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md))?** No.
- **Behind a flag ([ADR 0005](../adr/0005-unproven-features-ship-off.md))?** No. It uses only saved answers, which are already public.

## Done when
Seen on 22 Dec 2026 in the built-in browser at 1,440 by 900: two replayed lights came while nobody touched the page, each marked "Replay", and pressing one opened its answer marked "Replay". Tests: `site/tests/replay.test.ts`.
