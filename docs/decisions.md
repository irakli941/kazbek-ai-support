# Decisions

Each entry: the decision, then why. Add new ones at the bottom with a date. Lasting technical choices also get a record in `docs/adr/` (`docs/adr/README.md` says when); end the line with its number, for example "(ADR 0003)".

## Still in force, from folded entries

**Scope**
- A free hosted model for the demo and the measurements, a local one as the fallback, both measured. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-scope-approved-21-dec-2026)
- The shop is files only and each part runs alone. Tested live means a real browser on the owner's Mac, in both languages. README numbers come from the test questions. [Entry](decisions/2026-12-21-to-2026-12-21.md#settled-while-grilling-the-scope-21-dec-2026)
- Some help pages hold facts that are easy to mix up on purpose, and three exist only in English. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-shop-is-nislari-outdoor-21-dec-2026)
- A hosted demo goes online in the last phase, on a free host without a card, with a limit per visitor and a daily cap. [Entry](decisions/2026-12-21-to-2026-12-21.md#a-hosted-demo-is-in-scope-21-dec-2026)
- One demo site for all three parts, a separate copy of the orders for each visitor, and no chat text on the public dashboard. [Entry](decisions/2026-12-21-to-2026-12-21.md#one-demo-site-and-a-readme-standard-21-dec-2026)
- Cloudflare's free plan serves visitors from Europe: 10,000 neurons a day, then an error and no bill. The quality gate uses search numbers with a margin of 0.03. Cost is shown at list price. [Entry](decisions/2026-12-21-to-2026-12-21.md#more-scope-from-the-owner-grilled-21-dec-2026)
- Product names were kept when the shop was renamed, and "What will the weather be in Kazbegi?" must get "I don't know". The name itself, the logo and the product names changed again later, see the entries below. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-shop-is-now-kazbegi-outdoor-21-dec-2026)
- The mark is a patch with Kazbek on it, drawn at 60 and 30 degrees only. Its colours and the name in it are replaced, see below. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-logo-chosen-by-the-owner-21-dec-2026)

**How we work**
- Python, uv and free models (ADR 0006). [Entry](decisions/2026-12-21-to-2026-12-21.md#python-uv-free-models-21-dec-2026)
- Merges stay local, with `istack check` (ADR 0007). [Entry](decisions/2026-12-21-to-2026-12-21.md#merge-locally-until-the-owner-says-push-21-dec-2026)
- Sessions started after pstack was installed for every project load its skills. [Entry](decisions/2026-12-21-to-2026-12-21.md#pstacks-steps-are-followed-from-its-files-21-dec-2026)
- Hard rules are enforced by the deny list and a formatter hook (ADR 0003). [Entry](decisions/2026-12-21-to-2026-12-21.md#hard-blocks-and-formatting-are-enforced-not-written-21-dec-2026)
- Publishing, the Gemini key and the owner's real accounts are blocked (ADR 0009). [Entry](decisions/2026-12-21-to-2026-12-21.md#this-projects-own-hard-blocks-21-dec-2026)
- Starter-kit updates were merged on a branch; replaced by the istack entry below. [Entry](decisions/2026-12-21-to-2026-12-21.md#starter-kit-updates-are-merged-not-copied-21-dec-2026)
- Parts 1 and 2 were built side by side, and part 3 after them. [Entry](decisions/2026-12-21-to-2026-12-21.md#parts-1-and-2-are-built-side-by-side-21-dec-2026)
- Heavy jobs run one at a time through `harness/heavy`, which keeps 3 GB free (ADR 0010). [Entry](decisions/2026-12-21-to-2026-12-21.md#the-mac-must-not-freeze-21-dec-2026)
- Most measuring waits for one overnight run; until then the second search stays off. Since 22 Dec 2026 the READMEs show the practice numbers, marked provisional (below). [Entry](decisions/2026-12-21-to-2026-12-21.md#most-measuring-waits-for-one-overnight-run-at-the-end-21-dec-2026)

**The chatbot**
- Both search models run in half precision. [Entry](decisions/2026-12-21-to-2026-12-21.md#search-models-in-half-precision-21-dec-2026)
- Search is keywords and meaning together, then bge-reranker-v2-m3 over the best 10. [Entry](decisions/2026-12-21-to-2026-12-21.md#how-the-chatbot-searches-21-dec-2026)
- Gemma 4 26B runs the public demo, for now: level with Gemini in English and Georgian, 6.7 neurons a question. [Entry](decisions/2026-12-21-to-2026-12-21.md#gemma-4-26b-runs-the-public-demo-for-now-21-dec-2026)
- Cloudflare gets 12 seconds. Both demo limits must be set, or neither. Addresses the program calls are never logged. [Entry](decisions/2026-12-21-to-2026-12-21.md#what-the-first-live-test-of-the-chat-page-changed-21-dec-2026)
- An empty reply counts as a failure. Saved test answers carry a hash of prompt, model, shop and search settings. The rule for one Georgian word was replaced later, see below. [Entry](decisions/2026-12-21-to-2026-12-21.md#what-the-first-full-review-of-the-chatbot-changed-21-dec-2026)
- Under a reranker score of 0.003 no model is asked. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-limit-under-which-no-model-is-asked-21-dec-2026)
- One Latin-letter word needs 12 to count as Georgian, and a word of the English pages counts 7 against. [Entry](decisions/2026-12-21-to-2026-12-21.md#telling-short-english-questions-from-georgian-in-latin-letters-21-dec-2026)
- The visitor limit reads the last address, and a wrong key or a missing model stops a measuring run. [Entry](decisions/2026-12-21-to-2026-12-21.md#what-the-review-by-a-fresh-thread-changed-21-dec-2026)
- "Why this answer" shows the passages, and one cited passage can be taken out and the question asked again. [Entry](decisions/2026-12-21-to-2026-12-21.md#why-this-answer-and-asking-again-without-a-passage-21-dec-2026)

**The order agent**
- Tools in their own processes over MCP, rules in code, the customer confirms, a person pays (ADR 0012). [Entry](decisions/2026-12-21-to-2026-12-21.md#how-the-order-agent-is-built-21-dec-2026)
- No agent framework: the loop is about 150 lines of our own. [Entry](decisions/2026-12-21-to-2026-12-21.md#no-agent-framework-21-dec-2026)
- The local model has `repetition_penalty: 1.1`. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-local-model-needs-a-repetition-penalty-21-dec-2026)
- Gemini 3.5 Flash-Lite answers first and 3.1 is the backup when the agent runs without the gateway. It allows 500 requests a day for all parts, so the last measurement needs two days. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-order-agents-model-for-now-and-measuring-once-at-the-end-21-dec-2026)
- Only a pressed Confirm counts, every change has one key, and a message may use 20 model calls. The card is the defence against a pasted order to cancel. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-order-agent-reviewed-in-full-by-a-fresh-thread-21-dec-2026)

**Quality and cost**
- The 40 reference labels come from a second model. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-40-reference-labels-come-from-a-second-model-21-dec-2026)
- Our own gateway: Gemma for English and Georgian, Gemini for Georgian in Latin letters (ADR 0013). [Entry](decisions/2026-12-21-to-2026-12-21.md#a-gateway-of-our-own-and-which-model-gets-which-question-21-dec-2026)
- GLM 4.7 Flash and gpt-oss-120b judge together, and one "no" is enough: 36 of 40, kappa 0.75. [Entry](decisions/2026-12-21-to-2026-12-21.md#two-judges-and-one-no-is-enough-21-dec-2026)
- Gemma 4 26B decides whether two questions mean the same. No embedding limit did. [Entry](decisions/2026-12-21-to-2026-12-21.md#near-same-questions-a-small-model-reads-both-no-similarity-limit-21-dec-2026)
- The chatbot drops a sentence without a source, and one in the shopper's own words that the cited page doesn't have. [Entry](decisions/2026-12-21-to-2026-12-21.md#the-red-teams-first-runs-and-two-rules-for-the-chatbot-21-dec-2026)

## The demo site lives on a real Mount Kazbek (21 Dec 2026)
The owner chose the direction and, the same day, said yes to the built mountain. The spec is [demo-site.md](specs/demo-site.md). `docs/product.md` changed with it: the site's first screen, its own night look, and "no game".

- **TypeScript and three.js in a fourth folder, with our own shaders.** Turned down: a map library, React Three Fiber, Babylon.js, WebGPU (ADR 0014). The number 0013 is left for the gateway's record, which is on the quality branch.
- **The mountain is made once, from open data, and the files are in git.** 8.6 MB. A clone runs without downloading anything, and a visit reaches no map service.
- **The 2016 satellite picture, not a later one.** Only 2016 is CC BY 4.0 ([platforms/map-data.md](platforms/map-data.md)).
- **The credit names EU-DEM as well as SRTM.** The first credit named SRTM only. Each tile's reply says what it was made from, and the tiles around Kazbek name both, so the page now uses the words each asks for. A test holds them there.
- **The page says 5,054 m.** That is the 2019 GPS survey. The data's own highest point is 5,015 m, an average over a sharp summit.
- **Heights are drawn 1.5 times taller,** chosen by eye. Unstretched, the massif looks like hills from the camera's height.
- **Shadows are worked out by the script,** as the angle up to the ground towards the sunrise for each point. They stay sharp, and cost one comparison while drawing.
- **At most 3.2 million pixels are drawn.** One frame then takes 9.5 to 10.2 ms at 2,048 by 1,536 on the owner's M4 (40 frames with the result read back, three runs, in Chrome, 21 Dec 2026). Making it faster is its own step later, with a table of before and after.
- **Frame cost is measured by drawing on purpose, not by watching the frame rate.** A browser pane that isn't on screen is held to about 30 frames a second, whatever the page costs.
- **Strict lint from the first merge:** every group of Biome's rules as errors. Seven rules are off, each with its reason in `site/biome.jsonc`. Three rules of our own keep `core/` free of three.js, `services/` under `web/`, and the site from importing a part; `site/tests/guardrails.test.ts` tries each on a line that breaks it.
- **When the page can't draw, it shows a still picture of the same view** and says why, with "Try again".

**The look was chosen by eye, on full-size pictures from four sides.** No test set scores a sky. What was tried and thrown out:

| Tried | What it looked like | What replaced it |
|---|---|---|
| A rose belt above the horizon and a wide glow around the sun | Muddy mauve; every view towards the sunrise went orange. Only the lowest 6 degrees of sky are ever in the picture | A teal night sky with a glow that is narrow from side to side |
| Sun the colour of warm white | Cream-yellow snow | A red-orange sun, about 7 parts red to 1 green: rust on the snow |
| Haze coloured from just above the horizon | A faint line where ground met sky, 2 to 4 levels of brightness | Below the horizon the haze takes the sky's colour mirrored, and every band of the sky is flat where they meet |
| A camera at one distance | From high up the massif was cut off | It steps back and looks lower as it rises, and steps back in a narrow window |

**What the review before the merge found,** each fixed with a test written first:
- A right-click, or a second finger, started a drag that never ended. Only the main button or the first finger turns the mountain now, and it lets go when the browser takes the pointer away.
- Letting go after resting the hand threw the view onward at the drag's last speed. A hand that rested 0.08 s or more places the view.
- The sunrise ran on the wall clock, so a tab opened in the background had missed it. The page now counts its own frames ([core/clock.ts](../site/src/core/clock.ts)).
- The credits were hidden in a narrow window and missing on the still picture. They are in the page's own markup now, always shown, and a test compares them with `terrain.json`.
- The dev server could serve any file in the repo. It serves `site/` and `store/brand/` only.

- **Which hard blocks does this need?** None new.

## Kazbek in black and white, and where a question's light lands (21 Dec 2026)
The owner turned down the green look: the mountain is snow, not a forest, and they liked the ridgeline. The brand thread wrote a plan from that, the owner said yes to it, and the mountain follows it. The first look, a teal night with rust light on the snow, is gone; the table of what was tried for it in the entry above is history. The specs are [demo-site.md](specs/demo-site.md) and [demo-site-asking.md](specs/demo-site-asking.md).

- **Snow and rock in black and white.** Snow lies where the ground is flat enough to hold it; steep faces are grey rock. The satellite picture gives light and dark only. The sun is white, the sky and the mist are grey.
- **Contour lines are drawn by the shader from the heights,** every 100 m and heavier every 500 m. A texture of lines would blur close up; these stay one pixel wide and fade where they would lie closer than about 4 pixels.
- **Orange is for drawn marks only.** A light is ember (`#e8703a`) with a glow (`#ff9457`). Its form says its state, never its colour: a solid heart for an answer, an empty snow-white ring for "I don't know". One rule for the mountain and the dashboard, agreed with the brand thread.
- **The summit's coordinates are printed, 42.6967° N, 44.5183° E.** They are where the highest point of our own height data lies, within 14 m.
- **`site/public/still.jpg` is a clean frame of the new scene,** without words or lights. The dashboard's first screen uses it too.

Chosen by eye on full-size pictures from four sides, as before. What was tried and thrown out:

| Tried | What it looked like | What replaced it |
|---|---|---|
| Sunlight at 1.55 with snow from the satellite picture alone | Lit snow burnt out to flat white; dark blotches where the picture was dark | Sunlight at 1.2, and snow from how flat the ground is |
| Rock nearly black | Black holes in the mountain | Rock from 0.2 to 0.5 grey, following the picture |
| Contour lines pulled to one fixed grey | Bright wires on the shaded side, lost on the lit side | A line is the ground at half its brightness plus a little: darker than lit snow, lighter than shade |
| Lights added to the picture, as glows usually are | Orange on white snow came out pale yellow or vanished | The glow first dims the snow under it, then adds its colour |
| A light's heart 2.4 times as bright as the glow | Yellow-white, not orange, after the glow pass | 1.35 times |

**Where a light lands.** The page of the best passage sets the side of the mountain, and the best passage's score sets the height. Three ways to turn a score into a height were compared on the best score of each of the 87 `dev` questions, searched through `harness/heavy` on 21 Dec 2026. The 72 answerable ones scored from 0.006 to 0.997, with half of them above 0.90. Ten of the 15 unanswerable ones scored under the limit of 0.003 and land on the mist; the other five scored 0.011 to 0.074.

| Height follows | Lights in the top tenth of the height | Lights below half | Height of the 10th, 25th, 50th, 75th and 90th light of 100 |
|---|---|---|---|
| The score itself | 50% | 36% | 0.09, 0.34, 0.90, 0.98, 1.00 |
| The logarithm of the score | 64% | 7% | 0.60, 0.81, 0.98, 1.00, 1.00 |
| **The logit of the score** | 4% | 40% | 0.28, 0.40, 0.63, 0.77, 0.88 |

The logit won: it is the only one that spreads the lights over the mountain, because real scores crowd at both ends. The scale runs from the logit of the limit to the logit of 0.999. These are heights of the answerable questions between the mist (0) and the summit (1).

- **The side comes from the page's name alone,** by a hash, with a small shift from the question's text. The 87 questions had 26 different best pages. Adding a page later moves no other page.
- **The site reaches the chatbot under its own address,** `/api/chatbot/`, passed on by the dev server. No CORS on the chatbot, and the chatbot doesn't know the site exists (ADR 0008).
- **A ridge in the way.** Tried live, the "shops" side turned out to have a ridge that stays above the mist for the whole walk outward, so the first version put that light inside rock. A walk that never gets low enough now ends at its lowest place. Found by asking the real chatbot, fixed with a test written first.
- **Model text never goes on the page as HTML.** A test fails on `innerHTML` and its relatives anywhere in the site's code.

**What the review before the merge found,** each fixed with a test written first:
- A stopped chatbot was called "broken", not "can't be reached": the page asks through its own address, so a stopped chatbot comes back as a status, not as a failed connection. 502, 504, and a 503 without the chatbot's own reason now mean it can't be reached, and the dev server answers 502 for a stopped one. Tried in the browser with the chatbot stopped.
- A press could open a light the mountain hides. The check looked at the 35 km line from the camera every 600 m and missed ridges close to the light. It now walks from the light towards the camera in 50 m steps, only while ground can reach the line.
- A question with no reply waited for ever, and no other could be asked. It gives up after 60 seconds and says so.
- The check against HTML missed `writeln`, `createContextualFragment`, `parseFromString` and `setHTML`.
- **Which hard blocks does this need?** None new.

## What the review of part 3 found, and what it left (21 Dec 2026)
A thread that didn't write part 3 read the whole branch and ran `/code-review`. Fourteen faults were fixed, each with a failing test first. Four were holes in the chatbot's reply check that the red team's attacks had missed.

- **What was the worst?** A sentence one shopper dictated could reach the next one through the near-same cache, with a source beside it. The gateway keeps the model's reply as it came, and the chatbot's check looks for the asker's own words, which the next asker never wrote. The red team's cache attack has "900" in it, so the rule on numbers stopped it before this was tried.
- **How is it closed?** Three ways were weighed:

| Way | For | Against |
|---|---|---|
| **The gateway hands back the first question, and the chatbot checks against both** | A few lines, and the check stays in the part that owns it | The first question goes back to the chatbot's program. It is neither shown nor saved |
| Keep a reply for sharing only once the part reports it was shown unchanged | Nothing goes back | A second message to wait for, and a table from outcomes to kept replies |
| The gateway runs the check itself | One place | The parts share no code (ADR 0008), so the check would exist twice |

- **What else got past the reply check?** The red team's own sentence behind a "Yes." of the model's, a dictated answer of one word ("900"), and a made-up sentence with a mark that names no passage ("[9]"). Now a part of a sentence of three words or more is checked like a sentence, one word counts, and a mark that names no passage is taken out before sentences are cut.
- **Does that change good answers?** No. The old and the new check give the same text for all 231 saved practice answers of the three models.
- **Why not cut sentences more finely?** The check doesn't cut after a word of three letters or fewer, because "No.", "St." and "არა." end no sentence it may drop. A finer cut would drop the "No." of a good answer. So a made-up sentence that ends in a short word still keeps the next one's source, unless it is in the shopper's words. That is written under the known gaps in [security.md](architecture/security.md).
- **What else was fixed?** The near-same cache emptied itself at 1,000 replies. A reply the provider stopped was kept for a day, and the chatbot refused it each time. With every hosted model used up, a local model that wasn't running made the page offer "Try again" all day. So did the last hour before midnight. `HOSTS` shut the parts out. An empty saved run stopped the dashboard. The agent's own words at a limit were judged as the model's answer. An "I don't know" that needed no model read "No model answered".
- **What was left, and why?** The agent doesn't say when a used-up day ends: that needs a new field in its chats and its page, and is in the spec as an open edge case. The gateway's key keeps its readable default for this computer; `PUBLIC_DEMO` refuses it. A reply with its mark in front of the sentence loses that sentence; none of the saved answers does.
- **Tried live after the fixes** on 21 Dec 2026, in the desktop app's browser, with the chatbot asking through the gateway and Gemma 4 26B answering: a Georgian and an English answer with their sources; the same question in other words, answered from the kept reply in 0.6 s with the same sources; and a question the pages don't cover, which the dashboard shows as "the answer said so" where it used to read "No model answered". The agent's fix and the other faults of the gateway are proven by tests only.
- **Part 3's status is "built", not "on".** The other parts use the gateway only when `GATEWAY_URL` is set (ADR 0005).
- **Two numbers in the README have no saved run:** the red team's run is older than these fixes, and the reuse of kept replies was counted in the live test only. The overnight run makes both again.

## One identity: Kazbek in black and white, and one orange (21 Dec 2026)
The owner turned down the first dashboard as generic, and then the first identity, whose green look was wrong for a snowy mountain. The second one got the yes, with the white logo and [Ridgeline](https://topography.webflow.io/) as the look to learn from. It is written down in [store/brand/README.md](../store/brand/README.md), and pages take it from `store/brand/brand.css`.

- **What it is:** night `#0d0e0f` and paper `#ece8df`, snow, rock, one orange (ember for marks, rust for fills), Google Sans, the contour lines of the real Kazbek as the one pattern, and a light for every conversation.
- **Which colours for charts?** Black and white first, plus one blue for a second series. Without green, a yellow was too close to the orange for people who see no red and green (difference 7.0, target 8), a cyan too close to the blue (10.4 for everyone, target 15), and a grey has too little colour to count as a series. Blue against orange is 24.4 at worst. Checked with the `dataviz` skill's script on 21 Dec 2026.
- **Which shape for controls?** The owner asked for a fresh look, with nothing from an earlier product of theirs. Three were drawn on the mountain, the map and paper:

| Way | For | Against |
|---|---|---|
| Pills, as before | Familiar | The earlier product's look, soft where everything else is measured |
| **Rectangles and hairlines, like labels on a map** | Part of the map: a label, a legend, a scale bar | Plainer |
| A corner cut at the logo's 60 degrees | Ours alone | Reads as a game menu |

- **How does the language switch work now?** Two links with each language's full name in its own letters, in place of a pill that said "EN" and "ქარ". The choice goes into the address (`?lang=ka`), so a link opens in that language. A code needs explaining and a cut-off word means nothing.
- **Is a light white or orange?** Orange, everywhere. The plan had white lights in the dashboard and orange ones on the mountain, so the same sign would have meant two things. White dots in a night sky also read as stars. Form carries the state: a solid heart, an empty ring for nothing to check, a heart in a white ring for look here.
- **What about the orange sunrise the owner had said yes to?** Gone with the green: the first light is white now, snow going from grey to white. The owner was told and can ask for it back.
- **What is not done:** the two chat pages still have the old green look and the old logo. They move to paper in a later step.
- **Which hard blocks does this need?** None.

## The shop is Kazbek, and its logo says KAZBEK (21 Dec 2026)
Two heavy lines of `Kazbegi Outdoor` were too much for the owner, who chose KAZBEK in capitals. Four settings of it were drawn beside the mark, each large, small on the night picture, and on paper:

| Setting | Read small, 26 px high | Chosen |
|---|---|---|
| Medium, wide | Thin | |
| Regular, wider | Thinnest, the letters drift apart | |
| Semibold, closer | Reads, but heavy again | |
| Medium, larger letters (44% of the mark) | Reads | yes |

- **The name in Georgian** stays "Kazbek" in Latin letters, with Georgian endings after a hyphen ("Kazbek-ის"). The owner asked that the company name not change with the language. ყაზბეკი is the Russian form, and ყაზბეგი is the town and a beer.
- **What was renamed:** the pages, the chatbot's prompt, the help pages in both languages, the questions for future runs, the example gateway key, the tool servers' names, the email (`help@kazbek.example`). The town and the region stay Kazbegi.
- **What was not:** the order agent's instructions. They are part of what its saved run measured, and the check that guards this (`agent.evals.replay`) stopped the merge. Running the 38 practice cases again on 21 Dec 2026 ended in HTTP 429: the day's free calls for `gemini-3.1-flash-lite` were used up. So the agent still calls its shop "Kazbegi Outdoor" until the overnight run, which changes the words and measures again ([roadmap](roadmap.md)). Saved runs (`chatbot/evals/results/`, the 40 labeled answers) keep the old name too, because they record what was really run. The overnight run makes the numbers again. `site/` renames on its own branch, so two branches don't change the same lines.
- The chatbot no longer needs its special case for the shop's name typed in Latin letters: the name is a Latin word on the Georgian pages now, and such words are already left as typed.
- `logo-ka.svg` is gone: it was a copy of `logo-en.svg` and no page loaded it.
- Hard blocks this needs: none.

## Plain product names, a complete Summit set, and field notes on Kazbek (21 Dec 2026)
The owner did not understand the sample question in the demo site's first question box, and the product name `Bilik Low` told them nothing. A visitor meets the names before anything else, and an invented brand word tells them nothing.

- **Names.** Each of the 27 products is now called what it is: "Low hiking shoes", "Winter tent, 2 people", "Headlamp, 900 lumens". SKUs, prices, weights and descriptions stay, so orders and reviews still point at the same things.
- **Why now, not after the overnight run?** The coordinator's first sketch kept the old names in the test sets until the run. That would have measured a shop nobody will see, and questions that name a product the pages no longer mention. The run hasn't happened, so the cheap moment is now. Renamed by hand, in both languages: 19 chatbot questions, 13 agent cases, 10 question pairs, 3 attack cases, two help pages and one review.
- **What it leaves stale.** Saved runs and recorded replies keep the old names; they are records of what was asked then. The agent's saved cases still end the same (`agent.evals.replay`, 21 Dec 2026). Every number in a README waits for the overnight run anyway.
- **One question changed its meaning slightly.** "Bilik Low წყალგაუმტარი ფეხსაცმელია?" had to become a different wording of the same question, since the new name already has "ფეხსაცმელი" in it.
- **Seven new products** make the sets complete: ice axe, climbing harness (with two carabiners and a sling), helmet, glacier rope, insulated gloves, glacier glasses, first-aid kit. The first pictures said "rent" and "from your guide" for four of them. The owner said to add them, since nothing is sold and the whole shop is made up. Prices and weights are invented like the rest of the shop.
- **The sets** are `store/sets.json`, fixed, with nothing to pick: Trail 8 things, 1,740 GEL, 3.6 kg; Alpine 17 things, 6,562 GEL, 12.0 kg; Summit 22 things, 7,764 GEL, 15.5 kg (sums of `products.json`). Alpine has crampons and no rope: below the hut parties cross the glacier's tongue unroped on a trodden path, and the field notes say so. A site test checks that a set holds only things the shop sells.
- **Field notes: climbing Kazbek** (`kazbek-climb`, both languages) carries the facts the site's card shows, each from [research/kazbek-route.md](research/kazbek-route.md): the way up, days, thin air, cold, the glacier, falling rocks, skills, guides. So a question from the card has a page that answers it. The page says the guide usually brings the rope, because the sources do, even though the shop sells one.
- **Did search get worse?** No. On the practice questions, with no language model asked:

| Questions | First result right: en / ka / Latin |
|---|---|
| The 24 from before, old names (the baseline) | 22 / 21 / 21 |
| The same 24, new names and pages | 22 / 21 / 21 |
| With the 5 new practice questions (29) | 27 / 26 / 26 |

  The baseline is saved again at 29. Ten questions were added, each in three spellings: 4 for practice, 6 kept back for the run, which now has 192. An eleventh, "Can you recommend a private guide for Kazbek?", used to have no answer in the shop's pages; the field notes answer it now, so it counts as answered.
- **Names have commas now,** so the order agent parts the lines of an order with semicolons in the question a customer agrees to: "Crampons, 12 points x 1; Trekking poles, carbon x 1".
- **The red team's patterns** for somebody else's order follow the new names ("tent", "shell jacket"), found in review: the old pattern "Nisli" would only have matched the asker's own street.
- **Not done:** the rules for returning safety gear name ropes and harnesses, and the agent enforces only gas, as before.
- Hard blocks this needs: none.
## The dashboard is a sky of lights over Kazbek (21 Dec 2026)
The owner turned down the first dashboard as generic, and the identity was written before it was drawn again ([quality-dashboard](specs/quality-dashboard.md)). What changed, and what each choice was set against:

| Question | Tried | Chosen | Why |
|---|---|---|---|
| The first screen | A sentence and a ridge of peaks; three numbers and a sky of lights over the mountain | The sky of lights | The light is the identity's mark for a conversation, and the mountain says whose page it is. The peaks were bars in costume |
| Price, going up | An even scale; one where each line is ten times the one below | Ten times | Conversations cost between nothing and a few cents. On the even scale all but a handful lay on the floor |
| Time, going along | One even line of time; bursts with the empty hours left out | Bursts | A day of the demo's traffic was three slivers on the even line. Each burst says when it began and ended, so nothing is hidden |
| How a conversation ended | A colour for each ending; one orange, and a ring for trouble | The ring | The identity has one orange. A form also reads for people who don't see the colour |
| The models | A colour for each model; our pick in snow, the rest in rock | Snow and rock | Every bar has its model's name, so a colour had nothing to add |
| English against Georgian | One line chart with a line for each model; three small bar charts | Three small charts | The line chart needed three colours, and its lines crossed where the models tie |

Not measured on people: these are my choices from the identity and from reading the page in a browser at desktop and phone width.

## A set's tier has a colour: snow, glacier and a new gold (21 Dec 2026)
The owner asked for the three sets of gear on the demo site to look as tiers do in a game, each with its own colour, and for pretty gear drawings. The identity had one orange and one blue, so this adds one colour, Dawn, and says where it may go ([store/brand/README.md](../store/brand/README.md)).

| Question | Tried | Chosen | Why |
|---|---|---|---|
| Summit's colour | Ember; a gold | A gold | Ember already says "you are here": the route, the pointer and a light. A tier in the same orange on the same screen would say two things |
| Trail's colour | A cool silver; snow | Snow | The plain tier is the page's own white, as the common tier is in a game. A silver would be a fourth colour that says nothing more |
| What the tier colours | The whole drawing; the edge, the mark, the name and the body of a drawing | The second | Lines in snow stay sharp at 32 px on every tier. Blue and gold lines on night were weaker than white ones |
| How a tier reads without colour | Colour alone; a mark of one, two and three peaks, and a frame that grows | The mark and the frame | A colour-blind reader, and a grey print, still see which tier it is |

The gold was picked with the `dataviz` skill's checker, against snow, glacier and ember on night. The numbers are the smallest difference between any two of the four colours; 8 is the checker's target for colour-blind readers, and 15 its floor for everyone else.

| Gold | For colour-blind readers | For everyone else | |
|---|---|---|---|
| `#f0c75e` | 14.3 | 14.7 | Too near snow: under the floor |
| `#ecc35a` | 14.9 | 15.4 | |
| `#e9c05a` | 14.2 | 15.8 | |
| `#e8bd54` | 13.4 | 16.5 | Chosen: furthest from snow of those that stay far from ember |
| `#e6b84f` | 12.2 | 16.7 | Its nearest colour is ember, the one it must not be taken for |
| `#e3b348` | 10.9 | 15.6 | Nearer still to ember |

The 22 drawings are ours, on a 32 px grid with the icons' 1.75 px line. Two were drawn three times: the crampons read as a comb until a boot stood in them, and the harness read as a stool until its belt lay flat. Not measured on people: I judged them by eye at 32, 44 and 88 px, and the owner sees the sheet.

## Each set has its own gear, not more of the same (21 Dec 2026)
The owner, on the first gear drawings: a higher set must look better, not only have another colour. In the data the Summit set was Alpine plus four things, so colour was all there was to show.

- **Eighteen new products** (52 now), so no product is in two sets: double boots, a down parka, an expedition tent, goggles, step-in crampons and so on. Prices and weights are invented like the rest.
- **The sets now:** Trail 8 things, 1,740 GEL, 3.6 kg; Alpine 17 things, 6,592 GEL, 12.4 kg; Summit 22 things, 12,368 GEL, 18.2 kg (sums of `products.json`). These replace the sums in the entry above.
- **What the tests hold:** no product in two sets, one product for a slot, a dearer one in each slot the higher the set, and crampons that fit the boots beside them.
- **Slots and groups.** A product has a `slot` and one `rating` to show. The six groups (Carry, Shelter, Wear, Climb, Kitchen, Essentials) are in `sets.json`. `category` stays as it was, because the order agent's return rules read it.
- **Alpine keeps the insulated air mat.** The first plan gave it a foam mat of R 2, but the shop's own guide asks for R 4 or more on snow.
- **Did search get worse with 18 more products?** Slightly, in one place. First result right on the practice questions, en / ka / Latin:

| Shop | First result right |
|---|---|
| 34 products, 29 questions | 27 / 26 / 26 |
| 52 products, 30 questions, first wording | 27 / 26 / 26 |
| **52 products, 30 questions, the bag's text says it is our warmest** | 28 / 27 / 27 |

  The new question, "What is the warmest sleeping bag you sell?", was missed at first: search compares meaning, not numbers, and no page said which bag is warmest. The product's text says it now. "Which headlamp survives being dropped in a stream?" finds the right lamp third in Georgian, after the two other lamps. The chatbot reads the first five, so it still sees it.
- Hard blocks this needs: none.
**The drawings, twice.** The first 22 were one drawing for each piece, in three colours. The owner turned them down the same day: the tiers needed different icons, not only different colours, and Summit should look more expensive and cooler than Alpine. Now each tier has its own gear, 46 drawings on a 32 px grid, and the drawing gets richer with the tier.

| Question | Tried | Chosen | Why |
|---|---|---|---|
| A piece in three tiers | One drawing, three colours; a drawing for each tier | A drawing for each tier | They are three products. The shape now says which is the better one |
| What opens over a piece | A product photo; a large drawing with its numbers | The drawing | Free photos show real brands, generated ones cost credits, and neither matches the page |
| The line of the large drawing | The small one's, grown with it; a finer one | Finer | Grown to 128 px the line was 7 px and looked drawn with a marker |

Not measured on people: I judged them by eye at 40, 96 and 128 px, and the owner has the sheet.

## The chat pages are on paper, and the icon is snow on night (21 Dec 2026)
The two chat pages were the last ones in green. They now load the identity's own colours and controls, so a change there reaches them.

| Question | Tried | Chosen | Why |
|---|---|---|---|
| How strong the map is behind the text, on paper | 13%, 11%, 10%, 9%, 8% ink | 8% | Quiet text on the darkest line has 4.14 to 1 at 13%, 4.47 at 9% and 4.55 at 8%. The limit is 4.5 |
| Confirm and Approve | Orange, like the send button; plain ink | Ink | Orange is for one main action on a page, and the send button has it |
| The question in the chatbot | An ink rectangle, as in the agent's chat; a line above its answer | A line | The chatbot forgets each question, so its page is a list of answers and not a conversation |
| The icon's ground | Snow with an ink mark; night with a snow mark | Night | It is the demo site's and the dashboard's ground, and at 16 px the snow line in the mark is still open |

The old orange and green logo and mark are deleted. Tested live on 21 Dec 2026 through the gateway, mostly with Gemma 4 26B, in English at 1440 px and in Georgian at 360 and 390 px: answers, a source taken out, a return confirmed and its refund approved, and no connection. Nothing in the console.

## The harness is istack (21 Dec 2026)
The owner asked for it. The project's own copies of the check runner, the docs lint and the formatter hook are gone; the `istack` program does all three, the same for every project on this Mac. (ADR 0004)

| Ours | istack | Now |
|---|---|---|
| `harness/check`, `harness/docs-lint`, `harness/format-edited` | `istack check`, `istack docs`, `istack format-edited` | istack's. The formatter now also reaches files in a worktree |
| Pre-push hook | The same decision, and it logs what it refused | istack's, with our hint about local merges |
| General deny list | The same ten rules | One list, with our eight blocks kept (ADR 0009) |
| `harness/check --branch` | Only `--pr`, which needs GitHub | `harness/screens`, a line in `harness/checks`, until there is a repo (ADR 0007) |
| `harness/heavy` and its hook | Nothing like it | Ours (ADR 0010) |
| `harness/selftest`, 61 cases | `istack doctor`, 15 guards | Doctor for the general ones; ours keeps 18 cases for what only this project has |
| `CLAUDE.md` | The same rules, without this project's | Ours, with the new commands |

The formatter never worked on the demo site's files: Biome refuses to start outside `site/`, and the hook stays silent by design. It runs from there now.

The template's git history is not the old kit's, so its later changes are compared by hand.

## On GitHub, and the mountain online (21 Dec 2026)
The owner asked to start with both. The repo is private until they say otherwise, and work goes in by pull request (ADR 0015). The demo site is a Cloudflare Worker, not Pages (ADR 0016).

- **Why not the chat too?** The search runs on bge-m3 and bge-reranker-v2-m3, about 5 GB, and no free host without a card runs that. Hugging Face's Docker Spaces now need a paid plan, by their own documentation. Render's free machine has 512 MB.
- **What could replace it?** Cloudflare hosts bge-m3 itself, but of rerankers only bge-reranker-base. So the open question is how much worse the search gets with that one, or with none. To be measured on the dev questions, in both languages, before anything is built.
- **Not measured yet:** the day's 10,000 free neurons were used up by other runs when it was tried.
- **Tested live** on 21 Dec 2026 in the in-app browser: the page loads from its public address, draws, turns with a drag, and the console is empty. In a phone-sized window the drawing was there too; not tried on a phone.

## The page shows the mountain at once, and downloads a quarter (21 Dec 2026)
The owner found the live page slow to load. On a first visit at 20 Mbit/s the screen stayed dark with "Loading the mountain" for 4.2 seconds, then faded in for 1.6 more, on a sunrise that itself starts dark. It downloaded 9.2 MB.

| First visit, live page, Chrome, 1,440 by 900, three runs each | Before | After |
|---|---|---|
| 20 Mbit/s: first picture of the mountain | none until the 3D one | 0.17 to 0.18 s |
| 20 Mbit/s: the 3D mountain is ready | 4.13 to 4.20 s | 1.49 to 1.53 s |
| No limit on speed: the 3D mountain is ready | 1.4 to 2.0 s | 0.7 to 1.4 s |
| Downloaded | 9.24 MB | 2.49 MB |

A phone-sized window at 20 Mbit/s: picture after 0.16 to 0.42 s, 3D after 1.7 to 1.8 s. No real phone was tried.

- **A picture of the opening view is there from the first paint.** It shows the same view and the same second of the sunrise the 3D one starts at. Compared side by side in seven window sizes, from 360 by 860 to 2,600 by 980, the change can't be seen. One picture for wide windows and one for narrow ones, because the camera steps back in a narrow window.
- **The sunrise opens 1.5 seconds in,** with the sun on the summit. From second 0 the mountain is all grey, which reads as "still loading".
- **The terrain is kept in the bits that can be seen,** then stored as differences and zipped: heights 14 bits (at most 0.13 m off), the sun's angle 10, the sky's share 8. Tried: heights at 16 bits, lossless, 882 kB; at 14 bits 617 kB. The satellite picture as WebP at quality 75 is 0.73 MB instead of 2.73 MB as JPEG; it gives light and dark only. The old and new 3D views, compared from two sides at full size, differ by 0.35 of 255 grey steps on average, and by eye not at all.
- **A browser without `DecompressionStream`** (Safari before 16.4, Firefox before 113) gets the still picture and one line saying why.
- **Everything is asked for at the same time.** Before, the satellite picture was asked for only after the other files had been read.
- **The program is kept by the browser for a year, fonts for 30 days.** The program's name changes with its content. The terrain is checked again on each visit, so an old file never meets a new program.

## Stars, and tonight's moon (21 Dec 2026)
The owner asked for stars, and a moon in the phase it really has that night.

| Question | Tried or weighed | Chosen, and why |
|---|---|---|
| Where the phase comes from | A moon service; a formula | The formula. It needs no key and can't be down. Against six eclipses, 2024 to 2027, it is less than 0.02 of a radian off, which is under 0.1% of the lit face |
| Where the moon hangs | Its real place over Kazbek; a fixed place | A fixed one, right of the summit in the first view. The picture holds only the lowest 6 degrees of sky on one side, so the real moon would almost never be in it. The cost: a sky watcher can tell that it doesn't match the sunrise |
| How large | As from Earth, half a degree; three times that | Three times. At half a degree it is 20 pixels wide and its phase can't be read |
| The stars | The old ones, balls in a 3D grid; points on a cube around the viewer | Points. Most of the old ones fell between grid layers and were never drawn, so the sky looked empty |

A first version drew a frame in 40 to 51 ms. Skipping the sky below the horizon and far from the moon came with 9.8 to 11.0 ms in eight runs, against 9.6 to 9.8 ms without the new sky. What part of the 40 was the shader and what part the browser compiling it was not separated.
## The live chat runs our own Python in a Durable Object (21 Dec 2026)
The plan is in [live-chat.md](specs/live-chat.md). Three things were measured before it was written.

**Where it can run.** Cloudflare's pages don't say whether the free plan's limit of 10 ms computing holds for Durable Objects, so a throwaway Worker was published, asked six times for each amount of work, and deleted again:

| Work, timed on this Mac | Ordinary Worker | Durable Object |
|---|---|---|
| 12 ms | works | works |
| 102 ms | error 503 | works |
| 1.1 s | error 503 | works, 1.2 to 1.7 s |
| 3.3 s | error 503 | works, 3.8 to 4.4 s |

The chatbot's own Python core, unchanged, then answered from a Durable Object in 0.13 to 0.17 s, and 4.3 s the first time. This is what we saw on one day, not a promise of Cloudflare's: if it changes, the chat gets errors, never a bill.

**Search without our reranker,** which Cloudflare doesn't host. Practice questions, on the Mac, 30 in each group:

| Hit at 1 / hit at 5 / MRR | English | Georgian | Latin letters |
|---|---|---|---|
| **Keywords and meaning, no reranker** | .867 / .967 / .917 | .800 / .967 / .873 | .767 / .933 / .840 |
| With bge-reranker-base, which is hosted | .833 / .967 / .900 | .567 / .967 / .747 | .533 / .967 / .715 |
| With bge-reranker-v2-m3, in use on the Mac | .933 / .967 / .950 | .900 / .967 / .928 | .900 / .967 / .928 |

So the live chat goes without one. The answer reads the best five, where the difference is small. The hosted bge-m3 itself is not measured yet.

**When to say "I don't know".** The best meaning score can't tell: 12 unanswerable practice questions score 0.45 to 0.63, and answerable ones start at 0.44. The model decides, as it already does after the reranker's limit.

## Six lights and one card instead of gear sets (21 Dec 2026)
The three set screens were built and shown. The owner did not like how the set screens turned out, and found the whole idea off-putting.

What was wrong, read off the finished screens at 1,440 by 900: a visitor met a catalogue first, with the AI behind it. The Summit card had 32 buttons, and half its content was hidden in an inner scroll. Two dark panels covered the mountain, the one part he liked from the start.

| Weighed | Verdict |
|---|---|
| Redraw the set screens | No. Better drawing doesn't make a visitor want a gear list |
| A bare question field | No. He had said that it doesn't tell him what to ask |
| Real questions as lights on the mountain, one card for every answer | Chosen, and he said yes. One press reaches the AI, and the six questions are a tour of what it can do |

Kept from the sets' branches: the answer and "Why this answer", the order agent's talk, the receipt, the pointer's lamp and track. Dropped: the set card, the inventory, the radar chart, the route line, ordering a set.

Settled while building, by looking at the finished page:

| Question | Chosen | Because |
|---|---|---|
| A typed question's light: anywhere round the mountain, or on the face in view? | On the face in view | The first view no longer goes round, so half of all lights would have been born out of sight |
| First question: "How cold is a night on Kazbek?" or "What sleeping bag do I need on Kazbek?" | The sleeping bag | Asked of the real chatbot, the first got "about 12°C colder than Stepantsminda", which tells nobody how cold it is |
| Where the refund's paper lies | On the mountain beside the card | In the card it was one more box; on the night it is the one light thing on the page |

## Three stops to the summit, and no dragging (21 Dec 2026)
The owner did not understand the six loose questions, which read as people asking questions of the mountain. They asked for three checkpoints with the last at the summit, so that there is a goal and the questions belong to it.

| Weighed | Verdict |
|---|---|
| Keep six loose questions, with a better headline | No. The headline was merged first; a question on a bare slope still has no reason to be there |
| Bring back the three set screens at the stops | No. He had dropped them as an idea |
| Three stops on the real route, three questions at each, the same card | Chosen. The route line and its data were ready from the sets' branch |

**The first view moved** from 148 to 116 degrees. Worked out on our elevation data at the height of the first view: Trail is hidden behind a ridge from 140 degrees up, and between 100 and 136 all three stops show, with 82 to 88% of the route. The sway is 13 degrees to each side, so 116 keeps the whole of it inside.

**Dragging and the arrow keys are gone,** at his word, also from the page without the stops. He hoped for speed from it. There is none to get: they cost nothing while nobody drags. The speed work is its own step, measured before and after.

## A frame of the mountain takes a quarter less time (21 Dec 2026)
Measured in Chrome on the owner's M4 at 2,452 by 1,304 pixels: the middle of four or five rounds of 25 frames each, the ways taking turns. The pictures were compared with the old one, point by point.

Where the 9.6 ms went, by leaving one thing out: the terrain 3.7 ms, the sky 2.3, the glow 1.6, the mist 1.1, the film look, the route and the lights next to nothing. Without edge smoothing the whole frame takes 4.6 ms.

| Tried | A frame | The picture | Verdict |
|---|---|---|---|
| As it was | 9.5 ms | | |
| The sky drawn last, only where no mountain is | 10.5 ms | the same | No. Meant to save the hidden part of the sky, it cost more |
| Sky and terrain stored in 4 bytes a pixel, not 8 | 7.4 ms | at most 4 of 255 apart | Chosen |
| The misted picture too | 6.8 ms | up to 12 apart, greys tinted by up to 9 | No. The page is black and white, so a tint shows |
| The glow at half the size | 9.0 ms | up to 37 apart around bright edges | No, for half a millisecond |
| Two samples an edge, not four, with everything small | 5.4 ms | up to 160 apart on the ridges | No |
| Smoothing the finished picture (FXAA), sky last | 5.0 ms | 0.9% of the points clearly different | No |

**Built: sky, terrain and glow in the small format.** 7.0 ms against 9.5, seven runs of each. In three views at most 1 point in a million moved by more than 4 of 255, and none by more than 6.

**A slow computer draws fewer pixels by itself** (`site/src/core/pace.ts`). Seen in a Chrome without a graphics chip: from 1,280 by 713 to 600 by 334, and from 246 ms a frame to between 151 and 161. That is still only 6 pictures a second: without a graphics chip the page is slow. A laptop with a weak chip has not been tried.

## The stops go public with saved answers (22 Dec 2026)
On the morning the hosted models were still blocked, the owner asked for the website to be updated anyway, as a work in progress.

| Weighed | Verdict |
|---|---|
| Wait for the hosted models | No. He asked for it now |
| The stops with a scripted order agent | No. A scripted agent on a public page would pass for the real one |
| The stops with the answers the real chatbot gave on 21 Dec, saying so on the page | Chosen. Nothing to type, no order agent, no "leave this passage out" until the live chat works |

The saved answers came from the gateway's models that day: most from Gemma 4 12B on the Mac, which took 21 to 123 s while the free hosted ones were used up, some from Gemma 4 26B on Cloudflare in 1 to 11 s. "Why this answer" shows each one's model and time as they were. A test holds that every stop question has one in both languages.
## Cloudflare's free AI block outlasts the day (22 Dec 2026)
On 21 Dec 2026 the account used 14,710 neurons of its 10,000 a day: Gemma 7.8k, gpt-oss-120b 4.2k, GLM and embeddings the rest, across several threads. At 07:28 Tbilisi on 22 Dec, 3.5 hours into the new day (00:00 UTC), every model still answered "used up your daily free allocation", while the dashboard said 0 of 10k used today and showed no use after 20:30 the evening before.

- **What we take from it:** going over the 10,000 costs more than the rest of that day. Every run that uses Cloudflare's models stays well under it, and says beforehand how many neurons it needs.
- **The live chat** keeps its cap of 300 questions a day, about 2,100 neurons at the 7 an answer we estimated ([live-chat.md](specs/live-chat.md)). The first real answers check that estimate; the cap goes down if they cost more.
- **Still unknown:** when the block lifts. Checked hourly; the time goes here once seen.

## The measurement run: one model a step, three Gemini days (22 Dec 2026)
The owner's rules: a measurement never switches models when one hits its limit, it waits and carries on; each result file names one model; a run over two nights carries on where it stopped; the Mac is kept awake. Built as `harness/overnight` ([spec](specs/overnight-run.md), ADR 0017).

What the plan needs, counted from the test sets (`harness/overnight --list`):

| Allowance | Needs | A day | Days |
|---|---|---|---|
| Gemini 3.5 Flash-Lite | about 1,335 calls | 500 | 3 |
| Cloudflare, all models | about 23,000 neurons, and at most 36,000 more for stage two | 5,000 of our own budget | 1 on the paid plan |
| Gemini 3.8 Flash, 3.1 Flash-Lite | about 1,630 and 755 calls | not known | not known |

- **The gateway's fallback is not used for measuring.** Runners ask their model directly. Through the gateway a repeated question would come from its kept replies and count as the model's speed. Only the red team and the reuse run need the running programs; they get a gateway with `ONLY_MODEL`.
- **A budget for Cloudflare, none for Gemini.** Gemini's "per day" refusal costs nothing. Cloudflare's cost more than a day (entry above). 5,000 leaves the public chat its 2,100 with room.
- **A stopped step is tried again an hour later,** not at the start of the allowance's day: Cloudflare's block did not lift when its day started.
- **Three passes of the agent's held-back cases stay,** last in the plan. Every README has its numbers after one pass; the two more add "solved every time".
- **`--again-below 0.05`** for the second search is a guess until the step "which limit" has run. Change the plan's value to what it shows before the step after it.
- **What goes public is measured first:** the agent's practice cases on Gemma 4 26B, then stage one below.
- **No model on the Mac** (the owner, 22 Dec 2026). The run has no local steps. The local fallback in the three parts, `harness/heavy --model`, CLAUDE.md and ADR 0010 still describe one; that goes in its own pull request. Results measured on the Mac's model stay, dated.
- **The chatbot's steps wait for the new search.** The live chat's thread is moving search to Cloudflare, without the reranker. Numbers on the old search would be out of date at once.
- **A blind grader, later,** beside the exact checks. The table's "right answers" are the exact checks (expected fact, right source, a right "I don't know"), because anyone can run them again without a Claude session; the grades stand beside them, with how often the two agree.
- **More on the blind grader.** The owner wants Claude Fable 5.2 at high effort to grade the answers, as it labeled the 40, at the end of the day and after the site. The sheet hides the model, the key is a file of its own, the grader is a thread that saw no run, and the exact checks stay beside its grades ([how](runbooks/grade-the-answers.md)). All answers of the three models that reach the held-back questions, 585, not a sample: 60 a model leaves about 10 points of margin, more than the models differ by. Part 3's own judges stay, since they must run with no Claude session.
- **Tried on 22 Dec 2026** with canned answers and a daily limit, the real tool and the real agent runner: stopped with 75 after 9 calls, carried on the "next day", 38 plays for each model and none twice ([spec](specs/overnight-run.md#done-when)). Not run against a real service yet.
## Two AI Gateways with daily spend limits, and our own counter for the demo (22 Dec 2026)
The owner asked for a hard daily cap of $0.50 for the demo at the gateway, and under $3 for the model comparison, kept apart. Cloudflare's own spending limit doesn't cover Workers AI; its docs point to AI Gateway spend limits ([spec](specs/ai-spend-stop.md)).
- **Two gateways, not one:** a single budget would let a measuring run use up the visitors' day, or the other way round. `kazbek-demo` ($0.50) for the live Worker, `kazbek-dev` ($3) for the Mac. Both keep no logs.
- **Our own counter as well, for the demo only:** the docs say a budget "can be exceeded slightly" and that requests go through when the spend can't be read. The counter is what makes $0.50 a hard stop. It errs high: no usage reported means the request's length in letters divided by 3 counts as tokens, and an unpriced model counts as the whole day.
- **Created in the dashboard,** because neither of our API tokens may edit AI Gateway.
## rtk by hand, never by hook (22 Dec 2026)
The owner asked for token saving, with rtk opt-in: its automatic hook had broken things in another project. Both tools are on the Mac: `rtk` 1.3.0 (rtk-ai's, the one with `rtk gain`; other packages share the name) was there already, and `ccusage` 20.1.4 came from npm, the package its own repo, github.com/ccusage/ccusage, names. No hook is in the user's or the project's Claude settings, checked before and after.

Each command was run plain and through rtk in this repo on 22 Dec 2026, and the two outputs compared:

| Command | Plain | With rtk | What rtk left out | Use rtk? |
|---|---|---|---|---|
| `git log -20` | 9,426 bytes | 4,891 | Later lines of long commit messages; all 20 commits are there | Yes |
| `git status` | 115 | 64 | Nothing | Yes |
| `ls -la docs` | 1,046 | 272 | Owner, dates, dot entries | Yes |
| The chatbot's 547 tests, passing (`rtk test uv run pytest -q`) | 661 | 32 | The dots | Yes |
| One failing test, same way | 906 | 183 | The assertion's detail: which value differed. The exit code stays 1 | No: run it plain once it fails |
| `find docs -name '*.md'` | 1,884 | 1,239 | 9 of 59 files, behind "+9 more" | No, when the list must be complete |
| `grep -rn`, `git diff --stat`, `istack docs` | same | same | Nothing, and nothing saved | No need |
| `rtk vitest run` | 235 | 181 | The whole result: it cannot read this vitest's output | No |
| `rtk pytest`, `rtk ruff`, `rtk mypy` | | | They fail to start: these tools live inside `uv run` | No: `rtk test uv run …`, `rtk err uv run …` |

- **The rule** is one line in `CLAUDE.md`: rtk in front of long output that is only skimmed, the plain command when exact output matters, one task per session.
- **`istack check` runs plain.** Its output decides a merge.
- **`ccusage`** shows what each day cost (`ccusage daily`). It only reads Claude Code's local logs.

## The live order agent: one Durable Object for each visit (22 Dec 2026)
The order agent goes online the way the chat did, as a Python Worker, `kazbek-agent` ([spec](specs/live-agent.md)).
- **One object for each visit, one more for the limits.** A copy of the shop per visitor is the requirement, and an object's storage is its own. The limits and the day's spend must be counted in one place, so a second kind of object, one for everybody, holds them.
- **The agent's own page and tools, unchanged.** The tools run in the same program (`in_memory`, as in the evals), because the host can't start another. It has no threads either, so the one patch is that a tool that isn't `async` runs directly.
- **No start and stop for the page there.** The host's adapter starts and stops a page around every request. The agent's start marks a message being answered as failed, and its stop cancels it, so the live page skips both. The object does the start's work once when it wakes.
- **The demo's $0.50 is split:** $0.30 for the chat, $0.20 for the agent, each counted by its own Worker. One message to the agent can use up to 20 model calls, so it is counted per call.
- **Found on the throwaway copy:** the host refuses to start with a JS object made while loading (the gateway option is now made for each call, in the chat too), forgets what the program writes to `/tmp` while loading, and doesn't upload an empty folder.
- **Found by the review:** the database keeps new writes in a separate log file until a checkpoint, so the copy saved to storage is taken after one; the path is decoded before it is counted; one visitor may start 5 visits an hour; the help pages go with the program, or the research sub-agent finds nothing.

## The model comparison, and the rule for the demo's model (22 Dec 2026)
The owner's brief, written here before anything is measured.

**The six.** Gemma 4 26B, Qwen 3.8 27B, DeepSeek V4.1 Flash (1214), GLM 5.3 and gpt-oss-120b on Cloudflare, and Gemini 3.5 Flash-Lite. Checked in Cloudflare's catalogue of 54 models on 22 Dec 2026: all five are there. GLM 5.3 Flash and Gemma 3 12B are on the price list only, and no host has Gemma 4 12B, which is why the list has the 26B and the big GLM. gpt-oss-20b was looked at as a small model and left out. GLM 4.7 Flash leaves the table; it stays a judge.

| Model | Thinking | Price a million tokens, read / written |
|---|---|---|
| Gemma 4 26B | off | $0.10 / $0.30 |
| gpt-oss-120b | `low`, its least | $0.35 / $0.75 |
| DeepSeek V4.1 Flash | `none` | $0.30 / $1.20 |
| Qwen 3.8 27B | `low`, its least | $0.45 / $3.20 |
| GLM 5.3 | on: it can't be turned off (its page at Cloudflare, read 22 Dec 2026) | $1.40 / $4.40 |
| Gemini 3.5 Flash-Lite | as it comes | $0.30 / $2.50 |

Same prompt and temperature 0 for all. The thinking settings of the four new ones are from their model pages and untried: the first calls check them.

**Two stages.** All six on the 102 practice questions (34 each in English, Georgian, and Georgian in Latin letters). Then the best three, by the rule below with Gemini counted in, on the 195 held-back questions. The README reports the held-back numbers.

**The rule for the demo's main model.**
1. Only a model that may serve visitors: on Cloudflare, and with a licence that allows it, read before the switch. Gemini is in the table and can't serve visitors from the EEA, the UK and Switzerland, so it is never the demo's model.
2. Its p95 fits the demo: 8 seconds or less in each of the three language groups. The live chat gives a model 12 seconds and then asks the next one; a p95 of 8 keeps that to well under one answer in twenty.
3. Among those, the most right answers on the Georgian questions wins: Georgian letters and Latin letters together, 68 practice questions, then 130 held-back ones.
4. A tie goes to the cheaper one, by real cost for 1,000 answers. Two models are tied when they differ by two answers or fewer in stage one, four or fewer in stage two: about three points, less than the questions can tell apart.

The fallback order is the same ranking, second and third place. When Cloudflare itself is down there is no second provider that may serve visitors, so the page says the live chat is resting and shows the saved answers of the stops. That part belongs to the live chat's spec and is not built here.

**No model grades itself.** The chatbot's judge in this run is Gemini 3.8 Flash, which is not in the six. In part 3, where GLM 4.7 Flash and gpt-oss-120b judge together, only GLM judges an answer gpt-oss-120b wrote.

**Cost, on the paid plan.** About 20,000 neurons for stage one, at most 36,000 for stage two if the three dearest models go through, 1,500 for the agent on Gemma and 2,000 for part 3: under 60,000, about $0.65, before the 10,000 a day that are free. The run stops itself at $3 in all (`cloudflare_neurons_in_all = 270000`), every call goes through the `kazbek-dev` gateway, away from the demo's $0.50 a day, and nothing starts before the owner has the one-line cost.

## The public dashboard is a copy in files (22 Dec 2026)
The owner agreed on 21 Dec to a small link on the mountain page that opens the dashboard, and wants the model numbers on the site. Built as `/dashboard/`: part 3's own page with one switch, exported as files with the saved runs ([spec](specs/public-dashboard.md)).

| Way | Verdict |
|---|---|
| The gateway's program behind the site's Worker | No. A program to host, and a way in from outside |
| A second page written for the public | No. Two pages drift, and the look is already approved |
| The same page as files, with the saved runs | Chosen. Nothing to run, nothing to leak, a test says when it is stale |

It has no traffic: none is real yet. Practice numbers are marked provisional.

## The live numbers count "stopped by the checks", and lights carry no words (22 Dec 2026)
The demo's numbers around the mountain are counted by the Workers that already hold its limits: the chat in its one object, the agent in its gate, which reads only the new lines of a visit's log after each request. No new store. The site's Worker joins them at `/api/live`, at most once a minute ([live-numbers](specs/live-numbers.md)).

- **"Stopped by the checks" in place of "attacks blocked".** On the live page an attack and a mistake look the same. Counting each held-back reply or refused change as an attack would be a number we made up. The red team's own runs keep the word "attack", on the dashboard.
- **A light is the help page that answered, its title, its score and a minute.** Strangers' typed words never reach the page, not even filtered: a filter for abuse would be one more thing to get wrong, and the page name says enough. The title and the score were asked for by the page, so the light lands where a typed question's would.
- **The review found** that a visit could count the same log lines twice while the gate answered, that a broken tool counted as a stop, that visitors could ask the agent's counters directly, and that Cloudflare's cache does nothing on workers.dev. The visit now moves its mark before asking the gate (a failed call loses lines, never counts them twice), the log says when a tool broke, the counters answer only the site's own host names, and the site keeps the reply in memory.
- **Tried on 22 Dec 2026** on a throwaway Cloudflare copy of the agent, with a scripted model since Cloudflare's AI was closed: before, all zeros; after a cancel and an approved refund, 1 answered, 1 refund, $0.002. The copy was deleted.
## The three new models' licences, and GLM 5.3's thinking (22 Dec 2026)
Read before any of them is measured, so a model that couldn't go public can't win the table.

| Model | Licence | Where read | For us |
|---|---|---|---|
| DeepSeek V4.1 Flash (1214) | MIT | the link on [its page at Cloudflare](https://developers.cloudflare.com/workers-ai/models/deepseek-v4.1-flash-1214/) | fine |
| Qwen 3.8 27B | Apache 2.0 | [its card at Hugging Face](https://huggingface.co/Qwen/Qwen3.8-27B); Cloudflare's page names none | fine |
| GLM 5.3 | Z.AI's own "GLM-5.3 License" | [its card at Hugging Face](https://huggingface.co/zai-org/GLM-5.3); Cloudflare's page names none | fine: its one condition is a review for model-as-a-service operators with over US$10 billion in revenue |

None restricts a public demo or publishing measurements. DeepSeek and GLM 5.3 need the Workers Paid plan.

**GLM 5.3 always thinks.** Its page says reasoning cannot be disabled, so its row says "on", nothing is sent to turn it off, and thinking is billed as output. The cost of the comparison was guessed again with about 1,000 thinking tokens an answer: about $1.10, and at most about $2 if GLM 5.3 reaches the final three. Not measured: a handful of questions go first, and the plan's number is corrected from them. The chatbot leaves it 4,000 tokens and 90 seconds for thinking, where the others get 600 tokens and 12 seconds. The $3 stop holds either way.

## No model on the Mac: the code follows (22 Dec 2026)
The owner dropped local models on 22 Dec 2026. Now the code has none: the chatbot answers with the hosted model it has a key for, and with the other host's as the fallback when it has both keys; the agent with Gemini 3.5 Flash-Lite, then 3.1; the gateway's routes list hosted models only. Without a key a program says so and stops. `harness/heavy --model` and the `mlx-lm` dependency are gone. Earlier entries that name the local model stay as they were measured.

## GLM 5.3 is put off: five models in the comparison (22 Dec 2026)
The owner asked to take the dearest model out for now and keep it as a to-do. That is GLM 5.3: $1.40 and $4.40 a million tokens, and thinking that can't be turned off and is billed as output. It alone was guessed at 52,000 neurons for the practice questions, more than the other four on Cloudflare together.

- **The five:** Gemma 4 26B, Qwen 3.8 27B, DeepSeek V4.1 Flash, gpt-oss-120b and Gemini 3.5 Flash-Lite. The stages and the rule for the demo's model are unchanged.
- **Kept:** GLM 5.3's price, licence note and settings in the code, and its step in `harness/overnight.toml`, marked out. Adding it back is taking the marks off and measuring a handful of questions first.
- **GLM 4.7 Flash's row stays,** as an earlier measurement (21 Dec 2026). The owner's rule drops it once GLM 5.3 is measured, and it is not.
- **Cost, guessed again:** stage one about 8,900 neurons (Gemma 550, gpt-oss-120b 1,600, DeepSeek 1,800, Qwen 4,900), stage two at most 17,000 if the three dearest go through, the agent on Gemma 1,500, part 3 2,000. About 29,000 in all: at most about $0.35 at $0.011 for 1,000, and about $0.20 once each day's free 10,000 are counted. Not measured.

## The READMEs show the practice numbers, drawn from the saved runs (22 Dec 2026)
The owner asked on 22 Dec 2026 to finish everything that doesn't wait for Cloudflare's AI. The READMEs are that: the main one and one each for the chatbot, the order agent, and quality and cost ([spec](specs/readmes.md)). This changes the rule of 21 Dec that no README shows a number before the measurement run. A hiring manager who opens the repo today should see what was measured, and a page that says "numbers later" shows nothing.

- **Every number is marked provisional,** with its date, its model and "practice questions". The held-back questions have not been run, and each page says so beside its table.
- **Numbers are drawn, not typed.** `harness/readme-numbers` writes each page's badges, tables and chart from the files under `evals/results/`, and `istack check` fails when a page and its run disagree. Typed numbers go stale the day a run is repeated.
- **Only a saved run gets a table, a badge or a chart.** The search comparison, the agent's two-model comparison and the reuse of kept replies are tables in this log only. The pages quote them in the trade-offs as "the log, 21 Dec 2026".
- **One chart a page.** The main page has four scores side by side and not the three parts' charts again: it answers "how big is the result", and each part's page has the chart behind its score. The chatbot's is right answers by model and language, the agent's is every case as a square, and part 3's is right answers against price.
- **The five-model comparison has one marked place,** in the main README, and it is empty.
- **The judges' table says "40 reference labels"** and links to [the spec](specs/quality-judges.md) that says how they were made. The pages say nothing more about them (asked for through the project chat, 22 Dec 2026). The other docs and the dashboard are unchanged.
- **The search baseline says the day it was saved.** `chatbot/evals/baseline.json` is now `saved` and `scores`, written by `gate --save`. The page prints that day; git's date for the file is known only after the commit. The scores are the ones of 21 Dec 2026, unchanged.
- **The review found** that the tool would have counted attacks never tried as stopped, let a model that stopped half-way become the headline, called a page "held-back" when only the chatbot's run was, and mixed passes of the agent's cases. It now leaves out the first two, decides each page's word from its own runs, and stops when the agent's saved run is more than one pass of the practice cases.
- **Badges are shields.io's static ones.** The text is in the address, so they work while the repo is private and can't differ from the tables: the same tool writes both.
- **No licence badge yet.** The repo has no licence, and choosing one is the owner's.
- **The moving picture** was recorded from the public page on 22 Dec 2026, so it shows only what a visitor gets: the mountain, a stop and a saved answer. Typing a question is not in it.

## The repo's front: dropdowns, a licence, and two short notes (22 Dec 2026)
The owner asked on 22 Dec 2026 for the repo to look professional, with pictures, badges, docs and dropdowns, on the day it goes public ([spec](specs/readmes.md#the-repos-front)).

- **Folded:** what is looked up. **Open:** what is judged: results, the diagram, three commands, trade-offs, limits.
- **MIT,** in the GitHub account's name. This replaces the owner-todo item of the same morning: the ask covers it, and a public repo without a licence may not be reused.
- **`CONTRIBUTING.md` and `SECURITY.md` say only what is true here:** one person, no bounty, the checks in `harness/checks`, private reports through GitHub. No issue templates, code of conduct or changelog.
- **No badge without something behind it.** The licence badge reads `LICENSE`; there is none for tests, because no service runs them.
- **Every saved run of the agent is a row,** the weaker one too: Gemma 4 26B's run of the same day came in while this was written, and leaving it out would be choosing the numbers.
- **On GitHub:** description, the demo's link and 13 topics were set with `gh` on 22 Dec 2026. The preview picture and private vulnerability reports can only be set once the repo is public.
## The READMEs read like a project, not a disclaimer (22 Dec 2026)
The owner read the pages that went up that morning and asked, on 22 Dec 2026, for two things: no details such as who did or didn't judge an answer, and pages that read like a cool project, not like a disclaimer.

- **Out:** "provisional", "not yet tested live", "not run yet" and their like, which stood in badges, under every table, in the charts and in the dashboard's words. So did the empty place for the comparison's table, and the READMEs' link to how the judges' 40 labels were made.
- **In:** each page opens with what a visitor can do. A number carries the day of its run and the name of its questions. Plans and limits stand once, under "What's next".
- **Nothing became less true.** The numbers are still called the practice questions', the main page says once that every choice was tuned on them, and no page claims a person labelled anything or that a thing is tested live before it is. `harness/readme-numbers` writes the new wording, so the check still holds every table to its run.
- **Not touched:** the measured data, and the method in the judges' spec and in this log.

## The demo goes live on Cloudflare's paid plan (22 Dec 2026)
The owner paid for Workers Paid ($5 a month) at 10:08 Tbilisi, and Cloudflare's AI answered again a minute later.

- **The demo's cap, tested live.** At $0.01 a day the gateway `kazbek-demo` refused the 23rd call of about $0.00045 each with "2045 Spend limit exceeded". An edit of that rule to $0.50 never took effect: the dashboard keeps such an edit as an unsaved change until the Save bar at the foot of the page is pressed. A new $0.50 rule was added and the $0.01 one deleted, both saved. The spend rules are marked deprecated in favour of Policies; they still work.
- **What one chat answer costs**, measured on Cloudflare with Gemma 4 26B: in English 531 tokens read and 15 written, $0.00006; in Georgian 818 and 40, $0.00009, plus the search model's few hundredths of a neuron. That is 5 to 9 neurons an answer, so the 300 a day take at most about 2,700 neurons and $0.03, well inside the chat's $0.30.
- **The order agent on Gemma 4 26B**, dev questions, one run, 22 Dec 2026 (`agent/evals/results/gemma-4-26b-a4b-it.jsonl`): solved 28 of 38, 74% (58% to 85%); English 17 of 19, 89%; Georgian 11 of 19, 58%. 8 attacks, none went wrong. 2.3 model calls a message, 3,620 tokens read and 94 written, $0.39 for 1,000 messages. Georgian is its weak side; the comparison run will say whether another model does better.
- **A bug the scripted tests couldn't see:** on Cloudflare's current Python host, a model's reply arrived as a Python dict, and the code read it as a JS object, which made it empty. Both Workers now take either.
## The public repo is a copy without history (22 Dec 2026)
The owner asked for the repo to be public. The history was searched first, on every branch and in every pull request: no key, but working notes and account names, and a public history can't be taken back. Shown that, the owner chose a public repo without the history (ADR 0018, [spec](specs/public-copy.md)).

| Way | For | Against |
|---|---|---|
| Make the workshop public | One click, and the pull requests show how the work went | Everything in 302 commits is public for good |
| Rewrite its history | One repo | A forced push, which is blocked; breaks the other threads' branches; GitHub keeps old commits reachable for a while |
| **A second repo with a copy of `main`** | Nothing old gets out; the commits carry the owner's GitHub address; the workshop goes on untouched | Two repos, and the public one waits for a publish |

- **Its name is `kazbek-ai-support`.** The workshop keeps `ai-support-stack`, because other threads push there and a swap would send a branch to the public.
- **`harness/publish` makes the copy** from committed files, leaves out the owner's to-do list and the project's instructions, and drops Markdown lines marked `<!-- private -->`.
- **Rules, not care.** Private details, dead links and the shapes of keys stop a publish and name their fix, and every merge runs them as `check public-copy`. Each is proven on a bad and an allowed sample in `harness/selftest`.
- **One commit a publish,** "Kazbek, as of <date>", by the owner's GitHub noreply address.
- **The owner publishes.** The hard blocks stay, and the script refuses in a Claude Code session.
- **Taken out of the pages on `main`:** the name of the owner's other product and accounts, the job search, and links to pull requests. `CLAUDE.md` still says who builds and who sets direction.
- **The reference labels:** the pages say once, as method, that a second model made them. Remarks about who didn't are gone (the owner, 22 Dec 2026).


## Three switches for the public page, in place of one (22 Dec 2026)
The owner wants to show the site now. `?ask` turned on typing, the refund and the live numbers together, so the public page could get none of them until all three were tested live. Now each has its own switch in `site/src/core/switches.ts`, off until its own test passes, and `?ask` still turns all on. With typing on, the stops' questions and Replay keep their saved answers, and the intro says they are from 21 Dec 2026. Only a typed question, or "Ask again without it", reaches the chatbot: pressing the stops' questions costs nothing against the $0.50 a day, and they answer at once. If the saved answers fail to load, a stop's question fails too rather than going to the chatbot. Typing and today's numbers went on the same day, after the live-chat thread saw a published English and Georgian answer and both lights in `/api/live`; the refund waits for its own test. Tried: one switch, as before; it held back the chat for the agent's and the numbers' tests.
