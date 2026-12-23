// The words around the talk with the order agent and its refund, in English and Georgian.

import type { Lang } from "./answer";
import type { Refund, Trouble } from "./desk";
import { WORDS } from "./words";

export interface DeskWords {
  readonly title: string;
  // Who the visitor is here.
  readonly about: string;
  readonly close: string;
  readonly refund: Readonly<Record<Refund["status"], string>>;
  readonly fieldLabel: string;
  readonly placeholder: string;
  readonly offers: readonly string[];
  readonly working: string;
  readonly stillWorking: string;
  readonly confirmTitle: string;
  readonly unasked: string;
  readonly confirm: string;
  readonly leave: string;
  readonly failed: string;
  readonly retry: string;
  readonly restart: string;
  readonly shop: string;
  readonly trouble: (trouble: Trouble) => string;
  readonly receipt: {
    readonly title: string;
    readonly role: string;
    readonly order: string;
    readonly why: string;
    readonly cause: Readonly<Record<Refund["why"], string>>;
    readonly back: string;
    readonly swipe: string;
    readonly approve: string;
    readonly decline: string;
    readonly demo: string;
  };
}

const EN: DeskWords = {
  title: "The order agent",
  about: "You are Nino, a made-up customer who ordered a backpack today.",
  close: "Close the order agent",
  refund: {
    waiting: "refund to approve",
    paid: "refunded",
    declined: "refund declined",
  },
  fieldLabel: "Your message about the order",
  placeholder: "Tell the order agent",
  offers: ["Where is my headlamp?", "My boots are too small. They're unused, I'll bring them to the shop."],
  working: "The order agent is on it",
  stillWorking: "Still on it. One answer can take half a minute.",
  confirmTitle: "Is this right?",
  unasked: "Nothing happens until you confirm. If you didn't ask for this, leave it as it is.",
  confirm: "Confirm",
  leave: "Leave it as it is",
  failed: "No model answered. Nothing you wrote is lost.",
  retry: "Try again",
  restart: "Start over",
  shop: "The shop",
  trouble: (trouble) => {
    switch (trouble.kind) {
      case "unreachable":
        return "The page can't reach the order agent. Nothing is lost.";
      case "ended":
        return "This visit has ended, and its orders with it.";
      case "limit":
        return WORDS.en.failure(trouble);
      case "broken":
        return `The order agent's reply couldn't be read. ${trouble.why}`;
      default:
        return trouble satisfies never;
    }
  },
  receipt: {
    title: "Refund to approve",
    role: "You are the shop now. The agent can only ask for this money. Only you can pay it.",
    order: "Order",
    why: "Why",
    cause: { cancelled: "Cancelled before it was sent", returned: "Sent back" },
    back: "To pay back",
    swipe: "Swipe to sign",
    approve: "Approve the refund",
    decline: "Decline",
    demo: "A demo. No money moves.",
  },
};

const KA: DeskWords = {
  title: "შეკვეთების აგენტი",
  about: "თქვენ ხართ ნინო, გამოგონილი მყიდველი, რომელმაც დღეს ზურგჩანთა შეუკვეთა.",
  close: "შეკვეთის დახურვა",
  refund: {
    waiting: "თანხა დადასტურებას ელოდება",
    paid: "თანხა დაბრუნდა",
    declined: "თანხაზე უარი ითქვა",
  },
  fieldLabel: "თქვენი შეტყობინება შეკვეთაზე",
  placeholder: "მისწერეთ შეკვეთების აგენტს",
  offers: ["სად არის ჩემი ფარანი?", "ფეხსაცმელი პატარაა. არ მიხმარია და მაღაზიაში მოვიტან."],
  working: "შეკვეთების აგენტი მუშაობს",
  stillWorking: "ისევ მუშაობს. ერთ პასუხს შეიძლება ნახევარი წუთი დასჭირდეს.",
  confirmTitle: "ყველაფერი სწორია?",
  unasked: "სანამ არ დაადასტურებთ, არაფერი შეიცვლება. თუ ეს არ გითხოვიათ, დატოვეთ, როგორც არის.",
  confirm: "დადასტურება",
  leave: "დარჩეს, როგორც არის",
  failed: "ვერცერთმა მოდელმა ვერ გიპასუხათ. დაწერილი არ დაკარგულა.",
  retry: "სცადეთ ხელახლა",
  restart: "თავიდან დაწყება",
  shop: "მაღაზია",
  trouble: (trouble) => {
    switch (trouble.kind) {
      case "unreachable":
        return "გვერდი შეკვეთების აგენტს ვერ უკავშირდება. არაფერი დაკარგულა.";
      case "ended":
        return "ეს ვიზიტი დასრულდა და მისი შეკვეთებიც.";
      case "limit":
        return WORDS.ka.failure(trouble);
      case "broken":
        return `აგენტის პასუხი ვერ წავიკითხეთ. ${trouble.why}`;
      default:
        return trouble satisfies never;
    }
  },
  receipt: {
    title: "დასადასტურებელი თანხა",
    role: "ახლა მაღაზია თქვენ ხართ. აგენტს მხოლოდ მოთხოვნა შეუძლია, გადახდა კი მხოლოდ თქვენ.",
    order: "შეკვეთა",
    why: "მიზეზი",
    cause: { cancelled: "გაუქმდა გაგზავნამდე", returned: "დაბრუნდა" },
    back: "დასაბრუნებელია",
    swipe: "გადაუსვით ხელმოსაწერად",
    approve: "თანხის დადასტურება",
    decline: "უარყოფა",
    demo: "ეს დემოა. ფული არსად მიდის.",
  },
};

export const DESK_WORDS: Readonly<Record<Lang, DeskWords>> = { en: EN, ka: KA };
