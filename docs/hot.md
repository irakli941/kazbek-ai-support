# Where work stands
Updated: 23 Dec 2026

One line per piece of work, with a link to the rest. Replace lines; history goes in the log.

## Now
- Phase 1, the chatbot ([chatbot/README.md](../chatbot/README.md)), on `main`: tested live and reviewed on 21 Dec 2026.
- Phase 2, the order agent ([agent/README.md](../agent/README.md)), on `main` since 21 Dec 2026, reviewed. Measured on 90 held-back plays ([agent-evals](specs/agent-evals.md)).
- Phase 3, quality and cost ([quality/README.md](../quality/README.md)), on `main` since 21 Dec 2026: tested live and reviewed. Needs `GATEWAY_URL`. Dashboard: port 8330; [its public copy](specs/public-dashboard.md) is live.
- The demo site ([site/README.md](../site/README.md)): the moving Mount Kazbek is on `main`, black and white, and [online](https://kazbek.iraklishelia941.workers.dev) since 21 Dec 2026 ([how](runbooks/deploy-the-site.md)). [Three stops to the summit, three questions each, and one card](specs/demo-site-lights.md) are public since 22 Dec with typing, today's numbers and the refund, for at most $0.50 of AI a day. [Faster](specs/demo-site-speed.md) since 21 Dec. [Scroll to the results](specs/scroll-to-results.md): public since 23 Dec.
- The identity ([store/brand/README.md](../store/brand/README.md)): black and white, one orange, no green. On every page. The shop is Kazbek.
- [READMEs](specs/readmes.md): filmed and drawn, tested live on github.com, 23 Dec 2026. A page that changes gets its film again ([how](runbooks/record-the-readme-films.md)).
- istack v0.4.1. The `verify` skill plays every feature in Chrome (`harness/try`), 23 Dec 2026.
- The public repo ([ADR 0018](adr/0018-the-public-repo-is-a-copy-without-history.md), [spec](specs/public-copy.md)): a copy of `main` without history. [Work is in the private repo](adr/0021-the-private-repo-is-the-workshop-again.md). Claude refreshes the copy since 23 Dec 2026 ([how](runbooks/publish-the-public-copy.md)).

## Next
- The measurement run, `harness/overnight`: built ([spec](specs/overnight-run.md), [how](runbooks/run-the-measurement.md)). The [model comparison](decisions.md) is done, 22 Dec 2026: the chat runs Inkling 2 Small, the agent DeepSeek V4.1 Flash. Both live. Other steps left.

## Watch out
- Inkling thinks before it answers: about 1 in 40 answers takes over 8 seconds. Past 12 the chat asks DeepSeek, then Gemma.
- The judges miss a wrong "yes" or "no" (4 of 30 caught). Next: let them see the question, [measured on a fresh set](specs/quality-judges.md).
- Blocked: pushes to `main`, merges outside `istack merge`, reading `.env`, making a repo, and the owner's other connected accounts ([ADR 0009](adr/0009-hard-blocks-for-this-project.md)).
- Heavy jobs: `harness/heavy`, one at a time ([ADR 0010](adr/0010-one-heavy-job-at-a-time.md)).
- `gemini-3.5-flash-lite` allows 500 requests a day for all parts. The run needs three such days.
- The Gemini key is in `chatbot/.env`, which git ignores. Its large Flash model is sometimes overloaded (503).
