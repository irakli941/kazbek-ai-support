# A limit on requests that ask no model
Status: tested live (23 Dec 2026, 00:50 Tbilisi, on the published site, by script). 330 quick requests to `/api/agent/people` got 243 answers, then 87 refusals. The page and the dashboard kept loading, and 65 seconds later the address answered again. With the owner's pass, 330 of 330 were answered. The order agent answered a question as before, and a 9 KB message was refused with 413

The live site has hourly limits and $0.50 a day for whatever asks a model. The other addresses had none: the list of customers, the order agent's page that is asked every second, the day's numbers. A script could ask them without end. Each such request starts a Worker, and most also wake a Durable Object, and past the paid plan's allowance that is billed.

## How it works
1. The site's Worker counts every request that reaches it, for each visitor, before it does anything else: 240 a minute. The counter is Cloudflare's rate limiting binding, set in `site/wrangler.jsonc`.
2. A visitor is their address. An IPv6 address counts by its first 64 bits, as in the hourly limits, because a home has all the ones behind them.
3. Past it the answer is 429 with `Retry-After: 60` and "demo limit reached", which the page already knows how to show. A page that is waiting for the order agent looks again by itself, and the day's numbers stay as they were.
4. Whoever has the owner's pass is not counted.
5. The page's own files are not counted. Cloudflare serves them without starting the Worker, at no cost. An address with no file behind it does start the Worker, so it counts.
6. A message to the order agent over 8 KB, or of no stated length, is refused before anybody reads it.

## Rules it must follow
- The counter being down lets requests through. The hourly limits and the day's dollars still hold.
- It keeps nothing of ours: the count is in Cloudflare's memory for a minute.

## Settled while grilling
- **Why 240?** The page asks once a second while the agent works, so 60 a minute, and once a minute for the numbers. 240 leaves room for three people at work behind one address.
- **Cloudflare advises against counting by address, because many people can share one.** There is no sign-in, so there is nothing else to count by, and 240 leaves that room.
- **Why not count in our own Durable Object, exactly?** Each count would be a request to that object, which is one of the things that cost money here. The binding is asked in the same place, and its page names no price.
- **Is it exact?** No. Each of Cloudflare's places counts apart, and may let some more through. It has to stop a script, not to bill by it.
- **What does it leave open?** Many networks at once. At $0.30 for a million requests at the Worker and $0.15 at the Durable Objects, 240 a minute from one address for a whole month is about 10 million, which is what the paid plan includes for Workers.
- **Which hard blocks does this need?** None new.

Sources, read on 23 Dec 2026: [rate limiting binding](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/), [prices](https://developers.cloudflare.com/workers/platform/pricing/).

## Done when
Live, without the pass: a burst on `/api/agent/people` gets 200 and then 429, the page itself still loads, and a minute later the address answers again. With the pass, the same burst gets no 429. Written down with the date.
