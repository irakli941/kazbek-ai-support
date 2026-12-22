# Where work stands
Updated: 22 Dec 2026

One line per piece of work, each with a link to the page that has the rest. Replace lines, don't add a history: that is what the log is for.

## Now
- Phase 1, the chatbot ([chatbot/README.md](../chatbot/README.md)), on `main`: tested live and reviewed on 21 Dec 2026.
- Phase 2, the order agent ([agent/README.md](../agent/README.md)), on `main` since 21 Dec 2026, reviewed. Left: the final run's numbers ([agent-evals](specs/agent-evals.md)).
- Phase 3, quality and cost ([quality/README.md](../quality/README.md)), on `main` since 21 Dec 2026: tested live and reviewed. Needs `GATEWAY_URL`. Dashboard: port 8330; [its public copy](specs/public-dashboard.md) is built.
- The demo site ([site/README.md](../site/README.md)): the moving Mount Kazbek is on `main`, black and white, and [online](https://kazbek.iraklishelia941.workers.dev) since 21 Dec 2026, with stars and tonight's moon ([how](runbooks/deploy-the-site.md)). [Three stops to the summit, three questions each, and one card](specs/demo-site-lights.md) are public with saved answers since 22 Dec; typing and the order agent stay at `?ask`. [Faster](specs/demo-site-speed.md) since 21 Dec.
- The identity ([store/brand/README.md](../store/brand/README.md)): black and white, one orange, no green (owner's yes: 21 Dec 2026), with tier colours and gear drawings. Every page has it. The shop is Kazbek.
- [READMEs](specs/readmes.md): tested live; practice numbers.
- The public repo ([ADR 0018](adr/0018-the-public-repo-is-a-copy-without-history.md), [spec](specs/public-copy.md)): a copy of `main` without history. Built. Left: the owner's first publish ([how](runbooks/publish-the-public-copy.md)).

## Next
- The live chat: at `?ask` since 22 Dec 2026, capped at $0.50 a day; the order agent and [live numbers](specs/live-numbers.md) next.
- The measurement run, `harness/overnight`: built ([spec](specs/overnight-run.md), [how](runbooks/run-the-measurement.md)). The full run waits for the site, its "goes public" steps for Cloudflare, the blind grading for both.

## Watch out
- Gemma on Cloudflare sometimes takes longer than 12 seconds. Then the gateway asks the next model, and GLM last.
- The red team's saved run is older than the chatbot's reply check, and reused replies have no saved run. The measurement run makes both ([roadmap](roadmap.md)).
- `istack check` needs `cd site && npm ci` once in a fresh worktree.
- Blocked for Claude here: pushes to `main`, reading `.env`, publishing, and the owner's other connected accounts ([ADR 0009](adr/0009-hard-blocks-for-this-project.md)).
- Heavy jobs go through `harness/heavy`, one at a time ([ADR 0010](adr/0010-one-heavy-job-at-a-time.md)).
- `gemini-3.5-flash-lite` allows 500 requests a day for all parts. The run needs three such days.
- The Gemini key is in `chatbot/.env`, which git ignores. Its large Flash model is sometimes overloaded (503).
