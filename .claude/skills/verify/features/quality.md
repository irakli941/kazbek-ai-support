# The gateway and the dashboard

Every model call of the other programs goes through the gateway. It reuses answers, keeps to limits, falls back to another model, and has judges read each answer. The dashboard shows what that cost and how good it was.

## Sub-features
- The cache for a repeated question
- Daily limits for each program
- Judges that check an answer against its sources
- The dashboard: today's conversations, and the saved measurements

## How to get to it (user POV)
Open http://localhost:8330. Conversations are lights over the mountain, with their count, price and judged answers; the saved measurements are further down.

## Driving it with harness/try
Preconditions: gateway and chatbot are running.

- **The cache:** `harness/heavy harness/try quality-cache`. The second answer is word for word the first, and the count of reused ones rises.
- **Judges and dashboard:** `harness/heavy harness/try quality-dashboard`. The new conversation is counted, judged and priced, and the page shows the same count.
- **The results page's language:** `harness/heavy harness/try results-language`. A link's language, a reload, and a file that got lost on the way.
- **The results by keyboard:** `harness/heavy harness/try results-keyboard`. Arrows walk the lights, Enter opens the answers, Escape closes them.
- **The results at four sizes:** `harness/heavy harness/try results-sizes`. Nothing sticks out, and the light walks the whole route down.
- **A limit:** `harness/app stop`, `harness/app start gateway chatbot --set 'gateway.LIMITS={"chatbot": [2, 900000]}'`, then ask three different questions of `POST http://localhost:8310/api/ask`. The third is answered 429, with a `Retry-After`.

## Gotchas
- `harness/app` runs the gateway as the live site does (`PUBLIC_DEMO`): Cloudflare's models only. Google's 500 free requests a day are for measuring.
- Judges answer after the customer has theirs, sometimes 10 seconds later.
- A judge can call a right answer "not backed". That is a measured property (`docs/specs/quality-judges.md`), not a broken page.
