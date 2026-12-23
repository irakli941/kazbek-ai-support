import type { Lang } from "./answer";

export function isLang(wish: string | null): wish is Lang {
  return wish === "en" || wish === "ka";
}

export interface Wishes {
  // By the address.
  readonly asked: string | null;
  readonly remembered: string | null;
  // Not a reload, and not a way back to a page that was open before.
  readonly isNew: boolean;
}

// The language a page opens in. A link that asks for one gets it. On a reload or on the way back the
// visitor may have changed it since the link, so there the remembered one comes first.
export function startingLang({ asked, remembered, isNew }: Wishes, browser: readonly string[]): Lang {
  const wish = (isNew ? [asked, remembered] : [remembered, asked]).find(isLang);
  return wish ?? (browser.some((tongue) => tongue.toLowerCase().startsWith("ka")) ? "ka" : "en");
}
