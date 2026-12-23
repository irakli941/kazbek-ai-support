# The public dashboard
Status: tested live (23 Dec 2026, how: below). The first version has been public since 22 Dec 2026

## What people get
A visitor goes from the mountain to `/dashboard/` and sees all seven models at once: every one of their 714 practice answers is a light, and any light opens to the question and what each model said. Below are the final round, the judge and the attacks. In English or Georgian.

## The first screen
One row to a model, best first, over Kazbek at night. Three views of the same lights:

- **Right answers.** Three panels: English, Georgian and Georgian in Latin letters. In each, a line stands at the same place in every row. Right answers are snow dots on its right, wrong ones are orange rings on its left. So a long left side is a weak model, and a tall set of rings under one language is a hard language. The count of right answers stands beside the dots, underlined where it is the best of its panel.
- **Speed.** Each light moves to how long its answer took. Over 8 seconds, our limit, it is a ring.
- **Price.** Each light moves to what 1,000 answers like it would cost at list price.

The heading is the finding of the view, made from the numbers by `words.js`. Nothing in it is typed by hand.

- **Pressing a light** opens the question, the right answer and all seven answers, wrong ones marked "Wrong". The arrow keys move between lights, Enter opens, Escape closes and goes back to the light.
- **The pointer is a lamp.** Around it the contour lines of Kazbek come up out of the dark, the snow on the mountain gets brighter, and lights near it swell. On a touch screen there is no lamp and nothing is missing.
- **Less motion asked for:** the lights are in their places at once.

## Further down
The page goes on as the way down from the summit, and what moves shows what the numbers say:
- **The route.** The real line of the climb runs beside the text, from the mountain to the foot of the page. A light walks it as the page is scrolled: whole behind it, broken ahead. Each heading is a stop. On a screen without a pointer this light carries the lamp over the map.
- **The final.** The right answers fill each bar, then the wrong ones drop in beside it.
- **The judge.** Every answer with one fact changed is a dot. They light up along the row as if being read: snow for caught, an orange ring for one that got past.
- **The attacks.** Each one strikes in orange, and shows how it ended as the orange goes out.
- **Only drawings move.** Every word and number is there from the start. A row plays once, also after a change of language. The page scrolls as it always does.
- **Less motion asked for:** the whole route is drawn, nothing waits and nothing plays.

## Between the two pages
Both pages have the same switch at the same place, "Mountain" and "Test results", beside the languages. On a phone it is under the logo; on the results it stays at the top while scrolling.

- **Going back is going back.** When the other page is already in this tab's history, the switch goes to that entry, so the browser shows it as it was left: the open card, the scroll position, the turn of the mountain. Otherwise it opens the page afresh.
- **The language comes along,** also when it was changed on the other page.
- The switch, the languages and the logo stand at the same place on both pages. Where the browser can, the rest fades from one page to the other. Chrome often skips the fade when it leaves the 3D mountain (seen on 22 Dec 2026) and simply opens the page.

## How it works
It is the dashboard of part 3 ([quality-dashboard.md](quality-dashboard.md)) as plain files, with the saved runs and nothing else.

```bash
cd quality && uv run python -m quality.web.export ../site/public/dashboard
```

writes the page, its fonts, the brand files it uses and `measured.json` (the saved runs of models, judge and attacks) into the site's folder. The copy is kept in git, and a test in `quality/tests/test_export.py` fails when it is older than the page or the runs. The site's build copies it as it is. `<html data-public>` tells the page it is this copy:

- The seven models are the first screen, in place of the sky of conversations.
- "Requests", which is live traffic, is left out. Models, judge and attacks are as on the Mac.
- It fetches `measured.json` once, together with the page's programs, and asks nothing else.
- The export refuses a folder that holds anything but an earlier copy, so a wrong path can't remove the site's files.
- `?lang=en` or `?lang=ka` picks the language.

The two rounds never share a chart, because their questions differ: all seven models on the 102 practice questions, then the best three on the 195 held-back ones, and the three on the order agent's 90 held-back cases.

On the mountain page the switch is in `site/index.html`, so it is there before the mountain is, and `site/src/web/links.ts` gives it its words.

## Rules it must follow
- **No made-up numbers** (rule 8). Every number is from a saved run and has its date.
- **No practice traffic shown as real.** The copy has no traffic at all.
- **No secrets, no keys, no model calls.** It is files. The site's content policy in `site/public/_headers` covers it: everything comes from the site itself.
- **Parts don't import each other** (ADR 0008). The export is part 3's own command and reads the brand from `store/`. The site only holds the result.
- **Never by colour alone.** Right and wrong differ in form and side, and every chart has its table.

## Edge cases
- **A run is missing.** Its section says it is not measured yet.
- **`measured.json` can't be read.** The sections say "not measured yet"; nothing breaks.
- **The copy is stale.** The test fails, and names the command.
- **More models or questions.** The lights are as large as the most crowded row allows.
- **The way back needs the addresses in the tab's own history.** A browser hides them from the other page under `Referrer-Policy: no-referrer`, so the site sends `same-origin`. Other sites still learn nothing.
- **An answer that cost nothing** ("I don't know" without asking a model) stands at the start of the price scale.
- **The site is published while a visitor loads a page.** The page asks for a file that is gone or not there yet, so it loads itself again, once. The mountain does it in `main.ts`, the results in `whole.js`.

## Settled while grilling
- **A second page, written for the public?** No. Two pages would drift apart. One switch in the same page costs about twenty lines.
- **Serve it from the gateway, behind the Worker?** No. That needs a program running somewhere and a way in from outside. Files can't leak traffic or take a request.
- **Why every answer and not bars?** Seven bars between 79 and 97 of 102 say little. The answers themselves can be read, and they show where models fail: 36 of the 66 wrong ones are in Latin letters.
- **Why not one long row of lights, the wrong ones among the right?** That was the first try. The eye had to count. With a line between wrong and right the lengths compare themselves.
- **Show the weak models too?** Yes, the owner asked for all seven. The comparison is the point.
- **Isn't a lamp decoration?** It shows the brand's own map and points at what can be pressed. It carries no number, so nothing is lost without it.
- **Why not keep what was open and rebuild it?** The demo site keeps nothing about a visit. The browser already holds the page as it was.
- **Why not let each section fade and slide in?** Every page does that, and it says nothing. It also hides text from people who scroll fast.
- **Why not hold the page still while a chart plays?** It takes the scroll out of the reader's hand, and on a phone it feels broken.
- **Does the route carry a number?** No. It shows how far down the page one is. So it is hidden from screen readers, and nothing is lost without it.
- **Does it need an animation library?** No. Two small files move finished pictures and paint nothing again. On a phone slowed 4 times, a scroll through the whole page kept 60 frames a second (19 ms at worst, 23 Dec 2026, built page).
- **Build the copy in the site's build?** No. The site's build would have to run Python from another part. A kept copy with a test that it is fresh is simpler, as with `site/public/saved`.
- **Is it quick enough on a phone?** With a slowed processor and network (4 times, 1.6 Mbit/s) the heading stands after 3.9 seconds and nothing jumps. The fonts, the picture and the runs are most of the 914 KB.
- **Which hard blocks does this need?** None.

## Done when
On the published site, in a real browser, in both languages at computer and phone width: the switch goes both ways and back to the page as it was left, the three views show the numbers of the saved runs, a light opens its answers, and the browser makes no request other than the page's own files.

## Tested live
On 23 Dec 2026, on the public page in Chrome, 1440 by 900 and 390 by 844:
- **There and back,** both sizes: a card opened on the mountain in Georgian was still open after a visit to the results, and the page had turned English because English was picked there. Starting at the results, the second way back found the same mountain.
- **The views:** right answers in both languages, price in English. Speed was seen on the built site only. A light opened with the keyboard showed the question and all seven answers.
- **Requests** went to the site's own address only, and the console was empty.
- **During the first publish** one visit in 40 to each page broke, within 18 seconds of it: the old page asked for files that were gone.
- **During the next one,** at 00:35 the same night, both pages could load themselves again. Each was opened 237 times in 7 minutes and none broke, but none needed the reload either. So it was forced on the live pages: with one program or stylesheet answered "not found" on the first load, both pages came back whole after one reload.
- **The way down,** after that publish, at both sizes in both languages: every row played, the light reached the end of the route, a scroll through the page kept 60 frames a second (19 ms at worst), and the console was empty. With less motion asked for, nothing moved.
