// Building the page's elements. Words go in as text, never as HTML.

import iconsUrl from "../../../store/brand/icons.svg?no-inline";

const SVG = "http://www.w3.org/2000/svg";
type Attributes = Readonly<Record<string, string | number>>;
type Children = readonly (Node | string)[];

function fill<E extends Element>(made: E, attributes: Attributes, children: Children): E {
  for (const [name, value] of Object.entries(attributes)) {
    made.setAttribute(name, String(value));
  }
  made.append(...children);
  return made;
}

export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attributes: Attributes = {},
  ...children: Children
): HTMLElementTagNameMap[K] {
  return fill(document.createElement(tag), attributes, children);
}

export function svg(tag: string, attributes: Attributes = {}, ...children: Children): SVGElement {
  return fill(document.createElementNS(SVG, tag), attributes, children);
}

export function button(attributes: Attributes, press: () => void, ...children: Children): HTMLButtonElement {
  const made = el("button", { type: "button", ...attributes }, ...children);
  made.addEventListener("click", press);
  return made;
}

// A drawing from the shop's icon file.
export function icon(id: string, attributes: Attributes = {}): SVGElement {
  return svg("svg", { "aria-hidden": "true", ...attributes }, svg("use", { href: `${iconsUrl}#${id}` }));
}

// Writing a part again removes the button that was pressed. Whoever got there with the keyboard goes
// on from the button that took its place.
export function keepingFocus(parts: readonly HTMLElement[], write: () => void, next: () => HTMLElement | null): void {
  const held = parts.some((part) => part.contains(document.activeElement));
  write();
  if (held) {
    next()?.focus({ preventScroll: true });
  }
}
