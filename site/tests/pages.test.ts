import { describe, expect, it } from "vitest";
import { lastSeen } from "../src/core/pages";

const RESULTS = new URL("https://shop.example/dashboard/?lang=ka");
const entries = [
  "https://shop.example/",
  "https://shop.example/dashboard/?lang=en",
  null,
  "https://shop.example/?chat=off",
  "https://shop.example/dashboard/",
  "https://shop.example/",
].map((url, index) => ({ key: `k${index}`, index, url }));

describe("going to the other page", () => {
  it("goes back to where that page was last, whatever its address asked for", () => {
    expect(lastSeen(entries.slice(0, 4), 3, RESULTS)?.key).toBe("k1");
    expect(lastSeen(entries, 5, RESULTS)?.key).toBe("k4");
  });

  it("goes on to it when it is ahead, after coming back here", () => {
    expect(lastSeen(entries.slice(0, 2), 0, RESULTS)?.key).toBe("k1");
  });

  it("finds nothing when it wasn't open in this tab, or the entry hides its address", () => {
    expect(lastSeen(entries.slice(2, 4), 3, RESULTS)).toBeUndefined();
    expect(lastSeen([], -1, RESULTS)).toBeUndefined();
  });
});
