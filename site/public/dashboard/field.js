// Every practice answer as a light, one row to a model. The same lights show who was right, how
// long each answer took and what it cost: they move, and the reader's eye can follow one.

import { make } from "./draw.js";
import { createPainter } from "./paint.js";
import { between, LANGS, placeAlong, placeRight, readLights } from "./places.js";
import { createReader, tongue } from "./reader.js";

export const SLOW = 8; // seconds: a model whose slowest 5% took longer didn't go on (docs/decisions.md)
const HEAD = 46; // pixels over the first row, for the scale
const NAME = 26; // pixels a model's name takes over its lights on a phone
const TIGHT = 980; // pixels
const REACH = 26; // how far from the pointer a light can still be picked
const GLOW = 120; // how far the pointer's light falls on the others
const RISE = 1500;
const MOVE = 760;
const CALM = matchMedia("(prefers-reduced-motion: reduce)");
const KEYS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

const ease = (t) => (t < 0.5 ? 8 * t ** 4 : 1 - (-2 * t + 2) ** 4 / 2);
const sum = (numbers) => numbers.reduce((a, b) => a + b, 0);

export class Field {
  #canvas = make("canvas", { ariaHidden: "true" });
  #painter = createPainter(this.#canvas);
  #rows = make("div", { className: "rows" });
  #scale = make("div", { className: "scale-words", ariaHidden: "true" });
  #pill = make("span", { className: "pill", hidden: true, ariaHidden: "true" });
  #tip = make("div", { className: "tip", hidden: true, role: "status" });
  #plot = make("div", { className: "field", tabIndex: 0, role: "application" }, this.#canvas, this.#rows, this.#scale, this.#pill, this.#tip);
  #lead = make("p", { className: "lead" });
  #key = make("ul", { className: "marks" });
  #switcher = make("div", { className: "choices", role: "group" });
  #reader = createReader();
  #head;
  #views;
  #view = "right";
  #data = null;
  #words = null;
  #room = null; // where everything stands now: the scale, the order and the size
  #labels = [];
  #picked = null;
  #mouse = null;
  #hand = "mouse"; // what picked the light: the pointer or the keys
  #began = 0;
  #long = 0;
  #last = 0;
  #isRunning = false;
  #isSeen = false;

  constructor({ title, seconds, money }) {
    this.#head = make(title, {});
    this.element = make("div", { className: "answers" },
      make("div", { className: "head" }, make("div", {}, this.#head, this.#lead, this.#key), this.#switcher), this.#plot, this.#reader.element);
    this.#views = {
      right: { by: (row) => -row.right.hits, shown: (row) => [String(row.right.hits), `/ ${row.right.of}`], finding: () => this.#findRight() },
      time: {
        by: (row) => row.p50, shown: (row) => [seconds(row.p50), this.#words.slowest(seconds(row.p95))], finding: () => this.#findTime(),
        of: (answer) => answer.seconds, isBad: (n) => n > SLOW, say: seconds, tick: (n) => this.#words.seconds(n), ticks: [0.5, 1, 2, 5, 10, 20, 50],
      },
      price: {
        by: (row) => row.dollars_per_1000, shown: (row) => [money(row.dollars_per_1000), this.#words.per], finding: () => this.#findPrice(money),
        of: (answer) => answer.dollars_per_1000, isBad: () => false, say: money, tick: (n) => `$${n}`, ticks: [0.03, 0.1, 0.3, 1, 3, 10, 30],
      },
    };
    this.#listen();
    this.#watch();
  }

  update(measured, words) {
    const isNew = !this.#data;
    this.#data = readLights(measured);
    this.#words = words;
    this.#picked = null;
    [this.#pill.hidden, this.#tip.hidden] = [true, true];
    if (this.#reader.element.open) this.#reader.element.close();
    this.#write();
    this.#plot.classList.remove("moving");
    this.#lay();
    if (!isNew && this.#isSeen) this.#settle();
  }

  get #lights() {
    return this.#data.lights.flat();
  }
  get #now() {
    return this.#views[this.#view];
  }

  // The words over the lights. Each view's heading is what it shows, worked out from the numbers.

  #missedIn(column) {
    return sum(this.#data.columns[column].map((question) => this.#data.missed[question]));
  }
  #findRight() {
    const total = this.#data.models.map((one) => one.row);
    const wrong = LANGS.map((_, column) => this.#missedIn(column));
    const most = Math.max(...wrong);
    const hits = Math.max(...total.map((row) => row.right.hits));
    const best = total.filter((row) => row.right.hits === hits);
    const { of } = best[0].right;
    return {
      heading: this.#words.rightTitle[LANGS[wrong.indexOf(most)]],
      lead: this.#words.rightLead({ most, all: sum(wrong), best: best.map((row) => row.model), wrong: of - hits, of }),
      marks: [this.#words.right, this.#words.wrong],
    };
  }
  #findTime() {
    const timed = this.#data.lights.map((row) => row.map((one) => one.answer.seconds).filter((n) => n !== null));
    const never = timed.filter((row) => row.every((n) => n <= SLOW)).length;
    return { heading: this.#words.timeTitle(never, timed.length), lead: this.#words.timeLead(timed[0].length), marks: [this.#words.within(SLOW), this.#words.over(SLOW)] };
  }
  #findPrice(money) {
    const byPrice = this.#data.models.map((one) => one.row).sort((a, b) => a.dollars_per_1000 - b.dollars_per_1000);
    const [cheap, dear] = [byPrice[0], byPrice.at(-1)];
    return {
      heading: this.#words.priceTitle(Math.round(dear.dollars_per_1000 / cheap.dollars_per_1000), dear.right.hits <= cheap.right.hits),
      lead: this.#words.priceLead([dear, cheap].map((row) => ({ model: row.model, price: money(row.dollars_per_1000), right: row.right.hits }))),
      marks: [this.#words.oneAnswer],
    };
  }

  #write() {
    const { heading, lead, marks } = this.#now.finding();
    this.#head.textContent = heading;
    this.#lead.textContent = lead;
    this.#key.replaceChildren(...marks.map((mark, index) => make("li", { className: index ? "bad" : "" }, mark)), make("li", { className: "how" }, this.#words.press));
    this.#switcher.ariaLabel = this.#words.viewName;
    this.#switcher.replaceChildren(...Object.keys(this.#views).map((name) =>
      make("button", { type: "button", aria: { pressed: String(name === this.#view) }, onclick: () => this.#show(name) }, this.#words.views[name])));
    this.#plot.ariaLabel = this.#words.walk;
  }

  #show(name) {
    if (name === this.#view) return;
    const at = [...this.#switcher.children].indexOf(document.activeElement);
    this.#view = name;
    this.#pick(null);
    this.#plot.classList.add("moving");
    this.#write();
    this.#switcher.children[at]?.focus();
    this.#lay();
    this.#start(false);
  }

  // Where everything goes in the room there is now.
  #lay() {
    const [width, height] = [this.#plot.clientWidth, this.#plot.clientHeight];
    if (!width) return;
    const phone = width < 700;
    this.#painter.fit(width, height);
    const { models } = this.#data;
    const { by } = this.#now;
    const order = [...models.keys()].sort((a, b) => by(models[a].row) - by(models[b].row));
    const rowTall = (height - HEAD) / order.length;
    const named = phone ? NAME : 0;
    const room = {
      width, height, phone, order, rowTall, named, head: HEAD, tall: rowTall - named,
      x0: phone ? 2 : 190, x1: width - (phone ? 2 : 118),
      rowMiddle: (row) => HEAD + order.indexOf(row) * rowTall + (named + rowTall) / 2,
    };
    const all = { ...this.#data, order };
    this.#room = { ...room, ...(this.#view === "right" ? placeRight(all, room) : placeAlong(all, this.#now, room)) };
    this.#writeRows();
    this.#writeScale();
  }

  #writeRows() {
    const { models } = this.#data;
    const { order, rowTall, phone } = this.#room;
    if (this.#rows.children.length !== models.length) this.#rows.replaceChildren(...models.map(() => make("div", { className: "row" })));
    models.forEach(({ row }, index) => {
      const [value, small] = this.#now.shown(row);
      const node = this.#rows.children[index];
      const role = this.#words.roles[row.model];
      node.style.height = `${phone ? NAME : rowTall}px`;
      node.style.transform = `translateY(${HEAD + order.indexOf(index) * rowTall}px)`;
      node.replaceChildren(
        make("p", { className: "name" }, row.model, role ? make("small", {}, role) : null),
        make("p", { className: "figure" }, value, make("small", {}, small)));
    });
  }

  #writeScale() {
    const say = (x, className, ...content) => make("span", { className, css: { left: `${x}px` } }, ...content);
    if (this.#view !== "right") {
      this.#labels = this.#room.ticks.map(({ tick, x }) => ({ x, node: say(x, "tick-word", this.#now.tick(tick)) }));
      this.#scale.replaceChildren(...this.#labels.map((one) => one.node));
      return;
    }
    this.#labels = [];
    const { panels, cells, phone, width, rowMiddle } = this.#room;
    // Without room on both sides of the line the two words of a heading stand over each other.
    const isTight = width < TIGHT;
    this.#scale.classList.toggle("tight", isTight);
    const names = isTight ? this.#words.short : this.#words.panels;
    const fewest = panels.map((_, column) => Math.min(...cells.filter((cell) => cell.column === column).map((cell) => cell.wrong.length)));
    const heads = panels.flatMap(({ from, line }, column) => [
      say(isTight ? from : line + 8, "panel-word", names[LANGS[column]]),
      say(isTight ? from : line - 8, "wrong-word", this.#words.wrongIn(this.#missedIn(column))),
    ]);
    const scores = cells.map(({ row, column, wrong, right }) => {
      const node = say(panels[column].end + (phone ? 2 : 8), wrong.length === fewest[column] ? "score best" : "score", String(right.length));
      node.style.top = `${rowMiddle(row)}px`;
      return node;
    });
    this.#scale.replaceChildren(...heads, ...scores);
  }

  // Moving the lights.

  #start(isFirst) {
    const { width, height } = this.#room;
    for (const one of this.#lights) {
      if (isFirst) {
        // They come up from the mountain, those over the summit first.
        const along = ((one.question * 37 + one.row * 61) % 997) / 997;
        [one.x, one.y, one.seen] = [width * (0.1 + 0.8 * along), height + 60 + 210 * Math.abs(along - 0.5), 0];
      }
      [one.fromX, one.fromY, one.fromSeen] = [one.x, one.y, one.seen];
      one.wait = isFirst ? (0.4 * Math.abs(one.toX - width / 2)) / width + 0.02 * one.row : 0.012 * (one.question % 10);
    }
    this.#began = performance.now();
    this.#long = isFirst ? RISE : MOVE;
    if (CALM.matches) this.#settle();
    else this.#run();
  }
  #settle() {
    for (const one of this.#lights) [one.x, one.y, one.seen] = [one.toX, one.toY, one.shown];
    this.#long = 0;
    this.#paint();
  }
  #run() {
    if (this.#isRunning) return;
    this.#isRunning = true;
    this.#last = performance.now();
    requestAnimationFrame((now) => this.#frame(now));
  }
  #frame(now) {
    const part = this.#long ? Math.min(1, (now - this.#began) / this.#long) : 1;
    const step = between(0, now - this.#last, 50);
    this.#last = now;
    let isMoving = part < 1;
    for (const one of this.#lights) {
      if (this.#long) this.#move(one, part);
      isMoving = this.#shine(one, step) || isMoving;
    }
    if (part === 1) this.#long = 0;
    this.#paint();
    this.#isRunning = isMoving;
    if (isMoving) requestAnimationFrame((next) => this.#frame(next));
  }
  #move(one, part) {
    const share = ease(between(0, (part - one.wait) / 0.55, 1));
    one.x = one.fromX + (one.toX - one.fromX) * share;
    one.y = one.fromY + (one.toY - one.fromY) * share;
    one.seen = one.fromSeen + (one.shown - one.fromSeen) * Math.min(1, share * 1.6);
  }
  // A light answers the hand at once and dims slowly, so a fast hand leaves a trail.
  #shine(one, step) {
    const wanted = this.#swellOf(one);
    one.swell += (wanted - one.swell) * (1 - Math.exp(-step / (wanted > one.swell ? 40 : 260)));
    if (!CALM.matches && Math.abs(wanted - one.swell) >= 0.01) return true;
    one.swell = wanted;
    return false;
  }
  #swellOf(one) {
    if (one === this.#picked) return 1.4;
    if (this.#view === "right" && this.#picked?.question === one.question) return 1;
    if (!this.#mouse || CALM.matches) return 0;
    return Math.max(0, 1 - Math.hypot(one.x - this.#mouse.x, one.y - this.#mouse.y) / GLOW) ** 2;
  }
  #paint() {
    const isRight = this.#view === "right";
    const one = this.#picked;
    this.#painter.paint({
      lights: this.#lights, room: this.#room,
      across: one && !isRight ? one.x : null,
      same: one && isRight ? this.#room.order.map((row) => this.#data.lights[row][one.question]) : null,
    });
  }

  // Picking one.

  #pick(one) {
    this.#picked = one;
    this.#plot.classList.toggle("over", one !== null);
    this.#pill.hidden = !one || this.#view === "right";
    this.#tip.hidden = !one;
    for (const { x, node } of this.#labels) node.classList.toggle("under", !this.#pill.hidden && Math.abs(x - one.toX) < 48);
    if (one) this.#tell(one);
    this.#run();
  }
  #tell(one) {
    const { models, questions, missed } = this.#data;
    const { width, height } = this.#room;
    const { model } = models[one.row].row;
    const { text } = questions[one.question];
    const said = make("span", { lang: tongue(text) }, text);
    if (this.#view === "right") {
      const verdict = one.answer.right ? this.#words.right : this.#words.wrong;
      this.#tip.replaceChildren(make("b", {}, said), make("p", {}, `${model}: ${verdict}. ${this.#words.gotRight(models.length - missed[one.question], models.length)}`));
    } else {
      const value = this.#now.say(this.#now.of(one.answer));
      this.#pill.textContent = value;
      this.#pill.style.left = `${between(30, one.toX, width - 30)}px`;
      this.#tip.replaceChildren(make("b", {}, `${model}, ${value}`), make("p", {}, said));
    }
    const [wide, tall] = [this.#tip.offsetWidth, this.#tip.offsetHeight];
    const x = one.toX + 20 + wide > width ? one.toX - 20 - wide : one.toX + 20;
    const y = one.toY + 18 + tall > height ? one.toY - 18 - tall : one.toY + 18;
    this.#tip.style.transform = `translate(${between(0, x, width - wide)}px, ${Math.max(0, y)}px)`;
  }

  #nearest(event) {
    const box = this.#plot.getBoundingClientRect();
    this.#mouse = { x: event.clientX - box.x, y: event.clientY - box.y };
    let [best, least] = [null, REACH];
    for (const one of this.#lights.filter(({ shown }) => shown)) {
      const away = Math.hypot(one.toX - this.#mouse.x, one.toY - this.#mouse.y);
      if (away < least) [best, least] = [one, away];
    }
    return best;
  }
  #walk([across, down]) {
    const { order } = this.#room;
    const shownIn = (place) => this.#data.lights[order[place]].filter((one) => one.shown).sort((a, b) => a.toX - b.toX || a.toY - b.toY);
    const at = this.#picked;
    if (!at) return shownIn(0)[0];
    const place = order.indexOf(at.row);
    const row = shownIn(between(0, place + down, order.length - 1));
    if (down) return row.reduce((best, one) => (Math.abs(one.toX - at.toX) < Math.abs(best.toX - at.toX) ? one : best));
    return row[between(0, row.indexOf(at) + across, row.length - 1)];
  }
  #leave() {
    this.#mouse = null;
    if (this.#data) this.#pick(null);
  }
  #open(question) {
    this.#reader.open(question, { data: this.#data, words: this.#words, order: this.#room.order });
  }

  #listen() {
    const plot = this.#plot;
    plot.addEventListener("pointermove", (event) => {
      if (event.pointerType !== "mouse") return;
      const one = this.#nearest(event);
      this.#hand = "mouse";
      if (one === this.#picked) this.#run();
      else this.#pick(one);
    });
    plot.addEventListener("pointerleave", () => this.#leave());
    plot.addEventListener("blur", () => this.#hand === "keys" && !this.#reader.element.open && this.#leave());
    plot.addEventListener("click", (event) => {
      const one = this.#nearest(event);
      if (event.pointerType !== "mouse") this.#mouse = null;
      if (one) this.#open(one.question);
    });
    plot.addEventListener("keydown", (event) => {
      if (this.#press(event.key)) event.preventDefault();
    });
  }
  #press(key) {
    if (KEYS[key]) {
      [this.#mouse, this.#hand] = [null, "keys"];
      this.#pick(this.#walk(KEYS[key]));
      return true;
    }
    if (key === "Escape") this.#leave();
    const opens = this.#picked !== null && ["Enter", " "].includes(key);
    if (opens) this.#open(this.#picked.question);
    return opens;
  }

  // It is drawn for the room it has. The lights rise the first time they are seen.
  #watch() {
    const plot = this.#plot;
    new ResizeObserver(() => {
      if (!plot.clientWidth || (this.#room?.width === plot.clientWidth && this.#room.height === plot.clientHeight)) return;
      plot.classList.remove("moving");
      this.#picked = null;
      [this.#pill.hidden, this.#tip.hidden] = [true, true];
      this.#lay();
      if (this.#isSeen) this.#settle();
    }).observe(plot);
    new IntersectionObserver((entries, watcher) => {
      if (!entries.at(-1).isIntersecting) return;
      watcher.disconnect();
      this.#isSeen = true;
      this.#start(true);
    }, { threshold: 0.2 }).observe(plot);
  }
}
