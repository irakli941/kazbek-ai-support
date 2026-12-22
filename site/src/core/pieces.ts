// An answer in pieces: its words, and the source marks the chatbot writes as [1].

export type Piece =
  { readonly kind: "text"; readonly text: string } | { readonly kind: "source"; readonly number: number };

const SOURCE = /\[(?<number>\d{1,2})\]/gu;

export function pieces(answer: string): readonly Piece[] {
  const found: Piece[] = [];
  let from = 0;
  for (const mark of answer.matchAll(SOURCE)) {
    if (mark.index > from) {
      found.push({ kind: "text", text: answer.slice(from, mark.index) });
    }
    found.push({ kind: "source", number: Number(mark.groups?.number) });
    from = mark.index + mark[0].length;
  }
  if (from < answer.length) {
    found.push({ kind: "text", text: answer.slice(from) });
  }
  return found;
}
