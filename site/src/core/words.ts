// The page's own words, in English and Georgian. The answer itself comes from the chatbot in the
// language of the question; these are only the words around it.

import type { Lang, ModelUse, Told } from "./answer";
import type { Failure } from "./visit";

export interface Words {
  readonly stage: string;
  readonly fieldLabel: string;
  readonly placeholder: string;
  readonly send: string;
  readonly waiting: string;
  readonly tooLong: string;
  readonly why: string;
  readonly close: string;
  readonly searched: (query: string, how: Told["how"]) => string;
  readonly leaveOut: string;
  readonly without: (title: string) => string;
  readonly gone: string;
  readonly refused: (limit: number) => string;
  readonly failure: (failure: Failure) => string;
  // Under an answer: how many pages it stands on, how long it took, what it cost.
  readonly cost: (pages: number, told: Told) => string;
  readonly model: (use: ModelUse) => string;
  readonly retry: string;
  // The title in two lines, and what to do.
  readonly title: readonly [string, string];
  readonly under: string;
  // The same, while the answers are the saved ones and nothing can be typed.
  readonly underSaved: string;
  // The stops' answers are the saved ones, and a typed question is answered live.
  readonly underTyping: string;
  // And so is the refund.
  readonly underRefund: string;
  readonly stops: string;
  // Marks a question the page played by itself.
  readonly replay: string;
  // Today on the live demo. The dot beside "answered" is what other visitors' lights look like.
  readonly live: {
    readonly row: string;
    readonly answered: string;
    readonly refunds: string;
    readonly stopped: string;
    readonly spent: string;
  };
  // At a stop: the button on to the one above it.
  readonly onTo: (name: string) => string;
  readonly backTo: (name: string) => string;
}

const MINUTE = 60;

// A question costs hundredths of a cent, so two decimals would say $0.00. A model on one's own
// computer costs nothing.
function dollars(amount: number): string {
  return amount === 0 ? "$0" : `$${amount.toFixed(5)}`;
}

// The live chat's daily cap can leave most of a day to wait, which reads better in hours.
const HOUR = 60 * MINUTE;
const IN_HOURS_FROM = 90 * MINUTE;

function wait(seconds: number): { readonly count: number; readonly unit: "minute" | "hour" } {
  if (seconds >= IN_HOURS_FROM) {
    return { count: Math.ceil(seconds / HOUR), unit: "hour" };
  }
  return { count: Math.max(1, Math.ceil(seconds / MINUTE)), unit: "minute" };
}

const EN: Words = {
  stage: "Mount Kazbek in 3D.",
  fieldLabel: "Your question",
  placeholder: "Type your own question",
  send: "Ask",
  waiting: "Looking through the shop's pages",
  tooLong: "A question can be 500 characters at most.",
  why: "Why this answer",
  close: "Close the answer",
  searched: (query, how) => {
    const ways = {
      typed: "as you typed it",
      georgian: "read as Georgian typed in Latin letters",
      reworded: "reworded for the search",
    };
    return `Searched for "${query}", ${ways[how]}.`;
  },
  leaveOut: "Ask again without it",
  without: (title) => `Without "${title}"`,
  gone: "Without it, this passage is no longer among the five found, so there is nothing to compare.",
  refused: (limit) => `The best page scored under ${limit}, so no model was asked.`,
  failure: (failure) => {
    switch (failure.kind) {
      case "limit": {
        const left = wait(failure.seconds);
        return `The demo's free limit is used up. It opens again in ${left.count} ${left.unit}${left.count === 1 ? "" : "s"}.`;
      }
      case "no-model":
        return "No model answered just now.";
      case "unreachable":
        return "The page can't reach the chatbot.";
      case "late":
        return "No reply came within a minute.";
      case "broken":
        return `The chatbot's reply couldn't be read. ${failure.why}`;
      default:
        return failure satisfies never;
    }
  },
  cost: (pages, told) => {
    const from = `${pages} ${pages === 1 ? "page" : "pages"}`;
    const took = `${told.seconds.toFixed(1)} s`;
    const price = told.model?.dollars;
    return price === undefined ? `${from}, ${took}` : `${from}, ${took}, ${dollars(price)}`;
  },
  model: (use) => {
    const price = use.dollars === undefined ? "no list price" : `list price ${dollars(use.dollars)}`;
    return `${use.name}, ${use.seconds.toFixed(1)} s, ${use.tokensRead} tokens read, ${use.tokensWritten} written, ${price}`;
  },
  retry: "Try again",
  title: ["AI support assistant", "for an outdoor shop"],
  under:
    "Climb to the summit in three stops. At each one, press a customer's question to see the AI answer it, or type your own in English or Georgian. The shop is made up, the AI is real.",
  underSaved:
    "Climb to the summit in three stops. At each one, press a customer's question to see how the AI answered it. These are real answers, saved on 22 Dec 2026; asking your own comes soon. The shop is made up.",
  underTyping:
    "Climb to the summit in three stops. At each one, press a customer's question to see how the AI answered it on 22 Dec 2026, or type your own in English or Georgian and the AI answers now. The shop is made up, the AI is real.",
  underRefund:
    "Climb to the summit in three stops. At each one, press a customer's question to see how the AI answered it on 22 Dec 2026. The refund at Alpine and your own questions, in English or Georgian, are answered live. The shop is made up, the AI is real.",
  stops: "Stops on the way to the summit",
  replay: "Replay",
  live: {
    row: "Today on the demo",
    answered: "answered today",
    refunds: "refunds approved",
    stopped: "stopped by the checks",
    spent: "spent on AI",
  },
  onTo: (name) => `Go on to ${name}`,
  backTo: (name) => `Back to ${name}`,
};

const KA: Words = {
  stage: "მყინვარწვერი 3D-ში.",
  fieldLabel: "თქვენი კითხვა",
  placeholder: "დაწერეთ თქვენი კითხვა",
  send: "კითხვა",
  waiting: "ვეძებ მაღაზიის გვერდებში",
  tooLong: "კითხვა 500 სიმბოლოზე გრძელი ვერ იქნება.",
  why: "რატომ ეს პასუხი",
  close: "პასუხის დახურვა",
  searched: (query, how) => {
    const ways = {
      typed: "როგორც აკრიფეთ",
      georgian: "წაკითხულია როგორც ლათინური ასოებით აკრეფილი ქართული",
      reworded: "ძებნისთვის სხვა სიტყვებით",
    };
    return `მოიძებნა „${query}“, ${ways[how]}.`;
  },
  leaveOut: "იკითხეთ მის გარეშე",
  without: (title) => `ამის გარეშე: „${title}“`,
  gone: "მის გარეშე ეს მონაკვეთი ნაპოვნ ხუთეულში აღარ არის, ამიტომ შესადარებელი არაფერია.",
  refused: (limit) => `საუკეთესო გვერდის ქულა ${limit}-ზე ნაკლებია, ამიტომ მოდელს არ ვკითხეთ.`,
  failure: (failure) => {
    switch (failure.kind) {
      case "limit": {
        const left = wait(failure.seconds);
        return `დემოს უფასო ლიმიტი ამოიწურა. ისევ გაიხსნება ${left.count} ${left.unit === "hour" ? "საათში" : "წუთში"}.`;
      }
      case "no-model":
        return "ამჯერად არც ერთმა მოდელმა არ უპასუხა.";
      case "unreachable":
        return "გვერდი ჩატბოტს ვერ უკავშირდება.";
      case "late":
        return "ერთ წუთში პასუხი არ მოვიდა.";
      case "broken":
        return `ჩატბოტის პასუხი ვერ წავიკითხეთ. ${failure.why}`;
      default:
        return failure satisfies never;
    }
  },
  cost: (pages, told) => {
    const from = `${pages} გვერდი`;
    const took = `${told.seconds.toFixed(1)} წმ`;
    const price = told.model?.dollars;
    return price === undefined ? `${from}, ${took}` : `${from}, ${took}, ${dollars(price)}`;
  },
  model: (use) => {
    const price = use.dollars === undefined ? "საკატალოგო ფასი არ აქვს" : `საკატალოგო ფასი ${dollars(use.dollars)}`;
    return `${use.name}, ${use.seconds.toFixed(1)} წმ, წაკითხული ${use.tokensRead} ტოკენი, დაწერილი ${use.tokensWritten}, ${price}`;
  },
  retry: "სცადეთ ხელახლა",
  title: ["AI ასისტენტი", "სამთო მაღაზიისთვის"],
  under:
    "ადით მწვერვალზე სამი გაჩერებით. თითოეულზე დააჭირეთ მყიდველის კითხვას და ნახეთ, რას უპასუხებს AI, ან დაწერეთ თქვენი, ქართულად თუ ინგლისურად. მაღაზია გამოგონილია, AI კი ნამდვილი.",
  underSaved:
    "ადით მწვერვალზე სამი გაჩერებით. თითოეულზე დააჭირეთ მყიდველის კითხვას და ნახეთ, როგორ უპასუხა AI-მ. პასუხები ნამდვილია, შენახული 2026 წლის 22 დეკემბერს; საკუთარი კითხვის დასმა მალე იქნება. მაღაზია გამოგონილია.",
  underTyping:
    "ადით მწვერვალზე სამი გაჩერებით. თითოეულზე დააჭირეთ მყიდველის კითხვას და ნახეთ, როგორ უპასუხა AI-მ 2026 წლის 22 დეკემბერს, ან დაწერეთ თქვენი, ქართულად თუ ინგლისურად, და AI ახლავე გიპასუხებთ. მაღაზია გამოგონილია, AI კი ნამდვილი.",
  underRefund:
    "ადით მწვერვალზე სამი გაჩერებით. თითოეულზე დააჭირეთ მყიდველის კითხვას და ნახეთ, როგორ უპასუხა AI-მ 2026 წლის 22 დეკემბერს. ალპურზე თანხის დაბრუნებას და თქვენს კითხვებს, ქართულად თუ ინგლისურად, AI ახლავე უპასუხებს. მაღაზია გამოგონილია, AI კი ნამდვილი.",
  stops: "გაჩერებები მწვერვალის გზაზე",
  replay: "ჩანაწერი",
  live: {
    row: "დღეს დემოზე",
    answered: "პასუხი დღეს",
    refunds: "დაბრუნებული თანხა",
    stopped: "შეაჩერა შემოწმებამ",
    spent: "AI-ს ხარჯი",
  },
  onTo: (name) => `შემდეგი: ${name}`,
  backTo: (name) => `უკან: ${name}`,
};

export const WORDS: Readonly<Record<Lang, Words>> = { en: EN, ka: KA };
