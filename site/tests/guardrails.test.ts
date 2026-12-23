// Proves each of this folder's own lint rules on a line that breaks it and a line that doesn't
// (ADR 0003). A rule that stops catching its mistake fails here.

import { spawnSync } from "node:child_process";
import { readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { pid } from "node:process";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const SITE = fileURLToPath(new URL("..", import.meta.url));

// The rules go by the folder a file is in, so the sample is written there for the moment of the check.
function lint(folder: string, code: string): { passed: boolean; said: string } {
  const path = `${folder}/lint-sample-${pid}.ts`;
  writeFileSync(SITE + path, code);
  try {
    const run = spawnSync("node_modules/.bin/biome", ["lint", "--error-on-warnings", path], {
      cwd: SITE,
      encoding: "utf8",
    });
    return { passed: run.status === 0, said: run.stdout + run.stderr };
  } finally {
    rmSync(SITE + path);
  }
}

describe("core/ stays plain logic", () => {
  it("may not use three.js", () => {
    const { passed, said } = lint(
      "src/core",
      'import { Vector3 } from "three";\nexport const up = new Vector3(0, 1, 0);\n',
    );
    expect(passed).toBe(false);
    expect(said).toContain("core/ is plain logic");
  });

  it("may not reach into web/ or services/", () => {
    for (const from of ["../web/mountain", "../services/terrain-files"]) {
      const { passed, said } = lint("src/core", `import { thing } from "${from}";\nexport const kept = thing;\n`);
      expect(passed).toBe(false);
      expect(said).toContain("core/ is the inside layer");
    }
  });

  it("may use its own modules", () => {
    const { passed, said } = lint("src/core", 'import { LOOK } from "./look";\nexport const { stretch } = LOOK;\n');
    expect(said).not.toContain("noRestrictedImports");
    expect(passed).toBe(true);
  });
});

describe("services/ sits under web/", () => {
  it("may not use web/ or three.js", () => {
    const web = lint("src/services", 'import { thing } from "../web/mountain";\nexport const kept = thing;\n');
    expect(web.passed).toBe(false);
    expect(web.said).toContain("services/ sits under web/");
    const three = lint("src/services", 'import { Vector3 } from "three";\nexport const up = new Vector3(0, 1, 0);\n');
    expect(three.passed).toBe(false);
    expect(three.said).toContain("services/ loads and checks outside data");
  });

  it("may use core/", () => {
    const { passed } = lint("src/services", 'import { LOOK } from "../core/look";\nexport const { stretch } = LOOK;\n');
    expect(passed).toBe(true);
  });
});

describe("the site and the other parts", () => {
  it("may not import the chatbot or the agent from any layer", () => {
    for (const folder of ["src/core", "src/services", "src/web", "src"]) {
      const { passed, said } = lint(
        folder,
        'import { answer } from "../../../chatbot/src/answer";\nexport const kept = answer;\n',
      );
      expect(passed).toBe(false);
      expect(said).toContain("noRestrictedImports");
    }
  });

  it("may take the shop's brand files from store/", () => {
    const { passed } = lint(
      "src/web",
      'import logoUrl from "../../../store/brand/logo-white.svg";\nexport const logo = logoUrl;\n',
    );
    expect(passed).toBe(true);
  });
});

// What a model or a visitor wrote goes on the page as text. These are the ways to put it there as
// HTML instead, where a "<script>" in an answer would run.
const AS_HTML =
  /\b(?:innerHTML|outerHTML|insertAdjacentHTML|document\.writeln?|setHTML|setHTMLUnsafe|createContextualFragment|parseFromString|srcdoc)\b/u;

function writesHtml(code: string): boolean {
  return AS_HTML.test(code);
}

// The one file that reads HTML. It reads the test results' own page, a file published with the site, from a
// fixed address, and no visitor or model writes to it (ADR 0022).
const READS_OUR_PAGE = "services/results-page.ts";

describe("text goes on the page as text", () => {
  it("is caught when code writes HTML, and not when it writes text", () => {
    expect(writesHtml("answer.innerHTML = told.text;")).toBe(true);
    expect(writesHtml("card.insertAdjacentHTML(where, text);")).toBe(true);
    expect(writesHtml("document.writeln(told.text);")).toBe(true);
    expect(writesHtml("card.append(range.createContextualFragment(told.text));")).toBe(true);
    expect(writesHtml('new DOMParser().parseFromString(told.text, "text/html");')).toBe(true);
    expect(writesHtml("answer.setHTML(told.text);")).toBe(true);
    expect(writesHtml("answer.textContent = told.text;")).toBe(false);
    expect(writesHtml("card.replaceChildren(line);")).toBe(false);
  });

  it("holds for every file of the site: use textContent, or build elements", () => {
    const files = readdirSync(`${SITE}src`, { recursive: true, encoding: "utf8" }).filter((file) =>
      file.endsWith(".ts"),
    );
    expect(files.length).toBeGreaterThan(10);
    const offenders = files.filter((file) => writesHtml(readFileSync(`${SITE}src/${file}`, "utf8")));
    expect(offenders).toEqual([READS_OUR_PAGE]);
  });

  it("lets that one file parse one page, at one address written in it", () => {
    const code = readFileSync(`${SITE}src/${READS_OUR_PAGE}`, "utf8");
    expect(code.match(new RegExp(AS_HTML, "gu"))).toEqual(["parseFromString"]);
    expect(code.match(/\bfetch\(/gu)).toHaveLength(1);
    expect(code).toContain('const PLACE = import.meta.env.DEV ? "dashboard/index.html" : "dashboard/";');
    expect(code).toContain("fetch(at)");
  });
});

// The published page's content policy (public/_headers) refuses a style attribute, and the dev
// server doesn't, so one works until the day it is published.
const AS_STYLE_ATTRIBUTE = /\bstyle:\s*[`"']|setAttribute\(\s*["']style["']/u;

describe("styles the published page allows", () => {
  it("is caught when code writes a style attribute, and not when it sets a property", () => {
    expect(AS_STYLE_ATTRIBUTE.test('el("i", { style: `--share: 1` })')).toBe(true);
    expect(AS_STYLE_ATTRIBUTE.test('bar.setAttribute("style", "width: 10px");')).toBe(true);
    expect(AS_STYLE_ATTRIBUTE.test('bar.style.setProperty("--share", "0.5");')).toBe(false);
  });

  it("holds for every file of the site: use style.setProperty", () => {
    const files = readdirSync(`${SITE}src`, { recursive: true, encoding: "utf8" }).filter((file) =>
      file.endsWith(".ts"),
    );
    const offenders = files.filter((file) => AS_STYLE_ATTRIBUTE.test(readFileSync(`${SITE}src/${file}`, "utf8")));
    expect(offenders).toEqual([]);
  });
});
