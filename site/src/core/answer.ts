// What the chatbot tells about one question, as its `POST /api/ask` replies (chatbot/README.md).

export type Lang = "en" | "ka";

export interface FoundPassage {
  // The page and its section, such as `returns#window`.
  readonly id: string;
  readonly title: string;
  readonly text: string;
  readonly lang: Lang;
  // How well it fits the question, from 0 to 1.
  readonly score: number;
  readonly byKeywords: number | undefined;
  readonly byMeaning: number | undefined;
  // Its number in the answer, when the answer cites it.
  readonly cited: number | undefined;
}

export interface ModelUse {
  readonly name: string;
  readonly seconds: number;
  readonly tokensRead: number;
  readonly tokensWritten: number;
  // At list price. Unknown for a model without one.
  readonly dollars: number | undefined;
}

export interface Told {
  readonly kind: "answer" | "unknown";
  readonly text: string;
  readonly lang: Lang;
  readonly searched: string;
  readonly how: "typed" | "georgian" | "reworded";
  // Best first.
  readonly passages: readonly FoundPassage[];
  // Under this score for the best passage, no model is asked.
  readonly refuseBelow: number;
  // Missing when the pages had nothing and no model was asked.
  readonly model: ModelUse | undefined;
  readonly seconds: number;
}
