// The same text always gives the same number, from 0 up to 1. FNV-1a, which is all bit work.
export function numberFrom(text: string): number {
  let hash = 2_166_136_261;
  for (const letter of text) {
    hash = Math.imul(hash ^ (letter.codePointAt(0) ?? 0), 16_777_619);
  }
  return (hash >>> 0) / 4_294_967_296;
}
