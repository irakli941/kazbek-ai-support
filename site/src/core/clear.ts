// Keeps the signs on the mountain off each other and off the page's own words. A sign in the way stands
// further along its pole: a question's goes up, a lower stop's goes to the right.

export interface Box {
  readonly left: number;
  readonly right: number;
  readonly top: number;
  readonly bottom: number;
}

// Between two signs, in pixels.
const GAP = 6;

function meets(a: Box, b: Box, lift: number): boolean {
  const across = a.left < b.right + GAP && b.left - GAP < a.right;
  return across && a.top - lift < b.bottom + GAP && b.top - GAP < a.bottom - lift;
}

function over(sign: Box, others: readonly Box[], lift: number): number {
  const met = others.find((other) => meets(sign, other, lift));
  if (!met) {
    return lift;
  }
  // Over this one it can't meet it again, so each is counted once.
  const rest = others.filter((other) => other !== met);
  return over(sign, rest, sign.bottom - met.top + GAP);
}

// How far up a question's words have to go to be clear of the other signs, in pixels. They stay where
// they are when they would leave the window; the card has them too.
export function liftClear(sign: Box, others: readonly Box[]): number {
  const lift = over(sign, others, 0);
  return lift <= sign.top ? lift : 0;
}

// How far right a stop's name has to go to be clear of the page's words, in pixels. Undefined when
// there is no room for it, up to the edge given or because another name stands there.
export function pushClear(name: Box, words: Box, others: readonly Box[], edge: number): number | undefined {
  if (!meets(name, words, 0)) {
    return 0;
  }
  const push = words.right - name.left + GAP;
  const there = { ...name, left: name.left + push, right: name.right + push };
  return there.right <= edge && !others.some((other) => meets(there, other, 0)) ? push : undefined;
}
