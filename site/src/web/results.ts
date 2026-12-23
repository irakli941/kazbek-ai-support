// The test results under the mountain. They are the page at dashboard/, put into a shadow tree, so its
// styles and this page's don't meet. Its program finds the tree by this element's id, #results.

import { loadResultsPage } from "../services/results-page";
import { el } from "./elements";

function loaded(node: HTMLLinkElement | HTMLScriptElement): Promise<void> {
  return new Promise((done, failed) => {
    node.addEventListener("load", () => done());
    node.addEventListener("error", () => failed(new Error("A file of the test results didn't load.")));
  });
}

export class Results {
  readonly #host: HTMLElement;
  #page: HTMLElement | undefined;
  #loading: Promise<void> | undefined;

  constructor(host: HTMLElement) {
    this.#host = host;
  }

  // Once a visit. After a failure the link to the results' own page stands here.
  readonly load = (): Promise<void> => {
    this.#loading ??= this.#open().catch((error: unknown) => {
      this.#host.classList.add("failed");
      // The link to them stands in the page itself, which the tree would cover.
      this.#host.shadowRoot?.replaceChildren(el("slot", {}));
      this.#page = undefined;
      throw error;
    });
    return this.#loading;
  };

  // How far down the page they begin.
  get top(): number {
    return this.#host.offsetTop;
  }

  // Whether their own ground hides the mountain now.
  get coversAll(): boolean {
    const sections = this.#page?.querySelector("#sections");
    return sections ? sections.getBoundingClientRect().top <= 0 : false;
  }

  // Their header and their lamp show only where they are.
  readonly here = (isHere: boolean): void => {
    this.#page?.classList.toggle("here", isHere);
  };

  readonly #open = async (): Promise<void> => {
    const { body, styles, early, program } = await loadResultsPage();
    document.head.append(...early.map((link) => document.importNode(link)));
    const page = el("div", { class: "inside", "data-public": "" });
    page.append(...body);
    const sheets = styles.map((href) => el("link", { rel: "stylesheet", href }));
    const styled = Promise.all(sheets.map(loaded));
    // Out of the page until it is whole, so nobody sees it without its styles.
    page.hidden = true;
    const tree = this.#host.shadowRoot ?? this.#host.attachShadow({ mode: "open" });
    tree.replaceChildren(...sheets, page);
    await styled;
    page.hidden = false;
    this.#page = page;
    const script = el("script", { type: "module", src: program });
    const started = loaded(script);
    document.head.append(script);
    await started;
  };
}
