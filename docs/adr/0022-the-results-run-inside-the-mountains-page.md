# 0022. The test results run inside the mountain's page

## Status
Accepted, 23 Dec 2026. Adds to [0008](0008-parts-share-only-the-shop.md) and [0014](0014-the-demo-site-is-typescript-and-three-js.md).

## Context
The demo site had two pages: the mountain, and part 3's test results at `/dashboard/`. Scrolling down from the mountain should lead into the results, with one mountain behind both ([spec](../specs/scroll-to-results.md)). Part 3 writes its page in plain JavaScript and CSS, and has it on its own port too. The two parts may not import each other, and both have a `.bar`, a `.field` and a `.stop` of their own.

## Decision
- **The site reads the published page by its address.** On the first scroll it fetches `dashboard/`, puts that page's body in a shadow tree under the mountain and starts its program (`site/src/services/results-page.ts`, `site/src/web/results.ts`). There is one copy of the results, and `/dashboard/` stays a page of its own.
- **The results know where they are.** `where.js` in part 3 says whether its program runs inside another page, and where its elements are. `inside.css` holds what differs there. Part 3 says nothing about who the other page is.
- **What the site may expect is written in a test:** a `main`, the styles, and one program (`site/tests/results-page.test.ts`). Anything else and the page shows a link to `/dashboard/` instead.
- **This is the one place where the site reads HTML.** The rule against it is there for what visitors and models write. This file is published with the site and nobody else writes to it. The rule's test names this one file.

## Not done, and why
- **An iframe.** It has a window of its own, so the results' first screen, dialog and header would take the frame's height for the window's.
- **Opening `/dashboard/` at the end of the scroll.** The scroll would stop at an edge, and scrolling back up would lead nowhere.
- **Writing the results again in the site.** Two versions of the same charts would drift apart.
- **One set of styles.** Half the class names of one part would have to change because of the other.

## Consequences
- A change to the results' page has to be looked at in both places. `harness/try` plays both.
- The results' program runs once for each visit to the page, and its state stays until the page is left.
- Code in the results uses `tree` and `page` from `where.js`, not `document`, to find its own elements.
