// On a low phone the lights of the results can never show enough of themselves to rise, so their
// title has to be able to start them (part 3's arrival.js).

import { beforeEach, describe, expect, it, vi } from "vitest";

type Look = (entries: { isIntersecting: boolean }[]) => void;

const ARRIVAL = new URL("../public/dashboard/arrival.js", import.meta.url).href;
const lookAt = new Map<unknown, Look>();

class Observer {
  readonly #look: Look;
  constructor(look: Look) {
    this.#look = look;
  }
  readonly observe = (element: unknown): void => {
    lookAt.set(element, this.#look);
  };
  readonly disconnect = vi.fn<() => void>();
}

async function watched(): Promise<() => void> {
  const rise = vi.fn<() => void>();
  const { onArrival } = (await import(ARRIVAL)) as {
    onArrival: (lights: string, title: string, rise: () => void) => void;
  };
  onArrival("lights", "title", rise);
  return rise;
}

describe("the lights of the results", () => {
  beforeEach(() => {
    lookAt.clear();
    vi.stubGlobal("IntersectionObserver", Observer);
    vi.stubGlobal("innerHeight", 664);
    vi.stubGlobal("document", { getElementById: () => null, documentElement: { dataset: {} } });
  });

  it("rise when only their title has arrived", async () => {
    const rise = await watched();
    lookAt.get("lights")?.([{ isIntersecting: false }]);
    expect(rise).not.toHaveBeenCalled();
    lookAt.get("title")?.([{ isIntersecting: true }]);
    expect(rise).toHaveBeenCalledOnce();
  });

  it("rise once, however often either is seen", async () => {
    const rise = await watched();
    lookAt.get("lights")?.([{ isIntersecting: true }]);
    lookAt.get("title")?.([{ isIntersecting: true }]);
    lookAt.get("lights")?.([{ isIntersecting: true }]);
    expect(rise).toHaveBeenCalledOnce();
  });
});
