# The public dashboard
Status: built (branch `claude/public-dashboard`; seen in a real browser from the built site on the Mac on 22 Dec 2026, English and Georgian, desktop and phone width. Not published yet)

## What people get
A visitor of the demo site opens `/dashboard/` from a small link on the mountain page and reads how the stack was measured: which model answers best and what it costs, how well the judge agrees with the labels, and which attacks were stopped. In English or Georgian.

## How it works
It is the dashboard of part 3 ([quality-dashboard.md](quality-dashboard.md)) as plain files, with the saved runs and nothing else.

```bash
cd quality && uv run python -m quality.web.export ../site/public/dashboard
```

writes the page, its fonts, the five brand files it uses and `measured.json` (the saved runs of models, judges and attacks) into the site's folder. The copy is kept in git, and a test in `quality/tests/test_export.py` fails when it is older than the page or the runs. The site's build copies it as it is. `<html data-public>` tells the page it is this copy:

- The first screen has three numbers from the saved runs instead of the sky of conversations: right answers of our pick, attacks stopped, and labeled answers the judge agreed on.
- "Requests", which is live traffic, is left out. Models, judge and attacks are as on the Mac.
- It fetches `measured.json` once and asks nothing else.
- The export refuses a folder that holds anything but an earlier copy, so a wrong path can't remove the site's files.
- The logo leads back to the mountain. `?lang=en` or `?lang=ka` picks the language.

The link on the mountain page is the demo site's ([demo-site.md](demo-site.md)): `site/src/web/links.ts` draws it only where `VITE_DASHBOARD_URL` is set, so the published page has none until that points at `/dashboard/` and carries the language as `?lang=`.

## Rules it must follow
- **No made-up numbers** (rule 8). Every number is from a saved run and has its date. Practice runs say "practice questions", on the first screen and above the model charts.
- **No practice traffic shown as real.** The copy has no traffic at all.
- **No secrets, no keys, no model calls.** It is files. The site's content policy in `site/public/_headers` already covers it: everything comes from the site itself.
- **Parts don't import each other** (ADR 0008). The export is part 3's own command and reads the brand from `store/`. The site only holds the result.

## Edge cases
- **A run is missing.** Its section says it is not measured yet, and its number is left off the first screen.
- **`measured.json` can't be read.** The sections say "not measured yet"; nothing breaks.
- **The copy is stale.** The test fails, and names the command.
- **More models.** The model section draws whatever the saved run holds, so the six of the comparison need no change here.

## Settled while grilling
- **A second page, written for the public?** No. Two pages would drift apart, and the approved look is this one. One switch in the same page costs about twenty lines.
- **Serve it from the gateway, behind the Worker?** No. That needs a program running somewhere and a way in from outside. Files can't leak traffic or take a request.
- **Show the traffic of the live demo?** Not now. It would need the live chat to keep numbers and hand them over; that is the live chat's to offer once it runs. Until then an empty sky would look broken, so the first screen changes.
- **Build the copy in the site's build?** No. The site's build would have to run Python from another part. A kept copy with a test that it is fresh is simpler, as with `site/public/saved`.
- **The red team's saved run is older than the chatbot's reply check** ([hot.md](../hot.md)). The page says these are practice runs that the final run replaces, and the attack section has its date.
- **Which hard blocks does this need?** None.

## Done when
On the published site, in a real browser: `/dashboard/` opens from the mountain page's link in both languages at desktop and phone width, the three numbers match the saved runs, and the browser makes no request other than the page's own files.
