import type { Trouble } from "../core/desk";

// Why the order agent couldn't be asked, in a shape the page can put into words.
export class DeskError extends Error {
  readonly trouble: Trouble;

  constructor(trouble: Trouble, options?: ErrorOptions) {
    super(trouble.kind, options);
    this.name = "DeskError";
    this.trouble = trouble;
  }
}
