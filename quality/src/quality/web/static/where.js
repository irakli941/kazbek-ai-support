// Where this page lives: in a document of its own, or in a shadow tree inside the demo site's mountain
// page, which makes that tree under an element #results before it starts this program.

const inside = document.getElementById("results")?.shadowRoot ?? null;

export const isInside = inside !== null;
// What to look elements up in.
export const tree = inside ?? document;
// What carries the page's own classes.
export const page = inside?.querySelector(".inside") ?? document.body;
