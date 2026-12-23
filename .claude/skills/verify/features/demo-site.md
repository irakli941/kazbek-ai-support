# The demo site

Mount Kazbek in 3D with three stops on the route to the summit. Each has customers' questions, and one card shows answers, the order agent and the refund receipt.

## Sub-features
- The three stops and their saved answers
- A typed question, and asking again without a passage
- The refund: ask, confirm, sign the receipt
- Replay, when nobody asks
- English and Georgian, computer and phone

## How to get to it (user POV)
Open http://localhost:5183. Press a stop's name, then a question, or type one at the bottom left. The refund is the third question at Alpine.

## Driving it with harness/try
Preconditions: all four parts are running, and `npm ci` was run in `site`.

- **The stops:** `harness/heavy harness/try site-stops`. Trail, Alpine and Summit have three questions each, an answer opens its passages, Escape closes the card.
- **Typing:** `harness/heavy harness/try site-typed site-typed-georgian`. Delivery to Batumi is $5 in both languages; the first also asks again without a passage.
- **The refund:** `harness/heavy harness/try site-refund`. The card asks about $159, a receipt for $159 comes, a swipe signs it, and the shop's words arrive.
- **Replay:** `harness/heavy harness/try site-replay`. A saved question appears within 30 seconds and its answer opens.
- **Languages:** `harness/heavy harness/try site-languages`. The choice survives a reload.
- **The keyboard alone:** `harness/heavy harness/try site-keyboard`. Enter opens a stop, its question and the receipt; Escape gives the keyboard back.
- **Four window sizes:** `harness/heavy harness/try site-sizes`. From a phone to 3440 wide, no name lies over another, the title or the card. Look at the pictures.
- **Lost answers:** `harness/heavy harness/try site-lost-answers`. With the saved answers missing, the card says so and "try again" works.
- **A phone:** `harness/heavy harness/try site-phone`. Nothing sticks out sideways. Look at both pictures.

## Gotchas
- The stops' answers are saved ones. Only typed questions and the refund ask a model, unless the address has `?ask`.
- Today's numbers and other visitors' lights come from the published site's counters, so they are absent here: see [public-site.md](public-site.md).
- The mountain needs WebGL. The journeys use the installed Chrome with the Mac's graphics; Playwright's own browser draws it far too slowly.
