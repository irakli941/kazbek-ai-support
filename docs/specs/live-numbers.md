# The live numbers and other visitors' lights
Status: tested live (22 Dec 2026: published. Answers, a refund, lights and the day's real cost came through on the live site)

Step 4 of [the demo site](demo-site.md). It needs [the live chat](live-chat.md) and [the live agent](live-agent.md) to be published to count anything.

## What people get
Around the mountain, four numbers for today: questions answered, refunds approved, things the checks stopped, and what the demo's AI cost, in dollars. They start at zero on the day the demo is published and go up as people use it. Other visitors' questions show as lights on the mountain, where the shop's page that answered them sits, a minute or so after they were asked. Nobody else's words show, ever.

## How it works
1. **Each Worker counts what it did,** in the same object that already holds its limits: the chat in its one object, the agent in its gate. No new store.
   - The chat counts an answer, a reply its check held back, and the cost.
   - The agent reads the new lines of a visit's log after each request and counts an answer ("answered"), a refund paid ("refund paid"), and what its rules stopped: a change the shop's rules refused, a repeated call, a limit. And the cost.
2. **A light is a help page and a time, nothing more:** the page of the best passage the search found (`returns`, `ship`, ...), that page's own title in its language, the passage's score and the cutoff the chat used, so the page places it at the height a typed question gets, and the time to the minute. The order agent's messages make no light: the stops already show it.
3. **The site's Worker answers `GET /api/live`** with both parts' numbers and the last 30 lights of the past day. It asks the two Workers at most once a minute for each copy of it that Cloudflare runs, and keeps the answer in memory meanwhile: Cloudflare's cache does nothing on a workers.dev address. The two answer `/api/live` only to the host names the site's Worker uses, which no visitor's request can carry, so nobody reaches the counters around the limits.
4. **The page asks `/api/live` once a minute** while it is open and shown, and draws the numbers and the new lights. The page's side is built by the demo-site thread, on this reply's shape.

## The reply
```json
{"day": "2026-12-23", "answered": 12, "refunds": 3, "stopped": 2, "dollars": 0.04,
 "lights": [{"page": "returns", "title": "დაბრუნება", "lang": "ka", "at": "2026-12-23T09:41Z",
             "score": 0.93, "refuse_below": 0.4}]}
```
The site's Worker checks what the two send: a count is a number of zero or more, a light has exactly these six fields, a page name of small letters, a title of at most 80 characters and a score between 0 and 1, or it is dropped. A part that isn't published or doesn't answer adds nothing: its numbers count as zero and the page says nothing about it.

## Rules it must follow
- **No made-up numbers.** Every number is a count of something that happened on the live demo, from zero. Our own eval runs go through other Workers and never count. A check of the published site itself does count, because it happens on the live demo.
- **"Stopped by the checks", not "attacks blocked".** On the live page we can't tell an attack from a mistake. A held-back reply or a refused change is a check that worked; calling each one an attack would be a number we made up. The red team's own numbers stay on the dashboard.
- **No visitor's words on the page, nor anything that points at a visitor.** A light carries the shop's own page name and title, which come from our files, never from what was typed. No address, no visit id, no order number.
- **The counts can't be pushed up from outside:** only the chat and the agent write them, and `/api/live` only reads.
- **A reply held back for a made-up amount** is one stop. The hand-over to a person after the second one adds none.
- **The dollars are the real sum, not whole cents.** An answer costs hundredths of a cent, so whole cents said $0 all day (found live, 22 Dec 2026). The page shows a sum under a cent as "<$0.01".
- **The day is UTC,** as the limits and the gateway count it.

## Edge cases
- Nobody has asked today: all four are 0 and the mountain has only its own three stops.
- The chat answered with no source, "I don't know": it counts as answered and makes no light.
- A light's page has no place on the mountain the page knows: the page leaves it out.
- The cache is a minute old: the numbers may lag a minute behind. That is said nowhere and matters to nobody.

## Settled while grilling
- **Why not count in the page, or in a third store?** The page can't be trusted to count, and a third object would mean every answer writes twice. The objects that hold the limits already see every request.
- **Why read the agent's log, and not add counting to the agent?** The log already writes each of these events in one place, and it can't be changed after the fact. Counting from it keeps the tested agent untouched.
- **Can the lights be used to find out what someone asked?** Only which help page answered a question a minute ago. With 30 lights and dozens of pages, that says nothing about any one person.
- **Which hard blocks does this need?** None new: it only reads what our own Workers counted.
- **Can it be tested before Cloudflare opens?** Yes: the counting has tests with scripted models, and a throwaway copy of both Workers shows the reply.

## Done when
On the published demo, a question asked in one browser shows as a light and in the numbers in another within two minutes, and a refund approved there adds one. Written down with the date.
