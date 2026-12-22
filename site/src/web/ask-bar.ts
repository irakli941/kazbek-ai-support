// The foot of the page: what this is, and a field for a question of one's own.

import type { Words } from "../core/words";
import { el, icon } from "./elements";

export interface Field {
  readonly form: HTMLFormElement;
  readonly input: HTMLInputElement;
  readonly submit: HTMLButtonElement;
}

export function createField(asked: (typed: string) => void): Field {
  const input = el("input", { type: "text", enterkeyhint: "send", autocomplete: "off" });
  const submit = el("button", { type: "submit" }, icon("up"));
  const form = el("form", { class: "field" }, input, submit);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    asked(input.value);
  });
  return { form, input, submit };
}

export function nameField({ input, submit }: Field, placeholder: string, label: string, send: string): void {
  input.placeholder = placeholder;
  input.setAttribute("aria-label", label);
  submit.setAttribute("aria-label", send);
}

export class AskBar {
  readonly element = el("section", { class: "bar" });
  readonly #title = el("h1", { tabindex: -1 });
  readonly #under = el("p", { class: "under" });
  readonly #said = el("p", { class: "said", role: "status" });
  readonly #field: Field;

  constructor(credit: HTMLElement, asked: (typed: string) => void) {
    this.#field = createField(asked);
    this.element.append(this.#title, this.#under, this.#field.form, this.#said, credit);
  }

  readonly write = (words: Words, under: string): void => {
    this.#title.replaceChildren(...words.title.map((line) => el("span", {}, line)));
    this.#under.textContent = under;
    nameField(this.#field, words.placeholder, words.fieldLabel, words.send);
  };

  readonly say = (line: string): void => {
    this.#said.textContent = line;
  };

  readonly clear = (): void => {
    this.#field.input.value = "";
  };

  // With saved answers the field is hidden, so the title takes the focus.
  readonly focus = (): void => {
    const into = this.#field.form.checkVisibility() ? this.#field.input : this.#title;
    into.focus({ preventScroll: true });
  };
}
