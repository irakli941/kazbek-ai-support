import { words } from "./words.js";

const MARKS = /(\[\d+\])/;
const MARK = /^\[(\d+)\]$/;

const $ = (id) => document.getElementById(id);

let lang = savedLanguage() ?? (navigator.language.startsWith("ka") ? "ka" : "en");
let googleReads = true;
let busy = false;
let asked = 0;

// A browser that blocks site data throws here. The page then just forgets the choice.
function savedLanguage() {
  try {
    return localStorage.getItem("lang");
  } catch {
    return null;
  }
}

function saveLanguage() {
  try {
    localStorage.setItem("lang", lang);
  } catch {}
}

// Everything on the page is made here, as text. Nothing a model or a stranger wrote becomes HTML.
function make(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null && child !== ""));
  return node;
}

// "$8 [1]." becomes text with a button for each mark, which opens that source.
function withMarks(text, sources) {
  return text.split(MARKS).map((part) => {
    const n = Number(MARK.exec(part)?.[1]);
    if (!sources[n - 1]) return part;
    const open = () => {
      sources[n - 1].open = true;
      sources[n - 1].firstChild.focus();
    };
    return make("button", { type: "button", className: "mark", ariaLabel: words[lang].source(n), onclick: open }, String(n));
  });
}

// The cited passages in the order of their numbers, each one folded.
function sourcesOf(answer) {
  return answer.passages
    .filter((passage) => passage.cited)
    .sort((a, b) => a.cited - b.cited)
    .map((passage) => make("details", { lang: passage.lang },
      make("summary", {}, make("b", {}, String(passage.cited)), passage.title),
      make("p", {}, passage.text)));
}

const bubble = (answer, sources) => make("p", { className: "told", lang: answer.lang }, ...withMarks(answer.text, sources));

function showReply(answer, sources = sourcesOf(answer)) {
  return [
    bubble(answer, sources),
    sources.length ? make("div", { className: "sources" }, ...sources) : null,
  ].filter(Boolean);
}

function byline(answer) {
  return words[lang].byline(answer.model && shortName(answer.model), answer.seconds.toFixed(1));
}

const shortName = (model) => model.name.split("/").at(-1);
// Low ones get a third digit and are rounded down, or one just under the limit would read as the limit.
function fit(score) {
  if (score < 0.001) return "<0.001";
  return score < 0.01 ? (Math.floor(score * 1000) / 1000).toFixed(3) : score.toFixed(2);
}

function showWhy(answer, sources, question) {
  const text = words[lang];
  const cited = answer.passages.some((passage) => passage.cited);
  const panel = { answer, sources, question, putBack: () => {} };
  return make("details", { className: "why" },
    make("summary", {},
      make("span", { className: "open link" }, text.why),
      make("span", { className: "small" }, byline(answer))),
    make("div", { className: "sheet" },
      make("p", { className: "big", lang: answer.lang }, answer.searched),
      make("p", { className: "small" }, text.searched[answer.how]),
      ...(answer.passages.length ? [
        make("h2", {}, text.closest(answer.passages.length)),
        make("p", { className: "small" }, text.fits, cited ? ` ${text.pull}` : ""),
        make("ol", { className: "fits" }, ...answer.passages.map((passage) => showFit(passage, panel))),
      ] : []),
      ...spent(answer)));
}

function spent(answer) {
  const text = words[lang];
  const { model } = answer;
  if (!model) return [make("p", {}, text.nothingSpent(answer.refuse_below))];
  if (model.kept) return [make("p", {}, text.kept)];
  const name = shortName(model);
  return [
    make("p", {}, answer.kind === "unknown" ? `${text.noSource} ` : "", price(model.dollars)),
    make("p", { className: "small" },
      model.tokens_read ? text.read(name, model.tokens_read, model.tokens_written) : text.noTokens(name),
      " ",
      text.took(model.seconds.toFixed(1), answer.seconds.toFixed(1))),
  ];
}

function price(dollars) {
  if (dollars === null) return words[lang].noPrice;
  if (dollars === 0) return words[lang].free;
  return words[lang].price(dollars * 1000 < 0.01 ? "<$0.01" : `$${(dollars * 1000).toFixed(2)}`);
}

// One found passage. The line under it is as dark as far as the passage fits.
function showFit(passage, panel) {
  const text = words[lang];
  const row = make("li", { className: "fit" },
    passage.cited ? make("b", { className: "number", role: "img", ariaLabel: text.cited(passage.cited) }, String(passage.cited)) : null,
    make("details", { className: "passage", lang: passage.lang },
      make("summary", { className: "name" }, make("span", {}, passage.title)),
      make("p", { className: "words" }, passage.text)),
    make("span", { className: "score" }, fit(passage.score)),
    make("p", { className: "small places" }, text.places(passage.by_keywords, passage.by_meaning)));
  row.style.setProperty("--fit", passage.score);
  if (passage.cited) row.append(pullButton(passage, row, panel));
  return row;
}

// Takes one passage out and asks again. Only one is out at a time.
function pullButton(passage, row, panel) {
  const text = words[lang];
  const button = make("button", { type: "button" });
  const isIn = () => {
    Object.assign(button, { className: "button quiet pull", ariaLabel: text.takeOut(passage.title), title: text.takeOut(passage.title), textContent: "×", onclick: takeOut });
  };
  const takeOut = async () => {
    if (busy) return;
    const focused = row.contains(document.activeElement);
    panel.putBack();
    const result = make("div", { className: "compare" }, make("p", { className: "waiting" }, text.askingAgain));
    panel.putBack = () => {
      row.classList.remove("out");
      result.remove();
      isIn();
      panel.putBack = () => {};
    };
    Object.assign(button, { className: "button quiet pull back", ariaLabel: null, title: "", textContent: text.putBack, onclick: () => panel.putBack() });
    row.classList.add("out");
    row.append(result);
    setBusy(true);
    const { answer, trouble } = await request({ question: panel.question, without: passage.id }, takeOut);
    result.replaceChildren(...(trouble ?? showBoth(panel, answer)));
    setBusy(false);
    // A button that waits loses the keyboard's place, unless the visitor has moved on by then.
    if (focused && [button, document.body].includes(document.activeElement)) button.focus({ preventScroll: true });
  };
  isIn();
  return button;
}

// The first answer's sources are open to press right above, so only the new one lists its own.
function showBoth(panel, after) {
  const text = words[lang];
  const another = after.model && after.model.name !== panel.answer.model.name;
  return [
    make("p", { className: "big" }, after.kind === "answer" ? text.stillAnswers : text.noLonger),
    another ? make("p", { className: "small" }, text.anotherModel) : null,
    make("div", { className: "sides" },
      make("section", {}, make("h3", {}, text.withIt), bubble(panel.answer, panel.sources)),
      make("section", {}, make("h3", {}, text.withoutIt), ...showReply(after), make("p", { className: "small" }, byline(after)))),
  ].filter(Boolean);
}

function showTrouble(text, retry) {
  const again = retry && make("button", { type: "button", className: "button quiet again", onclick: retry }, words[lang].again);
  return [make("div", { className: "told trouble", role: "alert" }, text, again)];
}

// The answer, or what to show in its place.
async function request(body, retry) {
  let response;
  try {
    response = await fetch("api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (response.ok) return { answer: await response.json() };
  } catch {
    return { trouble: showTrouble(words[lang].offline, retry) };
  }
  if (response.status === 429) {
    return { trouble: showTrouble(words[lang].limit(Number(response.headers.get("Retry-After"))), null) };
  }
  // Trying again can't help here, and would cost the visitor another question.
  if (response.status === 422) return { trouble: showTrouble(words[lang].gone, null) };
  return { trouble: showTrouble(words[lang].failed, retry) };
}

function setBusy(now) {
  busy = now;
  for (const button of [$("send"), ...$("tries").querySelectorAll("button"), ...document.querySelectorAll(".again, .pull")]) {
    button.disabled = now;
  }
}

async function fill(turn, question) {
  if (busy) return;
  setBusy(true);
  turn.replaceChildren(
    make("p", { className: "asked" }, question),
    make("p", { className: "waiting" }, words[lang].waiting),
  );
  // Not smooth: browsers sometimes drop a smooth scroll, and the question then stays under the field.
  turn.scrollIntoView();
  const { answer, trouble } = await request({ question }, () => fill(turn, question));
  const sources = answer && sourcesOf(answer);
  turn.lastChild.replaceWith(...(trouble ?? [...showReply(answer, sources), showWhy(answer, sources, question)]));
  setBusy(false);
}

function ask(question) {
  if (busy) return;
  asked += 1;
  const turn = make("li", { id: `turn-${asked}` });
  $("talk").append(turn);
  fill(turn, question);
}

function showWords() {
  const text = words[lang];
  document.documentElement.lang = lang;
  document.title = text.pageTitle;
  for (const node of document.querySelectorAll("[data-words]")) node.textContent = text[node.dataset.words];
  for (const button of $("languages").children) button.setAttribute("aria-pressed", button.dataset.lang === lang);
  $("question").placeholder = text.placeholder;
  $("question").setAttribute("aria-label", text.placeholder);
  $("send").setAttribute("aria-label", text.send);
  $("notice").textContent = googleReads ? text.google : text.noGoogle;
  $("tries").replaceChildren(
    ...text.tries.map((line) => make("li", {}, make("button", { type: "button", className: "button quiet", disabled: busy, onclick: () => ask(line) }, line))),
  );
}

$("write").addEventListener("submit", (event) => {
  event.preventDefault();
  const question = $("question").value.trim();
  if (!question || busy) return;
  $("question").value = "";
  ask(question);
});
$("question").addEventListener("keydown", (event) => {
  // isComposing: Enter that only finishes a letter on some keyboards must not send.
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $("write").requestSubmit();
  }
});
$("languages").addEventListener("click", (event) => {
  lang = event.target.dataset.lang ?? lang;
  saveLanguage();
  showWords();
});

showWords();
try {
  googleReads = (await (await fetch("api/about")).json()).google_reads;
  showWords();
} catch {
  // The stricter notice stays.
}
