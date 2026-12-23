// The way down: the real route from the summit of Kazbek to its start runs beside the sections, and a
// light walks it as the page is scrolled. It never moves the page itself.

import { make, shape } from "./draw.js";
import { between } from "./places.js";
import { guideLamp } from "./pointer.js";

// How far the route swings to the side, in hundredths, at even steps along its length from the
// summit. From site/public/terrain/route.json. © OpenStreetMap contributors, ODbL.
const SWING = [96, 96, 95, 100, 100, 98, 94, 90, 87, 80, 74, 68, 60, 54, 50, 43, 39, 34, 31, 30, 32, 35, 38, 38, 38, 40, 44, 46, 48, 49, 44, 38, 34, 33, 32, 32, 31, 28, 27, 26, 22, 16, 14, 12, 7, 3, 0, 1, 6, 8, 10, 15, 19, 23, 29, 35, 40, 45, 51, 57, 63, 69, 72, 79, 84, 91, 94, 93, 96, 96, 96, 99, 96];
const CALM = matchMedia("(prefers-reduced-motion: reduce)");
const EYE = 0.62; // how far down the window the light walks
const SETTLES = 110; // milliseconds to cover two thirds of the way to where the reader is

function sideAt(share) {
  const at = share * (SWING.length - 1);
  const [before, after] = [SWING[Math.floor(at)], SWING[Math.ceil(at)]];
  return (before + (after - before) * (at % 1)) / 100;
}

function line({ wide, tall, left, name }) {
  const points = SWING.map((swing, index) => `${left + (swing / 100) * wide} ${(index / (SWING.length - 1)) * tall}`);
  return shape("svg", { class: name, width: left + wide + 4, height: tall }, shape("path", { d: `M${points.join("L")}` }));
}

class Route {
  #sections;
  #walked = make("div", { className: "walked" });
  #walker = make("i", { className: "walker" });
  #room = null;
  #stops = [];
  #y = null; // where the light stands, from the top of the route
  #last = 0;

  constructor(sections) {
    this.#sections = sections;
    this.element = make("div", { className: "route", ariaHidden: "true" });
    sections.before(this.element);
    // The sections also move when only what is above them changes its height.
    const watcher = new ResizeObserver(() => this.#lay());
    watcher.observe(sections);
    watcher.observe(document.body);
    addEventListener("scroll", () => this.#walk(), { passive: true });
    CALM.addEventListener("change", () => this.#lay());
  }

  #lay() {
    const [first] = this.#sections.querySelectorAll(".wide");
    if (!first) return;
    const tall = this.#sections.offsetHeight;
    // In the free room beside the text: a narrow way on a phone.
    const free = first.getBoundingClientRect().left;
    const [left, wide] = free > 60 ? [free * 0.28, free * 0.42] : [free * 0.25, free * 0.35];
    this.#room = { tall, left, wide };
    this.element.style.top = `${this.#sections.offsetTop}px`;
    this.element.style.height = `${tall}px`;
    this.#walked.style.width = `${left + wide + 4}px`;
    this.#walked.replaceChildren(line({ ...this.#room, name: "done" }));
    const top = this.#sections.getBoundingClientRect().top;
    this.#stops = [...this.#sections.querySelectorAll("h2")].map((heading) => {
      const box = heading.getBoundingClientRect();
      const y = box.top - top + Math.min(box.height / 2, 24);
      const stop = make("i", { className: "stop" });
      stop.style.transform = `translate(${this.#sideOf(y)}px, ${y}px)`;
      return { y, stop };
    });
    this.element.replaceChildren(line({ ...this.#room, name: "way" }), this.#walked, ...this.#stops.map(({ stop }) => stop), this.#walker);
    this.#place(this.#goal());
  }

  #sideOf(y) {
    return this.#room.left + sideAt(y / this.#room.tall) * this.#room.wide;
  }

  #goal() {
    const { tall } = this.#room;
    if (CALM.matches) return tall;
    const page = document.documentElement;
    const rest = page.scrollHeight - innerHeight - scrollY;
    const at = innerHeight * EYE - this.#sections.getBoundingClientRect().top;
    // The page ends before the end of the route is that high in the window, so on the last screen the
    // light goes faster and arrives with the reader.
    const short = Math.max(0, tall - at - rest);
    return between(0, at + short * between(0, 1 - rest / innerHeight, 1), tall);
  }

  #walk() {
    if (!this.#room || this.#last || CALM.matches) return;
    this.#last = performance.now();
    requestAnimationFrame((now) => this.#step(now));
  }

  #step(now) {
    const goal = this.#goal();
    const share = 1 - Math.exp(-between(0, now - this.#last, 50) / SETTLES);
    const y = this.#y + (goal - this.#y) * share;
    const isThere = Math.abs(goal - y) < 0.5;
    this.#place(isThere ? goal : y);
    this.#last = isThere ? 0 : now;
    if (!isThere) requestAnimationFrame((next) => this.#step(next));
  }

  // The walked part is a window that moves down over a line that stays, so nothing is painted again.
  #place(y) {
    this.#y = y;
    const { tall } = this.#room;
    this.#walked.style.transform = `translate3d(0, ${y - tall}px, 0)`;
    this.#walked.firstElementChild.style.transform = `translate3d(0, ${tall - y}px, 0)`;
    this.#walker.style.transform = `translate3d(${this.#sideOf(y)}px, ${y}px, 0)`;
    this.element.classList.toggle("on", y > 0 && y < tall);
    for (const stop of this.#stops) stop.stop.classList.toggle("reached", stop.y <= y + 1);
    guideLamp(y > 0 && y < tall ? y + this.#sections.getBoundingClientRect().top : null);
  }
}

export const walkDown = (sections) => new Route(sections);
