// The test results as they are published at dashboard/ (part 3's own page). The site reads that page by
// its address and never by import (ADR 0008).

export interface ResultsPage {
  readonly body: readonly Element[];
  readonly styles: readonly string[];
  // What the browser may fetch while the styles load.
  readonly early: readonly HTMLLinkElement[];
  readonly program: string;
}

// The dev server doesn't give a folder's index.html for the folder.
const PLACE = import.meta.env.DEV ? "dashboard/index.html" : "dashboard/";

export async function loadResultsPage(): Promise<ResultsPage> {
  const at = new URL(PLACE, document.baseURI);
  const reply = await fetch(at);
  if (!reply.ok) {
    throw new Error(`The test results didn't load (${reply.status}).`);
  }
  const page = new DOMParser().parseFromString(await reply.text(), "text/html");
  // The parsed page has this one's address, so its own files have to be told where they are.
  for (const [name, nodes] of [
    ["href", page.querySelectorAll("head link")],
    ["src", page.querySelectorAll("script, img")],
  ] as const) {
    for (const node of nodes) {
      node.setAttribute(name, new URL(node.getAttribute(name) ?? "", at).href);
    }
  }
  const links = [...page.querySelectorAll<HTMLLinkElement>("head link")];
  const styles = links.filter(({ rel }) => rel === "stylesheet").map(({ href }) => href);
  const program = [...page.scripts].find(({ type }) => type === "module")?.src;
  if (!(program && styles.length > 0 && page.querySelector("main #field"))) {
    throw new Error("The test results aren't the page this site knows.");
  }
  return {
    body: [...page.body.children],
    styles,
    early: links.filter(({ rel, as }) => rel === "modulepreload" || as === "fetch"),
    program,
  };
}
