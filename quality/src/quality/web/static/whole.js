// For some seconds after a publish a page can get files of two versions: one is missing, or two don't
// fit together. Then the page is loaded again, once. Not a module, so it is there before the others.
addEventListener("error", ({ target, error }) => {
  const isBroken = target instanceof HTMLScriptElement || target instanceof HTMLLinkElement || error instanceof SyntaxError;
  const [visit] = performance.getEntriesByType("navigation");
  if (!isBroken || (visit?.type ?? "reload") === "reload") return;
  // On a reload the remembered language comes before the link's (page.js), and page.js may not have
  // run yet to remember the link's.
  const asked = new URLSearchParams(location.search).get("lang");
  try {
    if (visit.type === "navigate" && ["en", "ka"].includes(asked)) localStorage.setItem("public" in document.documentElement.dataset ? "kazbek-lang" : "lang", asked);
  } catch {}
  location.reload();
}, true);
