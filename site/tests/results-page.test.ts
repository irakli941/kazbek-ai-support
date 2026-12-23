import { readFile } from "node:fs/promises";
import { describe, expect, it } from "vitest";

const page = (path: string): Promise<string> => readFile(new URL(path, import.meta.url), "utf8");

const LINKS_TO_RESULTS = /<a [^>]*href="dashboard\/"/u;
const INSIDE_STYLES = /<link rel="stylesheet" href="inside\.css"/u;
const PROGRAMS = /<script src="page\.js" type="module"/gu;

describe("the test results under the mountain", () => {
  it("cost the first screen nothing: it only links to them", async () => {
    const lines = (await page("../index.html")).split("\n").filter((line) => line.includes("dashboard/"));
    expect(lines).toHaveLength(1);
    expect(lines[0]).toMatch(LINKS_TO_RESULTS);
  });

  // What services/results-page.ts takes from part 3's page.
  it("have a page with a body, styles and one program", async () => {
    const results = await page("../public/dashboard/index.html");
    expect(results).toContain("<main");
    expect(results).toContain('id="field"');
    expect(results).toMatch(INSIDE_STYLES);
    expect(results.match(PROGRAMS)).toHaveLength(1);
  });
});
