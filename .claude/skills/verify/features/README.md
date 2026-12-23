# Features to try

## Before any of them
`harness/app start`, then `harness/app doctor` with every line `ok`. A page that needs something else says so after "Preconditions:".

## How to drive
- Only the made-up customers and orders in `store/`. In the shop, today is always 21 Dec 2026.
- Models word their answers anew each time. Check a fact (a price, an order's state, a source), never a sentence.
- For what the agent did, believe the shop's order list and the log on its page, which no model writes.
- The names on the mountain move, so the journeys press them by their element, not by their place.
- One round of all local journeys costs about 3 cents of the project's own AI budget, which stops at $3 a day.

## What counts as proof
A `pass` line, the pictures looked at, and the date. Say "not tried" with the reason for anything left out: a journey that didn't run proves nothing. `--site <public address>` tries the published site, which is one version behind until it is deployed.

## What a page here holds
One paragraph, then `Sub-features`, `How to get to it (user POV)`, `Driving it with harness/try` and `Gotchas`. A change to a feature updates its page in the same merge.

## Features
| Feature | Page |
|---|---|
| Answers with sources, "Why this answer", three ways of writing | [chat-page.md](chat-page.md) |
| Orders, refunds, safety, the research helper | [order-agent.md](order-agent.md) |
| Cache, limits, judges, the dashboard | [quality.md](quality.md) |
| The mountain, its stops, typing, the receipt, Replay | [demo-site.md](demo-site.md) |
| What exists only once published | [public-site.md](public-site.md) |
