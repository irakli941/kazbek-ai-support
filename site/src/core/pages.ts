// The site has two pages, the mountain and the test results. Going to the other one goes back to it
// where the visitor has been there already, so the browser shows it as they left it.

export interface Entry {
  readonly key: string;
  readonly index: number;
  readonly url: string | null;
}

// The nearest place in this tab's history with that page, or nothing when it wasn't open here yet.
export function lastSeen(entries: readonly Entry[], here: number, page: URL): Entry | undefined {
  return entries
    .filter(({ url }) => url !== null && new URL(url).pathname === page.pathname)
    .toSorted((a, b) => Math.abs(a.index - here) - Math.abs(b.index - here))[0];
}
