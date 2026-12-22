// Reads one field at a time out of a reply, and says which one is wrong.

export type Fields = Record<string, unknown>;

export function fields(value: unknown, what: string): Fields {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new TypeError(`${what} should be an object.`);
  }
  return value as Fields;
}

export function text(from: Fields, key: string): string {
  const value = from[key];
  if (typeof value !== "string") {
    throw new TypeError(`"${key}" should be text.`);
  }
  return value;
}

export function count(from: Fields, key: string): number {
  const value = from[key];
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    throw new TypeError(`"${key}" should be a number, 0 or more.`);
  }
  return value;
}

export function maybeCount(from: Fields, key: string): number | undefined {
  return from[key] === null || from[key] === undefined ? undefined : count(from, key);
}

export function oneOf<const T extends string>(from: Fields, key: string, allowed: readonly T[]): T {
  const value = allowed.find((word) => word === from[key]);
  if (value === undefined) {
    throw new TypeError(`"${key}" should be one of: ${allowed.join(", ")}.`);
  }
  return value;
}
