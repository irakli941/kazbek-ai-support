# Kazbek: the identity

<picture><source media="(prefers-color-scheme: dark)" srcset="logo-white.svg"><img src="logo-black.svg" alt="Kazbek" width="220"></picture>

One mountain, measured. Kazbek in snow and rock, in black and white, drawn from its real heights, with one orange for what we draw on it. The owner said yes to this on 21 Dec 2026, after turning down a green version ("it's a snowy mountain, not a forest"). The look to learn from is [Ridgeline](https://topography.webflow.io/): a black-and-white mountain, contour lines, one orange, coordinates as small print.

Every page takes its colours, sizes and controls from [brand.css](brand.css). A page that needs a colour or a control that isn't there adds it there, not in its own file.

## Two surfaces
| Surface | What lives on it | Ground | Text |
|---|---|---|---|
| **Night** | The world: the demo site and the dashboard | Night `#0d0e0f` | Snow `#ece8df` |
| **Paper** | Things you hold and sign: the refund receipt, the READMEs, the chat pages a reader runs on their own computer | Snow `#ece8df` | Ink `#141516` |

Paper is the class `paper`. It swaps the colours a part is made of, so a button is written once.

## Colour
| Name | Value | Use | Contrast |
|---|---|---|---|
| Night | `#0d0e0f` | The page | |
| Slope | `#17181a` | A panel that opens | |
| Rock | `#7f8388` | Quiet marks, the bars of the others in a chart | 5.1 to 1 on night |
| Snow | `#ece8df` | Text, and our own bar in a chart. A warm white, so it doesn't glare | 15.8 to 1 on night |
| Ember | `#e8703a` | Orange for lines and small marks. Its glow is `#ff9457` | 6.3 to 1 on night |
| Rust | `#bd4f18` | Orange for fills that carry white text, and for marks on paper | 4.9 to 1 under white |
| Glacier | `#6490e8` | A second series in a chart, and the Alpine tier. Nowhere else | 6.2 to 1 on night |
| Dawn | `#e8bd54` | The Summit tier. Nowhere else | 10.9 to 1 on night |
| Ink | `#141516` | Text on paper | 15.0 to 1 on snow |
| Grey | `#5c5f63` | Quiet text on paper | 5.3 to 1 on snow |
| Fold | `#d9d3c6` | Lines on paper | |

- **Orange is what we draw on the mountain:** a light, the summit, a route, the one main action. It never colours a surface, and a page has one main action at most.
- **No green, no pink, no violet, no gradient on data.**
- **Gold is not a second orange.** Dawn marks the Summit tier and nothing else, so ember keeps its one meaning.
- The contrasts were measured with the `dataviz` skill's checker on 21 Dec 2026.

## The logo
One colour: `logo-white.svg` on night, `logo-black.svg` on paper, and the mark alone (`mark-white.svg`, `mark-black.svg`) where the name doesn't fit. The name is KAZBEK in capitals, in Google Sans Medium, set wide like a name on a map; the first logo had "Kazbegi Outdoor" in two heavy lines, and the owner found it too much. It has Latin letters only, and the shop is "Kazbek" in Latin letters in Georgian text too. The orange and green `logo-en.svg` and `mark.svg` are the old look. The two chat pages still load them, and they go when those pages move to paper.

## Type
Google Sans (SIL Open Font License), because it draws Georgian as well as Latin. Each part ships its own copy of the font files.

- Sentence case everywhere. Georgian has no capitals, so a look that needs them breaks in one of our two languages.
- Titles are weight 500 and tight. A Georgian title is set a step smaller and looser: its letters are rounder and its words longer.
- Figures line up in columns (`font-variant-numeric: tabular-nums`) wherever numbers are compared.
- Small print, for coordinates, heights and credits, is 12 to 13 px in the quiet colour, in plain figures.

## Shape and controls
Three ways were drawn side by side on the mountain, on the map and on paper (21 Dec 2026):

| Way | For | Against |
|---|---|---|
| Pills, as before | Familiar | The look of a consumer app. Soft where everything else is measured |
| **Map labels: rectangles and hairlines** | Reads as part of the map: a label, a legend, a scale bar | Plainer. It needs the orange to mark the main action |
| A corner cut at the logo's 60 degrees | Ours alone | Reads as a game menu |

- **A button** is a rectangle with a 2 px corner, 40 px high. Snow with ink text; `quiet` is a hairline with no fill; `go` is rust with white text, for the one main action. It gives 3% under a press, in 0.16 s.
- **A choice among a few** (a period, a language) is a scale bar: words on a line with a tick at each end. The chosen word is bright, with a bar on the line. Class `choices`.
- **The language** is two links in such a row, each the language's full name in its own letters: English, ქართული. No codes, no flags. Choosing one changes the words in place, puts `?lang=ka` in the address so a link opens in that language, and is remembered. A first visit follows the browser.
- **Corners:** 2 px on controls and chart marks, 4 px on panels, none on paper. Lines and space before boxes: a panel appears only where something opens.
- The subject owns the middle of the screen. Words stand at the edges, all on one margin (`--edge`).

## The map
`contours.webp` is the brand's one pattern, and it is real: the contour lines of Kazbek, one every 100 metres and a heavier one every 500, from the same heights the 3D mountain is built from. It shows 17.1 by 10.7 km around the summit, north up. The same lines lie on the slopes of the 3D mountain.

- Large and quiet: behind a panel, an empty page, a loading state. Under text only at 8% ink on paper: there quiet text keeps 4.55 to 1 on the darkest line. At 13% it had 4.1.
- The summit is marked in ember, with "Kazbek, 5,054 m" and "42.6967° N, 44.5183° E" as small print.

`kazbek-night.jpg` is the demo site's still frame in black and white, under more sky. Both pictures are made by `site/tools/brand_art.py`; run it again when the mountain changes. Credits: Terrain Tiles by Mapzen (EU-DEM, SRTM) and Sentinel-2 cloudless by EOX, as on the demo site.

## The light
A light is one conversation, on the mountain and in the dashboard. Every light is ember. Its form says how it went, so it never depends on telling colours apart:

| Form | Means |
|---|---|
| A solid ember heart | Answered, and backed by its sources where that was checked |
| An empty snow-white ring | Nothing to check, such as an honest "I don't know" |
| An ember heart inside a snow-white ring | Look here: a question that waits to be pressed, no model answered, or the check found the answer not backed |

The test results have lights of another kind, one for each answer of a model: a snow dot is right, an ember ring is wrong, and they stand on two sides of a line.

The chosen light grows by half and gets a hairline to its label. It gets no ring of its own, so a ring always means state. A light arrives with one pulse of 0.9 s, then stays still.

## Icons
`icons.svg` has them: `light`, `up`, `page`, `kept`, `stand-in`, `stopped`, `receipt`, `time`, `go`. The three tier marks are `tier-trail`, `tier-alpine` and `tier-summit`. They are drawn for us on a 24 px grid with a 1.75 px line, on the logo's two angles, 60 and 30 degrees. No icon library.

The gear drawings are in the same file, 46 of them, as `gear-<tier>-<slot>`, such as `gear-summit-boots`. Every tier has its own drawing of a piece: a hiking boot, a mountain boot, a tall double boot. So a drawing goes only with a product made for that tier. One product in two sets keeps one drawing. They sit on a 32 px grid. Give the `svg` the class `gear`; it sets the line, 1.75 px at 32 to 48 px and finer in the big drawing.

| Tier | Slots drawn |
|---|---|
| All three | `pack`, `poles`, `boots`, `shell`, `fleece`, `headlamp`, `first-aid` |
| Trail only | `water-filter` |
| Alpine and Summit | `tent`, `sleeping-bag`, `mat`, `down-jacket`, `gloves`, `glasses`, `crampons`, `stove`, `gas`, `pot` |
| Summit only | `ice-axe`, `harness`, `helmet`, `rope` |

## Tiers
A set of gear has a tier, as an item has in a game: the higher the tier, the rarer its colour and the richer its frame.

| Tier | Colour | Mark | Frame |
|---|---|---|---|
| Trail | Snow | `tier-trail`, one peak | A hairline, nothing more |
| Alpine | Glacier | `tier-alpine`, two peaks | A glacier edge with a bright top line. Each item square has a cold wash from below |
| Summit | Dawn | `tier-summit`, three peaks | A gold edge with a bright top line and a soft glow round the card. Each item square is lit from below |

- Put `tier-trail`, `tier-alpine` or `tier-summit` on the card. `--tier` is then its colour, and `tier-card` and `tier-slot` draw the frames.
- A tier is never colour alone: its mark and its name go with it.
- The drawing gets richer with the tier too: plain snow lines for Trail, a glacier body and details for Alpine, a gold body, gold parts and a glow for Summit. The main lines, the numbers and the prices stay snow.
- Pieces are shown in groups: Carry (pack, poles), Shelter (tent, sleeping bag, mat), Wear (boots, shell, down jacket, fleece, gloves, glasses), Climb (crampons, ice axe, harness, helmet, rope), Kitchen (stove, gas, pot) and Essentials (headlamp, water filter, first aid).
- Pointing at a piece, reaching it with the keyboard or tapping it opens its card: `tier-item` with a `tier-stage` for the big drawing and `tier-facts` for the name in the tier's colour, the tier with its mark, the group, and two or three numbers from `products.json`. It opens from the square, as a panel does.
- No product photos. A free one shows a real brand's product, and ours are made up.
- The wash in an item square is light on a frame, not a gradient on data.
- Night only. On paper a tier is its mark and its name.

## Motion
Things move when the data changes or when you act. Nothing moves to decorate.

- First light on the demo site takes 9 seconds: the snow goes from grey to white. Then the mountain drifts, one turn in 260 seconds.
- A panel opens from the thing you pressed, in 0.22 s, and closes in 0.16 s. The curve is `--out`.
- A number never counts up for show. It changes when the data does.
- Where there is a mouse, the test results have a lamp: the map and the snow come up around the pointer. It lights what is there and adds nothing.
- Scrolling down the demo site, the mountain sinks to the foot of the window and the test results rise over it. The scroll drives it and is never held. The logo, the switch and the languages stay in place.
- Asked for less motion, everything rests and nothing stays hidden.

## Charts
- The finding comes first, as a sentence, before the chart that proves it.
- Black and white first: snow is the one we point at, rock is everything else, ember says look here. Glacier is the only other colour, for a second series. A third series gets its own small chart, or a dashed line with its name on it.
- One scale per chart. Marks are thin, with a 2 px corner. Names sit on the marks where they fit.
- Every number has its count, every price says "list price", and every chart has its table.

## Voice
Short, plain and exact, in both languages. Georgian is written, not translated word for word.

| We say | Not |
|---|---|
| 104 conversations today would have cost $0.04 at list price. We paid nothing. | Enterprise-grade cost optimisation at scale. |
| 53 of 69 checked answers were backed by their sources. | Groundedness score: 77%. |
| The gateway isn't running, so there are no numbers to show. Start it with: `uv run quality` | Oops, something went wrong. Please try again later. |

## The parts on paper
For the chatbot's page and the order agent's page. Both load `brand.css` and put `paper` on the body.

- **Top bar:** the black logo, and the languages as a scale bar with their full names. No menu.
- **What the shopper wrote:** a line of its own above the answer in the chatbot, which forgets each question. An ink rectangle on the right in the agent's chat, which is a conversation.
- **Answer:** text straight on the ground, no bubble. A source mark is a numeral in a 20 px outlined square, with a larger area to press.
- **Panels** (a card to confirm, "Why this answer", the desk): the panel tint, a hairline, 4 px corners, no shadow.
- **Orange** is the send button, and the frame of a message that something failed. Confirm and Approve are plain ink buttons, so a page never has two main actions.

## The parts on the mountain
For the demo site's asking, answer and refund steps.

- **The route:** on the results page it runs beside the text, and a light walks it. On the mountain: ember, whole up to the highest stop reached, thinner and broken past it, with a dark edge so it reads on lit snow.
- **A stop's name:** in its tier's colour on night at 78%, with its place and height under it and the `up` icon. The two lower ones stand beside their lights, the summit's over it.

- **Question field:** 48 px high, 2 px corner, night at 72% behind it, a hairline in snow at 45% that goes to full snow when focused. The placeholder is quiet. Send is a 36 px rust square inside the right end, with the `up` icon.
- **Answer:** text straight on the scene, no bubble. The question again above it, 14 px and quiet. The answer at 20 px, at most 34 characters to a line on a wide screen. A source mark is a numeral in a 16 px outlined square. Under it one row: "Why this answer" as a link, then small print such as "1 page, 1.0 s, $0.00008".
- **"Why this answer":** a panel under its link, growing from the top left. Slope at 88%, a hairline, 4 px corners. One row for each passage: number, page title, "cited" in rock, and a 2 px bar for its score. Then a hairline and one small line: model, time, tokens, list price.
- **Refund receipt,** the one paper thing on night: about 320 px wide, square, with a torn foot and dashed fold lines. `mark-black.svg` and "Refund to approve" on top, rows of label and value, the refund row bold, one grey note. "Swipe to sign" is a 48 px track with a 40 px rust square that follows the finger and completes past 85% or on a flick. A plain "Approve the refund" button does the same for a keyboard and a screen reader.
