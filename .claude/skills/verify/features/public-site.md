# The published site

What exists only on https://kazbek.iraklishelia941.workers.dev: the saved test results beside the mountain, today's numbers, and the limits for each visitor.

## Sub-features
- The switch between the mountain and the test results
- Today's numbers
- Limits for each visitor

## How to get to it (user POV)
Open the address. "Test results" is at the top; today's numbers stand under the page's words once something happened that day.

## Driving it with harness/try
Preconditions: none on this computer. The site was deployed from the version you mean to try (`docs/runbooks/deploy-the-site.md`).

- **Test results and back:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-results`. The results open and "Mountain" leads back to the page as it was left, in the language chosen meanwhile.
- **Today's numbers:** `harness/heavy harness/try --site https://kazbek.iraklishelia941.workers.dev public-numbers`. The row shows exactly when there is news.
- **Any page journey:** the `site-` ones take `--site` too. `site-typed`, `site-typed-georgian`, `site-refund` and `site-keyboard` spend from the visitors' $0.50 a day, so run one of them, once.

## Gotchas
- The published site allows 10 questions an hour for each visitor. "Come back later" on the card is that limit, not a fault.
- Its AI budget is shared with real visitors. Try locally first.
- The limit on requests (240 a minute) is tried by script only when its code changes: `docs/specs/request-limit.md`.
