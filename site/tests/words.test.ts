import { describe, expect, it } from "vitest";
import { WORDS } from "../src/core/words";

function limit(seconds: number): [string, string] {
  const failure = { kind: "limit", seconds } as const;
  return [WORDS.en.failure(failure), WORDS.ka.failure(failure)];
}

describe("the wait for the demo's limit", () => {
  it("is told in minutes while it is short", () => {
    expect(limit(30)).toEqual([
      "The demo's free limit is used up. It opens again in 1 minute.",
      "დემოს უფასო ლიმიტი ამოიწურა. ისევ გაიხსნება 1 წუთში.",
    ]);
    expect(limit(89 * 60)[0]).toContain("in 89 minutes.");
  });

  it("is told in hours once it is long, as after the daily cap", () => {
    expect(limit(90 * 60)[0]).toContain("in 2 hours.");
    expect(limit(73_759)).toEqual([
      "The demo's free limit is used up. It opens again in 21 hours.",
      "დემოს უფასო ლიმიტი ამოიწურა. ისევ გაიხსნება 21 საათში.",
    ]);
    expect(limit(3600 * 1.5 - 1)[0]).toContain("minutes");
  });
});
