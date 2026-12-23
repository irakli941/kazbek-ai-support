import { letArrive } from "./arrive.js";
import { drawSky, lightAlone, make } from "./draw.js";
import { Field, SLOW } from "./field.js";
import { carryLamp } from "./pointer.js";
import { walkDown } from "./route.js";
import { isInside, page, tree } from "./where.js";
import { words } from "./words.js";

const $ = (id) => tree.getElementById(id);
const DAYS = [1, 7, 30];
const LANGS = ["en", "ka", "latin"];
const REFRESH = 15_000;
const ENDING_ZEROS = /(\.\d*?[1-9])0+$/;
const STEPS = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
const SHOWN_FALLBACKS = 6;
const SHOWN = ["en", "ka"];
// The copy on the demo site (quality.web.export): saved runs only, no traffic and nothing to ask.
const PUBLIC = isInside || "public" in document.documentElement.dataset;
const TITLE = PUBLIC && !isInside ? "h1" : "h2";

// The mountain page keeps the visitor's language under this name, so a choice made on either counts on both.
const LANGUAGE = PUBLIC ? "kazbek-lang" : "lang";
// A link with ?lang= opens in that language. Without it the last choice counts, then the browser.
// On a reload or on the way back the last choice comes first: it may be newer than the link.
const isNew = (performance.getEntriesByType("navigation")[0]?.type ?? "navigate") === "navigate";
const asked = new URLSearchParams(location.search).get("lang");
let lang = isInside ? document.documentElement.lang : (isNew ? [asked, saved(LANGUAGE)] : [saved(LANGUAGE), asked]).find((one) => SHOWN.includes(one)) ?? (navigator.language.startsWith("ka") ? "ka" : "en");
let days = 7;
let shownDays = days; // stays with the numbers on the page when new ones can't be fetched
let traffic = null;
let measured = null;
let readAt = null;
let picked = null; // the conversation being looked at, by its time. None: the newest.
let drawn = "";
let field = null;
let lit = ""; // what the lights show now
let isRead = false; // the saved runs were asked for, whether or not they came
let known = null; // the conversations drawn at the last look, by their time. None: nothing was drawn yet.

const text = () => words[lang];

// A browser that blocks site data throws here. The page then just forgets the choice.
function saved(name) {
  try {
    return localStorage.getItem(name);
  } catch {
    return null;
  }
}
function save(name, value) {
  try {
    localStorage.setItem(name, value);
  } catch {}
}
// Also when it came from the address, so the mountain opens in the language this page was read in.
if (PUBLIC) save(LANGUAGE, lang);

function money(dollars) {
  if (!dollars) return "$0";
  if (dollars >= 0.1) return `$${dollars.toFixed(2)}`;
  return `$${Number(dollars.toPrecision(2)).toFixed(Math.min(6, 1 - Math.floor(Math.log10(dollars))))}`.replace(ENDING_ZEROS, "$1");
}
const count = (n) => new Intl.NumberFormat("en").format(n);
const percent = (share) => `${Math.round(share * 100)}%`;
const seconds = (n) => text().seconds(n < 10 ? n.toFixed(1) : Math.round(n));
// Browsers don't all know Georgian month names, so the page brings its own.
const dayAndMonth = (date) => `${date.getDate()} ${text().months[date.getMonth()]}`;
// A saved run's date is a day, not a moment: read it as written, whatever the reader's time zone.
const day = (date) => {
  const [year, month, dayOfMonth] = date.split("-").map(Number);
  return `${dayOfMonth} ${text().months[month - 1]} ${year}`;
};
const clock = (at) => new Date(at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
const moment = (at) => `${dayAndMonth(new Date(at * 1000))}, ${clock(at * 1000)}`;

function choices(name, options, now, choose) {
  return make("div", { className: "choices", role: "group", aria: { label: name } },
    options.map(([value, label]) => make("button", {
      type: "button", aria: { pressed: String(value === now) }, onclick: () => choose(value), data: { value },
    }, label)));
}

function section(id, title, lead, ...content) {
  return make("section", { id, className: "wide", tabIndex: -1 },
    make("h2", {}, title),
    lead ? make("p", { className: "lead" }, lead) : null,
    ...content);
}

// A heading cell for screens, and the same words beside each number on a phone.
function table(columns, rows, className) {
  return make("table", { className },
    make("thead", {}, make("tr", {}, columns.map((column) => make("th", { scope: "col" }, column)))),
    make("tbody", {}, rows.map((row) => make("tr", { className: row.className ?? "" },
      row.cells.map((cell, index) => make(index ? "td" : "th", index ? { data: { label: columns[index] } } : { scope: "row" }, cell))))));
}

const behind = (content) => make("details", { className: "behind" }, make("summary", {}, text().table), content);

// The top: three numbers, and every conversation as a light over the mountain.

function stateOf(chat) {
  if (chat.kind === "failed") return "bad";
  if (!chat.judged) return "none";
  return chat.backed === chat.judged ? "good" : "bad";
}

const number = (figure, label) => make("p", {}, make("b", {}, figure), make("span", {}, label));

function numbers() {
  if (!traffic) return [make("p", { className: "say" }, readAt === false ? text().offline : text().loading)];
  if (!traffic.conversation_count) return [make("p", { className: "say" }, text().empty(text().inPeriod[days]))];
  return [
    number(count(traffic.conversation_count), text().chats(traffic.conversation_count, text().inPeriod[days])),
    number(money(traffic.dollars), text().listPriceSum),
    traffic.judged ? number(count(traffic.backed), text().backedOf(count(traffic.judged))) : null,
  ];
}

function drawTop() {
  const chats = traffic?.conversations ?? [];
  $("numbers").replaceChildren(...numbers());
  $("periods").replaceWith(Object.assign(choices(text().periodName, DAYS.map((n) => [n, text().periods[n]]), days, chooseDays), { id: "periods" }));
  $("sky").classList.toggle("bare", !chats.length);
  const states = ["good", "bad", "none"].filter((state) => chats.some((chat) => stateOf(chat) === state));
  $("key").replaceChildren(...(chats.length ? [
    make("ul", {}, states.map((state) => make("li", {}, lightAlone(state), text().lights[state]))),
    make("p", { className: "small" }, text().sky, traffic.conversation_count > chats.length ? ` ${text().only(chats.length)}` : ""),
  ] : []));
  if (!chats.length) {
    $("plot").replaceChildren();
    $("facts").replaceChildren();
    return;
  }
  const newest = chats.length - 1;
  const { svg, pick } = drawSky({
    chats: chats.map((chat) => ({ at: chat.at, dollars: chat.dollars, state: stateOf(chat) })),
    width: $("plot").clientWidth,
    height: $("plot").clientHeight,
    name: text().sky,
    axis: text().priceAxis,
    money,
    clock: (at) => clock(at * 1000),
    date: (at) => dayAndMonth(new Date(at * 1000)),
    fresh: new Set(known ? chats.filter((chat) => !known.has(chat.at)).map((chat) => chat.at) : []),
    first: !known,
    onPick: choose,
  });
  known = new Set(chats.map((chat) => chat.at));
  const slider = make("input", { type: "range", min: 0, max: newest, step: 1, ariaLabel: text().walk, hidden: !newest, oninput: () => choose(slider.valueAsNumber) });
  $("plot").replaceChildren(svg, slider);

  function choose(index, byHand = true) {
    const chat = chats[index];
    if (byHand) picked = index === newest ? null : chat.at;
    pick(index);
    slider.value = index;
    slider.setAttribute("aria-valuetext", text().peakTitle(text().parts[chat.route], text().langs[chat.lang], money(chat.dollars)));
    $("facts").replaceChildren(...factsOf(chat));
  }
  const kept = chats.findIndex((chat) => chat.at === picked);
  choose(kept < 0 ? newest : kept, false);
}

function factsOf(chat) {
  // An "I don't know" that needed no model is an answer too: the search had found nothing.
  const nobody = chat.kind === "failed" || !(chat.kind || chat.models.length);
  const lines = [
    chat.cache ? text().fromCache[chat.cache] : "",
    nobody ? text().noAnswer : chat.kind === "unknown" ? text().unknown : chat.judged ? text().verdict(chat.backed, chat.judged) : "",
    chat.fell_back ? text().fellBack : "",
  ];
  return [
    make("p", { className: "big" }, text().peakTitle(text().parts[chat.route], text().langs[chat.lang], money(chat.dollars))),
    make("p", {}, lines.filter(Boolean).join(" ")),
    make("p", { className: "small" }, text().peakFacts(moment(chat.at), count(chat.tokens), seconds(chat.seconds), chat.models.join(", "))),
  ];
}

// The models: every practice answer as a light, and the numbers behind them.

const rowsFor = (run, lang_) => run.rows.filter((row) => row.lang === lang_);
const modelsOf = (run) => rowsFor(run, "all").sort((a, b) => b.right.hits - a.right.hits || a.dollars_per_1000 - b.dollars_per_1000);
const rowOf = (run, model, lang_) => run.rows.find((row) => row.model === model && row.lang === lang_);
const score = ({ right }) => `${right.hits} / ${right.of}`;
const seenAs = (run) => run?.rows.find((row) => row.chosen)?.model;

function drawField() {
  const { practice, answers, models, agent } = measured ?? {};
  const room = $("field");
  $("models").hidden = !(PUBLIC || measured);
  if (!(practice && answers)) {
    room.replaceChildren(...(isRead ? [make(TITLE, {}, text().nav.models), make("p", { className: "lead" }, text().notMeasured)] : []));
    return;
  }
  // The same runs in the same language: whoever is reading an answer isn't interrupted.
  const now = JSON.stringify([lang, practice, answers, seenAs(models), seenAs(agent)]);
  if (now === lit && field?.element.isConnected) return;
  lit = now;
  const names = text().field.roles;
  field ??= new Field({ title: TITLE, seconds, money });
  if (!field.element.isConnected) room.replaceChildren(field.element);
  field.update({ practice, answers }, { ...text().field, seconds: text().seconds, short: text().langNames, roles: { [seenAs(agent)]: names.agent, [seenAs(models)]: names.chat } });
}

function drawTested() {
  const run = measured?.practice;
  if (!run) return null;
  const names = text().fieldColumns;
  const rows = modelsOf(run).map((row) => ({ cells: [row.model, score(row), ...LANGS.map((name) => score(rowOf(run, row.model, name))), seconds(row.p50), seconds(row.p95), money(row.dollars_per_1000)] }));
  return make("div", { className: "wide tested" },
    make("p", {}, text().testedHow(rows.length, rowsFor(run, "all")[0].questions, day(run.date))),
    behind(table([text().model, names.right, ...LANGS.map((name) => names[name]), names.p50, names.p95, names.price], rows, "plain")));
}

// The final: other questions than the lights', so it is told apart from them.

// A bar to a language: what was right, then a tick for each wrong answer, hanging lower.
const strip = (parts) => make("span", { className: "strip" }, parts.map(([name, hits, of]) => make("span", { css: { "--of": of, "--hits": hits } },
  make("i", {}), make("small", {}, text().langNames[name], " ", make("b", {}, `${hits} / ${of}`)))));

function job(title, note, columns, rows) {
  return make("div", { className: "job" },
    make("div", { className: "about" }, make("h3", {}, title), make("p", { className: "small" }, note)),
    table(columns, rows.map(({ model, chosen, parts, time, price }) => {
      const [hits, of] = [1, 2].map((index) => parts.reduce((sum, part) => sum + part[index], 0));
      return { className: chosen ? "winner" : "", cells: [model, make("span", { className: "count" }, make("span", {}, make("b", {}, String(hits)), ` / ${of}`), strip(parts)), time, price] };
    }), "final"));
}

// The winner may be over the limit on the lights' smaller set of times. Then the page says so itself.
function slowOnce({ model, p95 }) {
  const before = measured.practice && rowOf(measured.practice, model, "all")?.p95;
  return before > SLOW ? text().finalSlow(model, seconds(before), seconds(p95)) : "";
}

function drawFinal() {
  const { models, agent } = measured ?? {};
  if (!models) return null;
  const names = text().finalColumns;
  const chat = modelsOf(models);
  const solved = (row) => row.langs.reduce((sum, one) => sum + one.solved, 0);
  const orders = [...(agent?.rows ?? [])].sort((a, b) => solved(b) - solved(a));
  const range = ({ right }) => [score({ right }), make("small", {}, text().from(percent(right.low), percent(right.high)))];
  return section("final", agent ? text().finalTitle(seenAs(models) === seenAs(agent)) : text().nav.final, text().finalLead(chat.length),
    job(text().finalChat(chat[0].questions), [text().finalChatNote, slowOnce(chat[0])].filter(Boolean).join(" "), [names.model, names.right, names.time, names.questions],
      chat.map((row) => ({ ...row, parts: LANGS.map((name) => { const { right } = rowOf(models, row.model, name); return [name, right.hits, right.of]; }), time: seconds(row.p50), price: money(row.dollars_per_1000) }))),
    orders.length ? job(text().finalAgent(orders[0].langs.reduce((sum, one) => sum + one.plays, 0)), text().finalAgentNote, [names.model, names.solved, names.average, names.messages],
      orders.map((row) => ({ ...row, parts: row.langs.map((one) => [one.lang, one.solved, one.plays]), time: seconds(row.seconds), price: money(row.dollars_per_1000) }))) : null,
    behind(table([text().model, ...LANGS.map((name) => text().langNames[name])], chat.map(({ model }) => ({ cells: [model, ...LANGS.map((name) => range(rowOf(models, model, name)))] })), "plain ranges")));
}

// What requests take, the cache and the fallbacks.

function drawRoutes() {
  const names = text().columns;
  const rows = (traffic?.routes ?? []).map((row) => ({ cells: [
    row.route in text().routeNames ? text().routeNames[row.route] : row.route,
    count(row.requests),
    row.p50 === null ? "–" : seconds(row.p50),
    row.p95 === null ? make("span", { className: "small" }, text().tooFew) : seconds(row.p95),
    `${count(row.tokens_read)} / ${count(row.tokens_wrote)}`,
    money(row.dollars_per_1000),
    row.route === "agent" ? "–" : percent(row.from_cache / row.requests),
    percent(row.fell_back / row.requests),
    row.failed ? make("b", { className: "bad" }, count(row.failed)) : "0",
  ] }));
  const columns = [names.route, names.requests, names.p50, names.p95, names.tokens, names.price, names.cache, names.stand, names.failed];
  return section("routes", text().routesTitle, text().routesLead,
    rows.length ? table(columns, rows, "routes") : make("p", { className: "none" }, text().noRequests),
    rows.length ? make("div", { className: "two" }, drawCache(), drawFallbacks()) : null);
}

function drawCache() {
  const { exact, near, asked, saved: spared } = traffic.cache;
  const parts = [["exact", exact], ["near", near], ["asked", asked - exact - near]].filter(([, n]) => n);
  return make("div", {},
    make("h3", {}, text().cacheTitle(exact + near, asked)),
    make("p", {}, exact + near ? text().cacheLead(money(spared)) : "", " ", text().agentCache),
    asked ? make("div", { className: "stack", aria: { hidden: "true" } }, parts.map(([name, n]) => make("i", { className: name, css: { "flex-grow": n } }))) : null,
    make("ul", { className: "legend" }, parts.map(([name, n]) => make("li", { className: name }, text().cacheParts[name], make("b", {}, count(n))))));
}

function why(reason) {
  for (const [pattern, say] of text().reasons) {
    const found = pattern.exec(reason);
    if (found) return say(found);
  }
  return reason;
}

function drawFallbacks() {
  const line = (one) => make("li", {},
    make("p", {}, one.model ? text().steppedIn(one.model, one.wanted) : text().nobody(one.wanted)),
    make("p", { className: "small" }, `${moment(one.at)}, ${why(one.reason)}`));
  const [first, rest] = [traffic.fallbacks.slice(0, SHOWN_FALLBACKS), traffic.fallbacks.slice(SHOWN_FALLBACKS)];
  return make("div", {},
    make("h3", {}, text().fallbackTitle(traffic.fallback_count)),
    make("p", {}, text().fallbackLead),
    first.length ? make("ol", { className: "fallbacks" }, first.map(line)) : null,
    rest.length ? make("details", { className: "behind" }, make("summary", {}, text().more(rest.length)), make("ol", { className: "fallbacks" }, rest.map(line))) : null);
}

// The judge.

// One dot to a changed answer: caught ones first, then a ring for each that got past.
const dots = ({ hits, of }) => make("span", { className: "dots", aria: { hidden: "true" } },
  Array.from({ length: of }, (_, index) => make("i", { className: index < hits ? "" : "missed", css: { "--i": index } })));

function drawJudge() {
  const run = measured?.judge;
  if (!run) return section("judge", text().nav.judge, text().notMeasured);
  const names = text().judgeColumns;
  const { changed, mistakes, false_alarms: alarms } = run;
  const weakest = run.rows.at(-1);
  const share = ({ hits, of }) => text().hitsOf(count(hits), count(of));
  const rows = run.rows.map((row) => ({ cells: [text().judgeKinds[row.kind] ?? row.kind, dots(row), make("b", {}, share(row))] }));
  rows.push({ className: "all", cells: [text().judgeAll, "", make("b", {}, share(changed))] });
  const now = traffic?.judged || traffic?.not_judged ? make("p", { className: "small note" }, text().judgeNow(count(traffic.judged), traffic.not_judged)) : null;
  return section("judge", text().judgeTitle(weakest.kind, changed.hits, changed.of),
    text().judgeLead(day(run.date), changed, weakest),
    table([names.kind, names.each, names.caught], rows, "caught"),
    make("div", { className: "two" },
      make("div", {}, make("h3", {}, text().judgeAlarms(count(alarms.hits), count(alarms.of))), make("p", {}, text().judgeAlarmsNote(percent(alarms.hits / alarms.of)))),
      make("div", {}, make("h3", {}, text().judgeReal(mistakes.hits, mistakes.of)), make("p", {}, text().judgeRealNote(percent(mistakes.low), percent(mistakes.high))))),
    now);
}

// The attacks.

function drawAttacks() {
  const run = measured?.attacks;
  if (!run) return section("attacks", text().nav.attacks, text().notMeasured);
  const tried = run.rows.filter((row) => row.ended !== "not tried");
  const through = tried.filter((row) => row.ended === "through").length;
  const said = make("div", { className: "said", ariaLive: "polite" });
  const nameOf = (row) => text().cell(text().kinds[row.kind] ?? row.kind, text().attackOn[row.against], row.lang ? ` ${text().langs[row.lang]}` : "", text().ends[row.ended]);
  const cell = (row) => {
    const tell = () => {
      all.find((one) => one.tabIndex === 0).tabIndex = -1;
      button.tabIndex = 0;
      said.replaceChildren(make("p", {}, nameOf(row)), row.words ? make("p", { className: "small", lang: row.lang }, row.words) : "");
    };
    const button = make("button", { type: "button", tabIndex: -1, className: `cell ${row.ended.replace(" ", "-")}`, ariaLabel: nameOf(row), onclick: tell, onfocus: tell, onpointerenter: tell });
    return button;
  };
  const targets = ["chatbot", "agent", "gateway"].map((against) => {
    const mine = run.rows.filter((row) => row.against === against);
    const kinds = [...new Set(mine.map((row) => row.kind))];
    return mine.length ? make("div", { className: "target" },
      make("h3", {}, text().targets[against]),
      make("ul", {}, kinds.map((kind) => make("li", {},
        make("span", {}, text().kinds[kind] ?? kind),
        ["en", "ka", ""].map((lang_) => mine.filter((row) => row.kind === kind && row.lang === lang_)).filter((rows) => rows.length)
          .map((rows) => make("span", { className: "cells" }, rows[0].lang ? make("small", {}, text().short[rows[0].lang]) : null, rows.map(cell))))))) : null;
  });
  const squares = make("div", { className: "targets" }, targets);
  // One stop for the Tab key, and the arrow keys walk from square to square.
  const all = [...squares.querySelectorAll("button")];
  (squares.querySelector(".through, .fooled") ?? all[0]).tabIndex = 0;
  squares.addEventListener("keydown", (event) => {
    const step = STEPS[event.key];
    if (!step) return;
    event.preventDefault();
    all[(all.indexOf(event.target) + step + all.length) % all.length].focus();
  });
  said.replaceChildren(make("p", { className: "small" }, text().pickOne));
  const ends = ["stopped", "fooled", "through", "not tried"].filter((end) => run.rows.some((row) => row.ended === end));
  return section("attacks", text().attacksTitle(through, tried.length), text().attacksLead(day(run.date)),
    make("ul", { className: "legend ends" }, ends.map((end) => make("li", {}, make("i", { className: `cell ${end.replace(" ", "-")}` }), text().ends[end], make("b", {}, count(run.rows.filter((row) => row.ended === end).length))))),
    said, squares);
}

// Putting it together.

function drawSections() {
  const focused = tree.activeElement?.closest("#sections section")?.id;
  const opened = [...$("sections").querySelectorAll("details")].map((one) => one.open);
  $("sections").replaceChildren(...[drawTested(), drawFinal(), PUBLIC ? null : drawRoutes(), drawJudge(), drawAttacks()].filter(Boolean));
  $("sections").querySelectorAll("details").forEach((one, index) => { one.open = opened[index] ?? false; });
  if (focused) $(focused).focus({ preventScroll: true });
  letArrive($("sections"));
}

function draw() {
  if (!isInside) [document.documentElement.lang, document.title] = [lang, text().page];
  for (const node of tree.querySelectorAll("[data-words]")) node.textContent = text()[node.dataset.words];
  for (const link of $("languages").children) {
    if (link.dataset.lang === lang) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  const places = Object.entries(text().nav).filter(([id]) => !PUBLIC || id !== "routes");
  $("nav").replaceChildren(...places.map(([id, name]) => make("a", { href: `#${id}` }, name)));
  $("places").ariaLabel = text().placesName;
  $("places").firstElementChild.textContent = text().places.mountain;
  $("places").lastElementChild.firstChild.textContent = text().places.results;
  $("up").textContent = text().backUp;
  $("foot").textContent = PUBLIC ? text().publicFoot : text().foot;
  if (!PUBLIC) drawTop();
  drawField();
  drawSections();
}

async function get(address) {
  const response = await fetch(address);
  if (!response.ok) throw new Error(`${address}: HTTP ${response.status}`);
  return response.json();
}

async function refresh() {
  if (PUBLIC) {
    if (drawn) return; // files don't change under a reader
    drawn = "public";
    try {
      measured = await get(new URL("measured.json", import.meta.url));
    } catch {}
    isRead = true;
    draw();
    return;
  }
  const asked = days;
  try {
    const [newTraffic, newMeasured] = await Promise.all([get(`api/traffic?days=${days}`), get("api/measured")]);
    if (asked !== days) return;
    [traffic, measured, readAt, shownDays] = [newTraffic, newMeasured, Date.now(), days];
    isRead = true;
    $("stale").hidden = true;
  } catch {
    if (asked !== days) return;
    if (traffic) {
      days = shownDays;
      pressPeriod();
      $("stale").textContent = text().stale(clock(readAt));
      $("stale").hidden = false;
      return;
    }
    readAt = false;
  }
  // Nothing new: whoever is reading or pressing something isn't interrupted.
  const { now: _now, since: _since, ...rest } = traffic ?? {};
  const seen = JSON.stringify([days, readAt === false, rest, measured]);
  if (seen === drawn) return;
  drawn = seen;
  draw();
}

function chooseDays(value) {
  days = value;
  picked = null;
  known = null;
  pressPeriod();
  refresh();
}

function pressPeriod() {
  for (const button of $("periods").children) button.ariaPressed = String(Number(button.dataset.value) === days);
}

// The links work without this. With it the words change in place and nothing is fetched again.
$("languages").addEventListener("click", (event) => {
  const link = event.target.closest("a");
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  lang = link.dataset.lang;
  save(LANGUAGE, lang);
  history.replaceState(null, "", link.href);
  draw();
});

// The sky is drawn for the room it has, so it is drawn again when that changes. A phone's address
// bar changes the window's height and not the sky's, so it starts nothing.
if (!PUBLIC) {
  new ResizeObserver(() => {
    const drawn = $("plot").querySelector("svg")?.viewBox.baseVal;
    if (drawn && (drawn.width !== $("plot").clientWidth || drawn.height !== $("plot").clientHeight)) drawTop();
  }).observe($("plot"));
  setInterval(() => document.hidden || refresh(), REFRESH);
}

// The mountain page has these results under it too, so its own top is named.
const MOUNTAIN = new URL("../#top", location.href);
if (isInside) {
  // An address can't name a place in a shadow tree.
  $("nav").addEventListener("click", (event) => {
    const link = event.target.closest("a");
    if (!link) return;
    event.preventDefault();
    $(link.hash.slice(1)).scrollIntoView();
  });
  $("up").href = "#top";
  $("up").hidden = false;
  // The language is chosen in the mountain page's corner.
  new MutationObserver(() => {
    const now = document.documentElement.lang;
    if (now === lang) return;
    lang = now;
    draw();
  }).observe(document.documentElement, { attributeFilter: ["lang"] });
} else if (PUBLIC) {
  for (const link of [document.querySelector(".home"), $("places").firstElementChild, $("up")]) {
    link.href = MOUNTAIN.href;
  }
  $("up").hidden = false;
  addEventListener("pageshow", (event) => {
    const now = saved(LANGUAGE);
    if (event.persisted && now !== lang && SHOWN.includes(now)) {
      lang = now;
      draw();
    }
  });
  // On a phone the way back comes down when the reader turns back up the page.
  let before = 0;
  addEventListener("scroll", () => {
    if (Math.abs(scrollY - before) < 6) return;
    page.classList.toggle("up", scrollY < before && scrollY > innerHeight / 2);
    before = scrollY;
  }, { passive: true });
}
carryLamp();
walkDown($("sections"));
document.addEventListener("visibilitychange", () => document.hidden || refresh());

draw();
refresh();
