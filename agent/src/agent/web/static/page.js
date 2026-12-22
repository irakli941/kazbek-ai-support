import { words } from "./words.js";

const $ = (id) => document.getElementById(id);
const LOOK_AGAIN = 700;

let lang = localStorage.getItem("lang") ?? (navigator.language.startsWith("ka") ? "ka" : "en");
let people = [];
let person = sessionStorage.getItem("person");
let visit = sessionStorage.getItem("visit");
let chat = sessionStorage.getItem("chat");
let view = null;
let timer = 0;
let busy = false;

// Everything on the page is made here, as text. Nothing a model or a stranger wrote becomes HTML.
function make(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null));
  return node;
}

class Refused extends Error {
  constructor(status) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

async function ask(path, body) {
  const answer = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: { "X-Visit": visit ?? "new", ...(body && { "Content-Type": "application/json" }) },
    body: body && JSON.stringify(body),
  });
  if (!answer.ok) throw new Refused(answer.status);
  return answer.json();
}

function keep(name, value) {
  sessionStorage.setItem(name, value);
  return value;
}

async function startVisit() {
  visit = keep("visit", (await ask("/api/visits", {})).visit);
}

async function startChat() {
  chat = keep("chat", (await ask("/api/chats", { customer: person, lang })).chat);
  $("talk").replaceChildren();
  $("log").replaceChildren();
  view = null;
  await look();
}

async function look() {
  clearTimeout(timer);
  const wanted = chat;
  const seen = await ask(`/api/chats/${chat}?lang=${lang}`);
  if (wanted !== chat) return;
  view = seen;
  show();
  if (view.state === "working") timer = setTimeout(() => attempt(look), LOOK_AGAIN);
}

// Every failure is said on the page. Trying again only looks, because a message may have arrived.
async function attempt(action, again = look) {
  try {
    await action();
  } catch (error) {
    clearTimeout(timer);
    // 409: it was already done, in another tab or by a second press. What is true now is enough.
    if (error instanceof Refused && error.status === 409) return attempt(look);
    if (error instanceof Refused && [404, 410].includes(error.status)) return say(words[lang].ended);
    say(words[lang].offline, () => attempt(again, again));
  }
}

async function press(action) {
  if (busy) return;
  busy = true;
  await attempt(async () => {
    await action();
    await look();
  });
  busy = false;
}

function say(text, retry) {
  const again = retry && make("button", { type: "button", className: "button quiet", onclick: retry }, words[lang].again);
  $("now").replaceChildren(
    make("div", { className: "card", role: "alert" }, make("p", {}, text), again ? make("div", { className: "buttons" }, again) : null),
  );
  drawn.delete($("now")); // or the card that was there would count as still drawn
  toEnd();
}

function toEnd() {
  $("scroll").scrollTo({ top: $("scroll").scrollHeight, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

// Draws only what changed, so an open line of the log or a half-written note stays as it is.
const drawn = new WeakMap();
function draw(node, facts, render) {
  const key = JSON.stringify([lang, facts]);
  if (drawn.get(node) === key) return false;
  drawn.set(node, key);
  node.replaceChildren(...render().filter(Boolean));
  return true;
}

function show() {
  const text = words[lang];
  const talk = $("talk");
  const before = talk.children.length;
  for (const line of view.said.slice(before)) {
    const from = line.who === "shop" ? make("b", {}, text.shop) : null;
    talk.append(make("li", { className: line.who }, from, line.text));
  }
  $("tries").hidden = view.said.length > 0;
  $("send").disabled = view.state === "working";
  const newNow = draw($("now"), [view.state, view.waiting, view.state === "working" && view.log.length], showNow);
  if (view.said.length && (newNow || view.said.length > before)) toEnd();

  const waiting = view.refunds.filter((refund) => refund.status === "waiting");
  $("count").hidden = waiting.length === 0;
  $("count").textContent = waiting.length;
  draw($("refunds"), view.refunds, () =>
    view.refunds.length ? view.refunds.map(showRefund) : [make("p", { className: "empty" }, text.noRefunds)],
  );
  $("tickets").hidden = view.tickets.length === 0;
  draw($("tickets").querySelector("ul"), view.tickets, () =>
    view.tickets.map((ticket) => make("li", {}, make("span", {}, ticket.summary), make("small", {}, text.topics[ticket.topic] ?? ticket.topic))),
  );
  draw($("orders"), view.orders, () => view.orders.map(showOrder));
  const log = $("log");
  log.append(...view.log.slice(log.children.length).map(showLine));
}

function showNow() {
  const text = words[lang];
  if (view.state === "working") {
    const last = view.log.at(-1)?.what;
    const step = last === "model failed" ? text.slower : (text.doing[last?.split(" ").at(-1)] ?? text.thinking);
    return [make("p", { className: "working" }, step)];
  }
  if (view.state === "failed") {
    const again = make("button", { type: "button", className: "button quiet", onclick: () => press(() => ask(`/api/chats/${chat}/again`, {})) }, text.again);
    return [make("div", { className: "card", role: "alert" }, make("p", {}, text.failed), make("div", { className: "buttons" }, again))];
  }
  if (!view.waiting) return [];
  const answer = (agree) => () => press(() => ask(`/api/chats/${chat}/confirm`, { agree }));
  return [
    make("section", { className: "card", ariaLabel: text.confirmTitle, ariaLive: "polite" },
      make("h3", {}, text.confirmTitle),
      make("p", {}, view.waiting),
      make("p", {}, make("small", {}, text.unasked)),
      make("div", { className: "buttons" },
        make("button", { type: "button", className: "button", onclick: answer(true) }, text.confirm),
        make("button", { type: "button", className: "button quiet", onclick: answer(false) }, text.leave))),
  ];
}

function showRefund(refund) {
  const text = words[lang];
  const reason = text.why[refund.why.split(/[ ,]+/).at(-1)] ?? refund.why;
  const card = make("article", { className: "card" },
    make("p", { className: "amount" }, refund.amount),
    make("p", {}, text.refundFor(refund)),
    make("p", {}, reason),
    refund.account ? make("p", {}, text.account(refund.account)) : null);
  if (refund.status !== "waiting") {
    card.append(make("p", {}, make("b", {}, text.refundStatus[refund.status]), refund.note ? `: ${refund.note}` : ""));
    return card;
  }
  const note = make("input", { maxLength: 300, autocomplete: "off" });
  const decide = (approve) => () => press(() => ask(`/api/refunds/${refund.id}`, { approve, note: note.value }));
  card.append(
    make("label", {}, text.note, note),
    make("div", { className: "buttons" },
      make("button", { type: "button", className: "button", onclick: decide(true) }, text.approve),
      make("button", { type: "button", className: "button quiet", onclick: decide(false) }, text.decline)));
  return card;
}

function showOrder(order) {
  const items = order.items.map((item) => (item.quantity > 1 ? `${item.name} × ${item.quantity}` : item.name));
  return make("li", {},
    make("span", {}, items.join(", ")), make("span", {}, order.total),
    make("small", {}, order.order_id), make("small", {}, words[lang].orderStatus[order.status]));
}

function showLine(line) {
  const time = new Date(line.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
  return make("li", { className: line.who },
    make("details", {},
      make("summary", {}, make("small", {}, words[lang].who[line.who]), line.what, make("small", {}, time)),
      make("pre", {}, readable(line.detail))));
}

// A tool's answer is JSON inside JSON. One value on each line reads better than the escapes.
function readable(detail) {
  return Object.entries(JSON.parse(detail))
    .map(([name, value]) => `${name}: ${typeof value === "string" ? value : JSON.stringify(value)}`)
    .join("\n");
}

function showWords() {
  const text = words[lang];
  document.documentElement.lang = lang;
  document.title = text.pageTitle;
  for (const node of document.querySelectorAll("[data-words]")) node.textContent = text[node.dataset.words];
  for (const button of $("languages").children) button.setAttribute("aria-pressed", button.dataset.lang === lang);
  $("text").placeholder = text.placeholder;
  $("text").setAttribute("aria-label", text.placeholder);
  $("send").setAttribute("aria-label", text.send);
  $("people").replaceChildren(
    ...people.map((one) => make("option", { value: one.id, selected: one.id === person }, one.name[lang])),
  );
  const me = people.find((one) => one.id === person);
  $("about").textContent = me.about[lang];
  $("orders-title").textContent = text.orders(me.name[lang]);
  $("tries").replaceChildren(
    ...me.try.map((line) => make("li", {}, make("button", { type: "button", className: "button quiet", onclick: () => send(line[lang]) }, line[lang]))),
  );
}

function send(text) {
  return press(async () => {
    await ask(`/api/chats/${chat}/messages`, { text });
    $("text").value = "";
  });
}

$("write").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (text && view?.state !== "working") send(text);
});
$("text").addEventListener("keydown", (event) => {
  // isComposing: Enter that only finishes a letter on some keyboards must not send.
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $("write").requestSubmit();
  }
});
$("people").addEventListener("change", () => {
  person = keep("person", $("people").value);
  showWords();
  attempt(startChat, startChat);
});
$("languages").addEventListener("click", (event) => {
  lang = event.target.dataset.lang ?? lang;
  localStorage.setItem("lang", lang);
  showWords();
  $("log").replaceChildren();
  attempt(look);
});
$("sides").addEventListener("click", (event) => {
  const { side } = event.target.closest("button").dataset;
  document.body.dataset.side = side;
  for (const button of $("sides").children) button.setAttribute("aria-pressed", button.dataset.side === side);
});
async function startOver() {
  await startVisit();
  await startChat();
}
$("restart").addEventListener("click", () => attempt(startOver, startOver));

async function open() {
  people = await ask("/api/people");
  person = people.some((one) => one.id === person) ? person : people[0].id;
  showWords();
  if (visit && chat) {
    try {
      return await look();
    } catch (error) {
      if (!(error instanceof Refused)) throw error;
    }
  }
  await startOver();
}
await attempt(open, open);
