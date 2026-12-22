# Quality: the dashboard
Status: tested live (21 Dec 2026, 19:03 to 19:10, in the desktop app's browser: the gateway, the chatbot and the order agent started from the branch, 17 real conversations in English, Georgian and Georgian in Latin letters, at desktop and phone width in both languages. Seen in that traffic: a reused reply, ten stand-ins for Gemini, whose free calls were used up, a question the pages don't cover, and one answer that was not backed. The empty page and the stopped program were seen with a second copy that had no traffic. Seen on practice traffic only: a stretch longer than a day, and a new light's pulse. Left for the overnight run: the numbers on the held-back questions)

## What people get
One page that answers three questions: are the answers good, what do they cost, and what happens when something breaks. It looks like part of Kazbek, and a stranger understands it without help.

## How it works
Served by the gateway's program at port 8330. It only reads. Two kinds of numbers, never mixed:
- **Traffic:** what really went through the gateway in the last day, 7 or 30 days.
- **Measured:** saved runs on fixed questions, each with its date.

From top to bottom:
1. **The first screen: three numbers, and every conversation as a light in the sky over Kazbek.** The numbers are the conversations, their list price, and how many checked answers their sources back. A light sits higher the more its conversation cost, and its form says how it ended (below). Pointing at one, pressing it or walking with the arrow keys tells the rest: part, language, tokens, time, models. Never what was said.
2. **The models on the same questions:** right answers, seconds, price for 1,000. Three bar charts side by side, as on [Artificial Analysis](https://artificialanalysis.ai/models). Then the right answers again in three small charts, English, Georgian and Georgian in Latin letters, because that is where the models differ.
3. **Routes:** requests, time p50 and p95, tokens, price for 1,000 requests at list price, share from the cache, share answered by a fallback.
4. **Fallbacks:** each one, with the time, from which model to which, and why.
5. **Cache:** requests saved and what they would have cost.
6. **The judge:** its agreement and kappa with the second model's labels, with and without the close calls.
7. **The red team:** every attack as a cell, in both languages.

## The look
The identity in [store/brand/README.md](../../store/brand/README.md), on night, from `store/brand/brand.css`. This page adds only its layout.

- **The first screen** is the size of the window. The picture of Kazbek made from its real heights stands along the bottom, and the sky above it is the chart. Nothing with a number is drawn over the rock.
- **A light** is always orange. A plain glowing dot: every checked answer was backed by its sources. A dot inside a snow ring: an answer was not backed, or no model answered. An empty ring: there was nothing to check. So how it ended is read from the form, not from a colour. The chosen light is half again as large, with a line down to its time and its price above it. A light that arrived since the last look pulses once.
- **Up is price, on a scale where each line is ten times the one below,** because a conversation costs between nothing and a few cents, and on an even scale all but a few lights would lie on the floor. A conversation that cost nothing (the answer came from the cache) sits just above the time line.
- **Along is time, in stretches.** Traffic comes in bursts with empty hours between them, so each burst is drawn as its own scale bar with the time it began and ended, and the empty hours are left out. A break in the bar shows where.
- **Below, one finding to a section:** its heading is a sentence with the numbers in it, then one line of how it was measured, the chart, and the table behind it. Our pick is drawn in snow and everything else in rock. Orange is kept for what needs a look: an attack that got through, a count of answers that were not backed.
- **Controls** are the identity's: scale bars for the period and the language of the questions, two links with the languages' own names for the page's language, and a square outlined button for "show as a table". A link with `?lang=ka` opens the page in Georgian.

## Rules it must follow
- No text of any chat, in no mode. The database has none to show. The words of our own attacks are shown: we wrote them.
- Every price says "list price", and the sentence on top says what was really paid: nothing.
- No number without its count. Under 20 requests, p95 is not shown.
- Charts have a table behind them, work with a keyboard, and don't rely on colour alone.
- On the public demo only `GET` addresses of the page are passed on, never `/v1/`.

## Edge cases
No traffic yet: the page says how to make some, over the contour map instead of an empty chart, and the measured parts are there. Program unreachable: the last numbers stay, with a line that says since when. One model or one conversation: the charts still read. A phone: tables become rows with labels.

## Settled while grilling
- **Why not show the text on your own computer?** Then it has to be stored, and a setting would be all that keeps it off the public page. What was never kept can't leak.
- **Compare the models on live traffic?** No. Each gets other questions, and the fallback gets the hard moments. Only the same questions compare fairly.
- **A chart library?** The charts are bars, dots and one sky of lights. Plain SVG, no build step, the same content policy as the chat pages.
- **The moving 3D mountain here too?** No. That is the demo site's, and it costs a second to start. This page is opened to read numbers, so it gets a still of the same mountain: 166 KB, and nothing waits for it.
- **Does the picture say anything?** No, it is where the page is. So the chart stops above the rock, and the page reads the same with the picture missing.
- **All lights orange, when orange means "look here"?** The identity makes the light the mark of a conversation, and it is the only orange thing on the first screen. Trouble is the ring, a second form, so it holds without colour.
- **Left-out hours could mislead.** Each stretch says when it began and ended, and the bar is broken between them. The other choice, one even line of time, put a day of the demo's traffic into three slivers.
- **A colour for each model, as before?** The identity has one colour for the thing we point at and one for the rest. Each bar has its model's name beside it, so no colour has to be learned, and the line chart that needed three colours became three small bar charts.
- **How many lights fit?** The page is given the newest 120 conversations and says so when there were more. The pointer picks the nearest light, so one under another can still be reached with the arrow keys.
- **Which hard blocks does this need?** None.

## Done when
In a real browser at desktop and phone width, in both languages: real traffic from both parts, a cache hit, a fallback, an unbacked answer, the empty state, and the program switched off. A design critique and an accessibility pass with their findings fixed.
