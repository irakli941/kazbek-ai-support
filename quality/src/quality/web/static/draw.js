// The page's drawing tools. Nothing here knows words or where numbers come from.

const SVG = "http://www.w3.org/2000/svg";

// Everything is made as text. Nothing a model or a stranger wrote becomes HTML.
export function make(tag, props = {}, ...children) {
  const { css, data, aria, ...rest } = props;
  const node = Object.assign(document.createElement(tag), rest);
  for (const [name, value] of Object.entries(css ?? {})) node.style.setProperty(name, value);
  for (const [name, value] of Object.entries(aria ?? {})) node.setAttribute(`aria-${name}`, value);
  Object.assign(node.dataset, data);
  node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== ""));
  return node;
}

export function shape(tag, attributes = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children.flat().filter(Boolean));
  return node;
}

const words = (attributes, text) => Object.assign(shape("text", attributes), { textContent: text });

// The three forms a light has (store/brand/README.md). Its form says how it ended, not its colour.
export function light(state, x, y) {
  return [
    state === "none" ? null : shape("circle", { class: "glow", cx: x, cy: y, r: 11 }),
    state === "none" ? null : shape("circle", { class: "heart", cx: x, cy: y, r: 3.1 }),
    state === "good" ? null : shape("circle", { class: "ring", cx: x, cy: y, r: state === "bad" ? 7 : 3.4 }),
  ];
}

// One light alone, for the key beside the sky.
export function lightAlone(state) {
  return shape("svg", { class: `light ${state}`, viewBox: "0 0 24 24", width: 24, height: 24, "aria-hidden": "true" }, light(state, 12, 12));
}

// Prices run from a thousandth of a cent to a few cents, so each line is ten times the one below.
// The top line is the round price above the dearest conversation. The scale ends a little under
// the cheapest one, and has a line wherever a round price falls inside it.
export function priceScale(prices) {
  const paid = prices.filter((price) => price > 0);
  const top = paid.length ? Math.ceil(Math.log10(Math.max(...paid)) + 1e-9) : -3;
  const floor = Math.min(10 ** (top - 1) / 1.6, paid.length ? Math.min(...paid) / 1.6 : 1);
  const lines = [];
  for (let power = top; 10 ** power >= floor; power--) lines.push(10 ** power);
  return { lines, floor };
}

const HOUR = 3600;
const NARROWEST = 72; // pixels for one stretch of time, so its label has room
const BETWEEN = 26; // pixels left out between two stretches

// Traffic comes in bursts. A stretch is one burst; the quiet hours between two are left out,
// or a day's lights would sit in one sliver of a week. With too many stretches to fit,
// neighbours are joined until they do.
export function stretches(times, room) {
  for (let gap = HOUR; ; gap *= 2) {
    const found = [];
    times.forEach((at, index) => {
      if (index && at - times[index - 1] <= gap) found.at(-1).end = index;
      else found.push({ start: index, end: index });
    });
    if (found.length * (NARROWEST + BETWEEN) - BETWEEN <= room || found.length === 1) return found;
  }
}

const EDGE = { left: 64, right: 16, top: 30, bottom: 44 }; // the left is room for the prices
const INSIDE = 12;
const FREE = 14; // a conversation that cost nothing sits this far above the time line

// Where each light goes: along its stretch by its time, and up by its price.
function places(chats, parts, { lines, floor }, { width, base }) {
  const level = (dollars) => {
    if (dollars <= 0) return base - FREE;
    const share = Math.log10(dollars / floor) / Math.log10(lines[0] / floor);
    return base - FREE - 22 - share * (base - FREE - 22 - EDGE.top);
  };
  // Every stretch gets the room its label needs. A busy one gets more of what is left, but not
  // all of it: one light alone must still be findable.
  const spare = Math.max(0, width - EDGE.left - EDGE.right - BETWEEN * (parts.length - 1) - NARROWEST * parts.length);
  const weights = parts.map((part) => Math.sqrt(part.end - part.start + 1));
  const whole = weights.reduce((a, b) => a + b);
  let from = EDGE.left;
  for (const [index, part] of parts.entries()) {
    part.from = from;
    part.to = from + NARROWEST + (spare * weights[index]) / whole;
    from = part.to + BETWEEN;
  }
  const spots = [];
  for (const part of parts) {
    const [began, ended] = [chats[part.start].at, chats[part.end].at];
    for (let index = part.start; index <= part.end; index++) {
      const along = ended > began ? (chats[index].at - began) / (ended - began) : 0.5;
      spots.push({ x: part.from + INSIDE + along * (part.to - part.from - INSIDE * 2), y: level(chats[index].dollars) });
    }
  }
  return { spots, level };
}

// A scale bar for each stretch: a line, a tick at each end, and when it began and ended. A stretch
// shorter than a day says its hours. One that joins several days says its days instead.
function scaleBars(chats, parts, base, { clock, date }) {
  return parts.flatMap((part, index) => {
    const [began, ended] = [chats[part.start].at, chats[part.end].at];
    const days = ended - began >= 24 * HOUR;
    const newDay = !index || date(began) !== date(chats[parts[index - 1].end].at);
    const wide = part.to - part.from > 150 && clock(ended) !== clock(began);
    return [
      shape("path", { class: "scale", d: `M${part.from} ${base - 4}v8M${part.from} ${base}H${part.to}M${part.to} ${base - 4}v8` }),
      words({ class: "tick", x: part.from, y: base + 20 }, days ? date(began) : clock(began)),
      days ? words({ class: "tick", x: part.from, y: base + 37 }, `– ${date(ended)}`) : null,
      !days && newDay ? words({ class: "tick", x: part.from, y: base + 37 }, date(began)) : null,
      !days && wide ? words({ class: "tick", x: part.to, y: base + 20, "text-anchor": "end" }, clock(ended)) : null,
    ];
  });
}

// The light nearest to the pointer, so a small light needs no careful aim.
function nearest(spots, svg, event) {
  const { x, y } = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
  let [best, least] = [0, Number.POSITIVE_INFINITY];
  spots.forEach((spot, index) => {
    const away = (spot.x - x) ** 2 + (spot.y - y) ** 2;
    if (away < least) [best, least] = [index, away];
  });
  return best;
}

// `chats` is [{at, dollars, state}] in the order they happened. `fresh` holds the times of the ones
// that weren't there at the last look, and `first` says nothing was there before.
export function drawSky({ chats, width, height, name, axis, money, clock, date, fresh, first, onPick }) {
  const base = height - EDGE.bottom;
  const scale = priceScale(chats.map((one) => one.dollars));
  const { lines } = scale;
  const parts = stretches(chats.map((one) => one.at), width - EDGE.left - EDGE.right);
  const { spots, level } = places(chats, parts, scale, { width, base });

  const groups = chats.map((one, index) => {
    const { x, y } = spots[index];
    const isNew = fresh.has(one.at);
    const group = shape("g", { class: `light ${one.state}${isNew ? " new" : ""}` },
      isNew ? shape("circle", { class: "pulse", cx: x, cy: y, r: 4 }) : null,
      light(one.state, x, y));
    group.style.setProperty("--i", index);
    return group;
  });

  const needle = shape("line", { class: "needle" });
  const tag = words({ class: "tag" }, "");
  const lights = shape("g", { class: first ? "lights first" : "lights" }, groups);
  // The chosen light is drawn again here, larger and above the rest. Moving its own node to the
  // front would start its arriving again.
  const chosen = shape("g", { class: "light picked" });
  let picked = -1;
  const svg = shape("svg", { class: "skyplot", viewBox: `0 0 ${width} ${height}`, width, height, role: "img", "aria-label": name },
    shape("defs", {}, shape("radialGradient", { id: "glow" },
      shape("stop", { offset: "0", "stop-color": "#ff9457", "stop-opacity": "0.5" }),
      shape("stop", { offset: "1", "stop-color": "#e8703a", "stop-opacity": "0" }))),
    words({ class: "tick", x: EDGE.left, y: 12 }, axis),
    lines.map((price) => shape("line", { class: "grid", x1: EDGE.left, x2: width, y1: level(price), y2: level(price) })),
    lines.map((price) => words({ class: "tick", x: EDGE.left - 10, y: level(price) + 4, "text-anchor": "end" }, money(price))),
    scaleBars(chats, parts, base, { clock, date }), needle, lights, chosen, tag);

  const point = (event) => {
    const index = nearest(spots, svg, event);
    if (index !== picked) onPick(index);
  };
  svg.addEventListener("pointermove", (event) => event.pointerType === "mouse" && point(event));
  svg.addEventListener("click", point);

  function pick(index) {
    const { x, y } = spots[index];
    picked = index;
    chosen.setAttribute("class", `light picked ${chats[index].state}`);
    chosen.replaceChildren(...light(chats[index].state, x, y).filter(Boolean));
    for (const [key, value] of Object.entries({ x1: x, x2: x, y1: y + 10, y2: base })) needle.setAttribute(key, value);
    // Above the light, where a cluster is thinnest, and never past the plot's edges.
    tag.textContent = money(chats[index].dollars);
    const half = tag.getComputedTextLength() / 2 || 36;
    const middle = Math.min(Math.max(x, EDGE.left + half), width - half);
    for (const [key, value] of Object.entries({ x: middle, y: y - 16, "text-anchor": "middle" })) tag.setAttribute(key, value);
  }
  return { svg, pick };
}
