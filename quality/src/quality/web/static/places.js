// Where each light stands. Only sums: nothing here draws or touches the page.

export const LANGS = ["en", "ka", "latin"];
export const between = (low, value, high) => Math.min(high, Math.max(low, value));

// The questions of one language, the hardest first, so a row starts with what others missed too.
function hardestFirst(questions, missed, lang) {
  return questions.map((_, index) => index).filter((index) => questions[index].lang === lang).sort((a, b) => missed[b] - missed[a]);
}

export function readLights({ practice, answers }) {
  const total = practice.rows.filter((row) => row.lang === "all");
  const models = total.map((row) => ({ row, answers: answers.models.find((one) => one.model === row.model).answers }));
  const missed = answers.questions.map((_, index) => models.filter((one) => !one.answers[index].right).length);
  return {
    models, missed,
    questions: answers.questions,
    columns: LANGS.map((lang) => hardestFirst(answers.questions, missed, lang)),
    lights: models.map((one, row) => one.answers.map((answer, question) => ({ row, question, answer, x: 0, y: 0, seen: 0, swell: 0, toX: 0, toY: 0, shown: 0, bad: false }))),
  };
}

// Wrong answers stand to the left of a line and right ones to its right, so the longer the left
// side, the more a model got wrong. Every row has the line in the same place.
export function placeRight({ lights, order, columns }, { x0, x1, rowMiddle, phone }) {
  const [gap, foot] = phone ? [12, 20] : [40, 34];
  const wide = (x1 - x0 - gap * (LANGS.length - 1)) / LANGS.length;
  const deep = wide < 250 ? 4 : 2; // stacked higher where the panel is narrow, or the lights would be specks
  const cells = columns.flatMap((questions, column) => order.map((row) => {
    const mine = questions.map((question) => lights[row][question]);
    return { row, column, wrong: mine.filter((one) => !one.answer.right), right: mine.filter((one) => one.answer.right) };
  }));
  const most = (side) => Math.max(1, ...cells.map((cell) => Math.ceil(cell[side].length / deep)));
  const across = most("wrong") * 1.5 + most("right");
  const unit = Math.min(deep === 4 ? 7 : 11, (wide - foot) / (across + 1.4));
  const panels = columns.map((_, column) => {
    const from = x0 + column * (wide + gap);
    return { from, line: from + (most("wrong") * 1.5 + 0.7) * unit, end: from + (across + 1.4) * unit };
  });
  for (const { row, column, wrong, right } of cells) {
    const put = (one, index, step) => {
      one.toX = panels[column].line + step * (0.5 + Math.floor(index / deep)) + Math.sign(step) * 0.7 * unit;
      one.toY = rowMiddle(row) + ((index % deep) - (deep - 1) / 2) * unit * (step < 0 ? 1.25 : 1);
      one.shown = 1;
      one.bad = step < 0;
    };
    wrong.forEach((one, index) => { put(one, index, -1.5 * unit); });
    right.forEach((one, index) => { put(one, index, unit); });
  }
  return { panels, cells, size: phone ? Math.max(unit / 11, 0.55) : unit / 11 };
}

// The heights of a row's lights, from left to right: each at the free place nearest the middle.
// Undefined when they don't fit into the row this far apart.
function heights(xs, apart, half) {
  const put = [];
  for (const x of xs) {
    const near = put.filter((other) => x - other.x < apart);
    const isFree = (y) => near.every((other) => Math.hypot(other.x - x, other.y - y) >= apart);
    const step = apart / 2;
    let y = 0;
    for (let tried = 1; !isFree(y); tried++) y = (tried % 2 ? 1 : -1) * Math.ceil(tried / 2) * step;
    if (Math.abs(y) > half) return;
    put.push({ x, y });
  }
  return put.map(({ y }) => y);
}

// Along a scale where each step is a few times the last, because answers differ by a hundred times.
// Lights that would lie on each other step aside, so a crowd is as thick as it is large.
export function placeAlong({ lights, order }, { of, isBad, ticks }, { x0, x1, rowMiddle, tall, phone }) {
  const all = lights.flat().map((one) => of(one.answer)).filter((n) => n !== null);
  // An "I don't know" that needed no model cost nothing. It stands at the start of the scale.
  const [low, high] = [Math.min(...all.filter((n) => n > 0)) / 1.15, Math.max(...all) * 1.15];
  const place = (n) => x0 + (Math.log(Math.max(n, low) / low) / Math.log(high / low)) * (x1 - x0);
  const rows = order.map((row) => {
    for (const one of lights[row]) one.shown = of(one.answer) === null ? 0 : 1;
    const mine = lights[row].filter(({ shown }) => shown).sort((a, b) => of(a.answer) - of(b.answer));
    return { row, mine, xs: mine.map((one) => place(of(one.answer))) };
  });
  // As large as the most crowded row allows, and the same in every row.
  let apart = phone ? 5 : 6.4;
  const fit = () => rows.map(({ xs }) => heights(xs, apart, tall / 2 - 5));
  let ys = fit();
  for (; ys.includes(undefined) && apart > 1; ys = fit()) apart *= 0.92;
  for (const [at, { row, mine, xs }] of rows.entries()) {
    for (const [index, one] of mine.entries()) {
      [one.toX, one.toY, one.bad] = [xs[index], rowMiddle(row) + (ys[at]?.[index] ?? 0), isBad(of(one.answer))];
    }
  }
  return {
    size: Math.min(1, apart / 6.4),
    ticks: ticks.filter((tick) => tick >= low && tick <= high).map((tick) => ({ tick, x: place(tick) })),
  };
}
