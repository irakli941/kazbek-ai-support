# The published site

What exists only on https://kazbek.iraklishelia941.workers.dev: the saved test results beside the mountain, today's numbers, and the limits for each visitor.

## Sub-features
- The test results under the mountain: by scrolling and by the switch
- Today's numbers
- Limits for each visitor

## How to get to it (user POV)
Open the address. Scroll down for the test results, or press "Test results" at the top; today's numbers stand under the page's words once something happened that day.

## Driving it with harness/try
Preconditions: none on this computer. The site was deployed from the version you mean to try (`docs/runbooks/deploy-the-site.md`).

- **Scrolling down and back:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-scroll`. On a computer in English and on a phone in Georgian: nothing of the results is loaded before the scroll, a reload stays at the same height, and nothing sticks out sideways. Look at the pictures.
- **The switch and back:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-results`. The switch goes down to the results, a light opens its answers, and "Mountain" leads back up to the card as it was left, in the language chosen meanwhile.
- **Odd ways in:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-odd-ways`. A link straight to the results, a lost file, and a mountain that can't be drawn.
- **Today's numbers:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-numbers`. The row shows exactly when there is news.
- **Any page journey:** the `site-` ones take `--site` too. `site-typed`, `site-typed-georgian`, `site-refund` and `site-keyboard` spend from the visitors' $0.50 a day, so run one of them, once.

## Gotchas
- These three also run on the build on this computer: `cd site && npm run build && npx vite preview --port 5190`, then `--site http://localhost:5190`.
- The published site allows 10 questions an hour for each visitor. "Come back later" on the card is that limit, not a fault.
- Its AI budget is shared with real visitors. Try locally first.
- The limit on requests (240 a minute) is tried by script only when its code changes: `docs/specs/request-limit.md`.
