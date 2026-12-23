// The answers to one question, side by side, over the page.

import { make } from "./draw.js";
import { LANGS } from "./places.js";

const SOURCE = / ?\[\d+\]/g; // the page doesn't show the sources, so their numbers mean nothing here
const GEORGIAN = /[ა-ჰ]/;
export const tongue = (words) => (GEORGIAN.test(words) ? "ka" : "");

export function createReader() {
  const element = make("dialog", { className: "reader" });
  element.addEventListener("click", (event) => event.target === element && element.close());

  function languages(index, all) {
    const { questions } = all.data;
    const { id, lang: now } = questions[index];
    const base = id.slice(0, id.lastIndexOf("."));
    const found = LANGS.map((lang) => [lang, questions.findIndex((one) => one.id === `${base}.${lang}`)]).filter(([, at]) => at >= 0);
    const turn = (at) => {
      open(at, all);
      element.querySelector("[aria-pressed=true]").focus();
    };
    return make("div", { className: "choices", role: "group", ariaLabel: all.words.asked }, found.map(([lang, at]) =>
      make("button", { type: "button", aria: { pressed: String(lang === now) }, onclick: () => turn(at) }, all.words.panels[lang])));
  }

  function answer({ data, words }, row, index) {
    const { answer: given } = data.lights[row][index];
    const said = given.text.replace(SOURCE, "");
    return make("li", { className: given.right ? "" : "bad" },
      make("h3", {}, data.models[row].row.model, make("small", {}, given.right ? words.right : words.wrong)),
      make("p", { lang: tongue(said) }, said || words.noAnswer));
  }

  function open(index, all) {
    const { data, words, order } = all;
    const { text } = data.questions[index];
    const many = data.models.length;
    element.replaceChildren(
      make("div", { className: "bar" }, languages(index, all), make("button", { type: "button", className: "button quiet", autofocus: true, onclick: () => element.close() }, words.close)),
      make("h2", { id: "asked", lang: tongue(text) }, text),
      make("p", { className: "small" }, words.gotRight(many - data.missed[index], many)),
      make("ul", {}, order.map((row) => answer(all, row, index))));
    element.setAttribute("aria-labelledby", "asked");
    if (!element.open) element.showModal();
    element.scrollTop = 0;
  }
  return { element, open };
}
