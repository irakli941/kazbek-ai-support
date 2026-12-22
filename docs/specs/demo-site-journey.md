# The demo site: three sets on the way up Kazbek
Status: dropped on 21 Dec 2026. The owner did not like how the finished screens turned out and found the whole idea off-putting. [Six question lights and one card](demo-site-lights.md) replace it. The shop's sets, plain names, drawings and field notes stay as data.

Part of [the demo site](demo-site.md). It changes [asking](demo-site-asking.md): where a light lands, and how a visitor comes to a question.

## Why
The owner, 21 Dec 2026, could not tell what to ask in the search bar. A mountain with a question box doesn't say what the shop sells or what to ask. They asked for sets ready for a given trip, an inventory like in a game, with skills, debuffs and party tips, three sets and no picking, and for everything to be connected. Product names like `Bilik Low` told them nothing.

## What people get
One real route runs up the mountain: the normal route from Stepantsminda to the summit. Three places on it are marked, each at its true height, and each is what one set of gear is for.

| Set | Goes to | Height | What it is |
|---|---|---|---|
| Trail | Sabertse pass, where the glacier comes into view | 2,940 m | A long day's walk, back in town by evening |
| Alpine | Bethlemi hut, across the tongue of the Gergeti glacier | 3,650 m | Two days, with a cold night high up |
| Summit | The top of Kazbek | 5,054 m | Four to five days, on a rope, with crampons and an ice axe |

1. **Arriving.** The mountain, the three markers with their names and heights, and one line that says what this is: "Kazbek sells mountain gear. Pick how high you're going." The question field is there too.
2. **Picking a set.** The view turns to that stretch of the route, the route is drawn in orange up to its marker, and the set's card opens.
3. **The card** has five parts, top to bottom:
   - **The gear**, as a grid of squares like a game's inventory: a line drawing, a plain name ("Winter tent, 2 people"), the price. Under it the set's total price and weight. Every square is a product of the shop: nothing is rented and nothing is missing. No product is in two sets, so Summit is better gear and not only more of it. The squares stand in six groups with small quiet labels: Carry, Shelter, Wear, Climb, Kitchen, Essentials. Pointing at a square, focusing it or tapping it opens its item card: the drawing large, the name in the tier's colour, weight, one rating, the price and one plain line. Escape closes it.
   - **What it asks of you**, as a six-sided chart: height, climb, distance, days, cold, load. Each corner carries its real figure. The other two sets show as dashed outlines, so the three can be compared.
   - **Dangers, and what answers each.** Thin air, cold, crevasses, rockfall, afternoon storms, each beside the gear or the habit that counters it.
   - **Skills you need,** three or four short lines.
   - **Going as a party,** two or three tips.
4. **Everything on the card is a question.** Pressing a piece of gear, a danger, a skill or a tip asks the chatbot about it, in the page's language. The answer opens with its sources and "Why this answer", and the question lands as a light on that set's stretch of the route.
5. **A typed question** works as before, and lands on the route too.
6. **"Order this set"** is the card's one orange button. It hands the set to the order agent (part 2): the order, "where is my order", and the refund that arrives as a paper receipt to sign. That is the next step after this one and has its own spec.
7. The dashboard (part 3) shows every light: its cost, whether it was backed, what was blocked. That is step 4.

## How it hangs together
- **The route is the story.** A visitor goes up: looks at a set, asks about it, orders it, gets a refund. The lights collect along the route they asked about.
- **Where a light lands** changes, and gets simpler. A light sits on the route. A question asked from a card lands on that set's stretch; a typed one may land anywhere on the route. The surer the answer, the higher on its stretch (the same scale as now, chosen on real scores). "I don't know" lands off the route, in the mist. The rule "each help page has its own side of the mountain" goes: nobody could read it.
- **The card's questions must have real answers.** So the route's facts become a help page of the shop, "Field notes: climbing Kazbek", in English and Georgian, beside the Tusheti one. The chatbot answers from it and cites it, like any other page.
- **The sets are the shop's data**, `store/sets.json`: which products, in what order. The site, the chatbot and the agent read the same three sets.

## Where the facts come from
| What | From |
|---|---|
| The places' coordinates and the route's line | OpenStreetMap's mapped trails from Gergeti church to the summit, credited on the page |
| Their heights | Our own elevation data. It gives 2,926 m for the pass, 3,670 m for the hut and 2,175 m for Gergeti church, against the 2,940, 3,650 and 2,170 m of the maps, so the route sits where it should |
| Climb and distance of each stretch | Measured along that line on our own elevation data, one way from Gergeti church: 4.4 km and 800 m to the pass, 9.2 km and 1,600 m to the hut, 15.4 km and 2,940 m to the top. Guides give 9 km from the church to the hut |
| Load and price | Added up from `store/products.json` |
| Cold | How much colder than Stepantsminda the top of the stretch is, at the standard 6.5 °C for every 1,000 m: 8, 12 and 22 °C |
| Dangers, skills, tips | A research page, `docs/research/kazbek-route.md`, with a link for each sentence: the CDC's chapter on altitude, the national tourism board's route page, mountain guides' gear lists |

The card carries one small line: "A demo of a shop, not a guide to the mountain. Go with a certified guide."

## Rules it must follow
- **No made-up numbers.** A figure on the card is added up from the shop's data, measured on the elevation data, or has its source in the research page. A corner of the chart with no real figure is left out, not guessed.
- **Nothing on the card says more than its source does.** Safety sentences are checked against the source by a second read before the page is merged.
- **Text from a model goes on the page as text.**
- **The free allowance.** A press on the card is a question like any other and counts against the chatbot's limits.
- **Parts share only the shop's files.** The sets and the field notes live in `store/`; no part imports another.
- **A tier is never colour alone.** Each set has its colour, its mark and its frame, from `store/brand` (owner, 21 Dec 2026: as in a game, higher tiers have different colours). Trail is snow with one peak and a plain hairline; Alpine is glacier blue with two peaks and a cold top edge; Summit is the gold "Dawn" with three peaks and a soft glow. The colour goes on the card's edge, the tier's mark and name, the squares' hairlines and the chosen set's outline in the chart. Drawings, names and prices stay snow. Ember stays what it was: you are here, look here.
- **Unproven features merge off.** The sets show only at `?sets` until tested live.

## What changes outside the site
These touch the other parts, so they merged first, on 21 Dec 2026 ([decisions.md](../decisions.md)):
1. **Plain product names** in `store/products.json` ("Winter tent, 2 people" for "Mta 2 Winter tent"). The owner asked for this. The test questions that name a product changed with it.
2. **Seven new products** so the Summit set is whole: ice axe, harness, helmet, rope, gloves, glacier glasses, first-aid kit.
3. **`store/sets.json`** and its place in the shop's README.
4. **"Field notes: climbing Kazbek"** in `store/docs/en/` and `store/docs/ka/`, with new test questions in both languages, split into `dev` and `test` like the others.
5. The numbers in `chatbot/README.md` are measured again in the overnight run, since the pages and names changed.

## The pointer
The owner, 21 Dec 2026, asked for a mouse with a different feel and look, maybe with a trail, built into the background if possible.

- **Over the mountain** the arrow becomes a small snow-white ring. Over something that can be pressed (a marker, a light) it closes to an ember dot.
- **Its trail is in the scene, not on top of it.** The pointer's path is laid on the ground it passes over, as a track pressed into the snow that fades in about a second and a half, and the mist thins around the pointer. Both are drawn by the mountain's own shaders, so a ridge hides the track as it hides a light.
- **The fallback**, if the track costs too much of a frame: a short ember line that follows the pointer over the picture. The two are measured on the same view and the table goes in the log.
- **Over words and controls** (the field, the card, links) the browser's own pointer stays, so text can be selected and nothing feels broken.
- **Less motion asked for, or a touch screen:** no ring and no trail.

## Edge cases
- **A set's marker is behind the mountain** after a drag: picking the set turns the view to it.
- **A narrow window:** the card is a sheet over the lower half, and the mountain stays above it.
- **Less motion asked for:** the view is on the set at once, and the route is simply there.
- **The chatbot doesn't know** something on the card: the light lands in the mist, as for any question. A test asks every question on every card against the search, so this is found before a visitor finds it.
- **Georgian:** the names of the sets, the gear and every line of the card exist in both languages; the shop's name stays "Kazbek".

## Settled while grilling
- **Is this in `docs/product.md`?** No. It is a new way into the site, so it needs the owner's yes. He gave the direction in the project chat on 21 Dec 2026; the yes is on the picture.
- **Three sets or a builder?** Three fixed sets. The owner asked for no picking, just three sets.
- **Why these three places?** They are where the real route changes character: the end of the walking path, the hut across the glacier, the summit. Each needs gear the one below doesn't.
- **Why not "4 day summit" and the like?** The owner wanted abstract names. Trail, Alpine and Summit say how high, in one word each, and translate.
- **A radar chart, really?** The owner showed one and left the choice open. It is the form games use for exactly this, a character's stats, and with six corners and three sets it stays readable. Two things keep it honest: every corner prints its real figure, and each axis runs to the Summit set's value, said in a line under the chart. Bars were the other option; they compare better and look like a report.
- **Why is "days" a corner and "exposure" or "difficulty" not?** There is a real number for days. Exposure has none, and the steepness our elevation data gives (26° at most) hides the 40° of ice under the summit that guides report, so it would mislead. The route's grade goes in the card's first line instead.
- **Four of the six corners grow with height. Is the shape honest?** It is what the route is: higher means longer, colder and more days. Each corner prints its figure, so nobody has to read the area.
- **Does the shop sell everything the summit needs?** It does now. The first pictures said "rent" and "from your guide" for the ice axe, harness, helmet and rope, to avoid inventing products. The owner said to add them, since nothing is sold and the whole shop is made up. That is right: the whole shop is invented, and the chatbot can only repeat what the shop's files say, so seven products were added. The field notes still say the guide usually brings the rope, because the sources do.
- **Do the lights lose their meaning?** They keep the half people could read, height for sureness, and trade the other half for one they can: which set the question was about.
- **Does pressing the card send the question at once?** Yes. One press, one answer. The question shows above the answer, so the visitor sees what was asked.
- **What does the agent need?** To read `store/sets.json` and place an order for a set's lines. That is the next spec, not this one.
- **Is anything here a heavy job ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md))?** Making the chatbot's search data again, once, after the pages and names change. It goes through `harness/heavy`.
- **Which hard blocks does this need?** None new. The lookups for coordinates go to OpenStreetMap's public search with no personal data in them.
- **Does it fight an ADR?** No. [ADR 0008](../adr/0008-parts-share-only-the-shop.md) is kept by putting the sets and the notes in `store/`. [ADR 0014](../adr/0014-the-demo-site-is-typescript-and-three-js.md) holds: the route and markers are drawn by the same scene.

## Done when
In Chrome on the owner's Mac, with the real chatbot, in English and in Georgian:
1. The three markers stand at their heights, and picking each turns the view, draws the route and opens its card.
2. Every figure on each card matches the shop's data or its named source.
3. Pressing each kind of thing on a card (gear, danger, skill, tip) gets an answer with a source, and its light lands on that set's stretch.
4. A typed question still works, and "I don't know" lands in the mist.
5. With less motion asked for, nothing moves by itself.
