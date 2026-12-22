// When nobody is asking, saved questions play on their own, each marked "Replay" (docs/specs/demo-site-replay.md).
// The answers to them are in public/saved/answers.json, the real chatbot's from 21 Dec 2026.

import type { Lang } from "./answer";

// Seconds of quiet before the first one, between two, and after the visitor last did something.
export const FIRST_AFTER = 6;
export const EVERY = 9;
export const AFTER_VISITOR = 20;
// More would crowd the mountain; the oldest goes when a new one comes.
export const MOST_LIT = 4;

export const REPLAYED: Readonly<Record<Lang, readonly string[]>> = {
  en: [
    "When is the season for climbing Kazbek?",
    "How do I avoid altitude sickness on Kazbek?",
    "What do I need for a cold night at Bethlemi hut?",
    "Is the glacier below Bethlemi hut dangerous?",
    "Where do rocks fall on the way up Kazbek?",
    "How cold is it on the summit of Kazbek?",
    "Do I need a helmet on Kazbek?",
    "How steep is the ice below the summit of Kazbek?",
    "When do summit parties leave Bethlemi hut?",
    "How long does the 400 lumen headlamp last?",
  ],
  ka: [
    "როდის არის მყინვარწვერზე ასვლის სეზონი?",
    "რა მჭირდება ცივი ღამისთვის ბეთლემის ქოხში?",
    "საშიშია მყინვარი ბეთლემის ქოხის ქვემოთ?",
    "სად ცვივა ქვები მყინვარწვერის გზაზე?",
    "რამდენად ცივა მყინვარწვერის მწვერვალზე?",
    "რამდენად ციცაბოა ყინული მყინვარწვერის მწვერვალთან?",
    "როდის გადიან მწვერვალზე ამსვლელები ბეთლემის ქოხიდან?",
    "რამდენ ხანს ძლებს 400-ლუმენიანი შუბლის ფანარი?",
    "რა ვქნათ, თუ მაღლა ვინმეს თავი ასტკივდა?",
    "რამდენი დღე მჭირდება ბეთლემის ქოხამდე?",
  ],
};

export interface Replay {
  // How many have played; the next is this one, round the list.
  readonly played: number;
  // On the page's clock.
  readonly due: number;
}

export const startReplay = (now: number): Replay => ({ played: 0, due: now + FIRST_AFTER });

export const stirred = (replay: Replay, now: number): Replay => ({
  ...replay,
  due: Math.max(replay.due, now + AFTER_VISITOR),
});

// The question to play now, if it is time: none while a card is open.
export function dueQuestion(replay: Replay, now: number, isCardOpen: boolean, lang: Lang): string | undefined {
  if (isCardOpen || now < replay.due) {
    return;
  }
  const list = REPLAYED[lang];
  return list[replay.played % list.length];
}

export const playedOne = (replay: Replay, now: number): Replay => ({ played: replay.played + 1, due: now + EVERY });
