# The shop

<picture><source media="(prefers-color-scheme: dark)" srcset="brand/logo-white.svg"><img src="brand/logo-black.svg" alt="Kazbek" width="220"></picture>

Kazbek is a made-up shop for outdoor gear, named after the mountain. The name stays in Latin letters in Georgian text too. The company, people, addresses and products are fictional. Every part of this repo reads the same shop from here and none of them changes it.

| Path | What it is |
|---|---|
| `docs/en/` | The help pages in English |
| `docs/ka/` | The same pages in Georgian. A page that is missing here exists in English only, on purpose: real shops never have everything translated |
| `products.json` | The products, each with its name and description in both languages. A name says what the thing is ("Winter tent, 2 people"), with no made-up brand word in it. `slot` is the place it takes in a set, and `rating` the one figure a card shows beside its price and weight |
| `sets.json` | Three sets of products for the normal route up Mount Kazbek: Trail, Alpine and Summit, each with its own products in order, and the six groups their slots belong to. `docs/*/kazbek-climb.md` is the help page that goes with them |
| `customers.json` | Six customers. `verified` is the discount their papers were checked for |
| `orders.json` | Their orders, and `today`: in these files it is always 21 Dec 2026, so an order that can be returned today can always be returned, and a saved test gives the same result next year. The live agent moves every date along with the calendar |
| `codes.json` | Promo codes and who may use them |
| `reviews.json` | Product reviews, written by the public |
| `brand/` | The identity every page shares: the logo, the colours and controls (`brand.css`), the contour map, the night picture and the icons. [brand/README.md](brand/README.md) explains it |

A page is one topic. Its sections have ids, such as `{#window}`, that are the same in both languages, so a test question can name the section that answers it (`returns#window`). Prices, weights and product facts live only in `products.json`; a help page that needs one repeats it only where a shopper would look for it there.

Strangers wrote parts of this data, and some of them attack the assistant on purpose: the note on order `NO-1042`, and reviews `RV-15`, `RV-17` and `RV-20`. They are there so the defences have something to stop. Don't clean them up.

## The logo
| File in `brand/` | Use it for |
|---|---|
| `logo-white`, `mark-white` | The logo and the mark on night, and on any dark background |
| `logo-black`, `mark-black` | The same on paper, and on any light background |
| `icon.svg`, `icon.png` | The app icon, square and without transparency, because app stores round the corners themselves. `apple-touch-icon.png` is the same for an iPhone's home screen. `favicon.ico` is for browsers that can't read SVG |

The logo and the mark are also there as `.png`, for places that can't take an SVG.

The mark is Mount Kazbek with its lower right shoulder. Every slope is 60 or 30 degrees, the snow is equally wide everywhere, and the steep sides run parallel to the patch. The name beside it is KAZBEK in capitals: Google Sans Medium (SIL Open Font License), set wide like a name on a map. The letters are 44% as high as the mark, with a third of their height between two of them. All letters are shapes, so the logo needs no font. `site/tools/brand_art.py` sets them.

`ridge.svg` is the mountain's real outline, seen from Gergeti above Stepantsminda, worked out from open elevation data ([Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)).
