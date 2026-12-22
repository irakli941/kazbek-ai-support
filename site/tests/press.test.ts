import { describe, expect, it } from "vitest";
import { onPress } from "../src/web/press";

function pressesOf(from: readonly [number, number], to: readonly [number, number]): number {
  const stage = new EventTarget();
  let presses = 0;
  onPress(stage as unknown as HTMLElement, () => {
    presses += 1;
  });
  for (const [type, [clientX, clientY]] of [
    ["pointerdown", from],
    ["click", to],
  ] as const) {
    stage.dispatchEvent(Object.assign(new Event(type), { clientX, clientY }));
  }
  return presses;
}

describe("a press on the mountain", () => {
  it("counts when the pointer stayed where it was, give or take a shaky hand", () => {
    expect(pressesOf([100, 100], [100, 100])).toBe(1);
    expect(pressesOf([100, 100], [103, 98])).toBe(1);
  });

  it("doesn't count when the visitor tried to turn the mountain", () => {
    expect(pressesOf([100, 100], [160, 100])).toBe(0);
    expect(pressesOf([100, 100], [100, 92])).toBe(0);
  });
});
