// What stands on the mountain: the route, the stops and typed questions with their names and
// lights, and the pointer's lamp. It says which of them was pressed.

import type { Lang } from "../core/answer";
import { type CameraPlace, cameraAt } from "../core/camera";
import type { Form } from "../core/lights";
import type { Triple } from "../core/look";
import { type Pane, pressed } from "../core/pick";
import type { Relief } from "../core/relief";
import type { Way } from "../core/route";
import type { Sign } from "../core/signs";
import type { StopId } from "../core/stops";
import type { Descent } from "./descent";
import type { Mountain } from "./mountain";
import { createPointer } from "./pointer";
import { onPress } from "./press";
import type { Showing } from "./showing";
import { type Following, Signs } from "./signs";

export interface MountainParts {
  readonly descent: Descent;
  readonly stage: HTMLElement;
  // The test results, which lie over the mountain. The pointer's lamp shines through them.
  readonly results: HTMLElement;
  readonly mountain: Mountain;
  readonly relief: Relief;
  readonly showing: Showing;
}

export type Lit = Sign & { readonly form: Form };

// Seconds for the walked part of the route to cover about two thirds of the way to a stop.
const WALK_SETTLES = 0.8;

export class OnMountain {
  readonly places: Readonly<Record<StopId, Triple>>;
  readonly element: HTMLElement;
  readonly #parts: MountainParts;
  readonly #way: Way;
  readonly #signs: Signs;
  readonly #pointer;
  // When each light came, on the page's clock.
  readonly #born = new Map<string, number>();
  #lit: readonly Lit[] = [];
  // Other visitors' questions: lights with no sign, which can't be pressed.
  #others: readonly Triple[] = [];
  // How much of the route is drawn as walked.
  #walked = 0;

  constructor(parts: MountainParts, way: Way, pick: (sign: Sign) => void, page: HTMLElement) {
    const { trail, alpine, summit } = way.stops;
    this.#parts = parts;
    this.#way = way;
    this.places = { trail: trail.position, alpine: alpine.position, summit: summit.position };
    this.#signs = new Signs(parts.relief, pick, page);
    this.element = this.#signs.element;
    this.#pointer = createPointer([parts.stage, parts.results], parts.mountain, parts.relief);
    parts.mountain.showRoute(way);
    this.#listen(pick);
  }

  readonly nameOf = (key: string): HTMLElement | undefined => this.#signs.of(key);

  readonly write = (lit: readonly Lit[], lang: Lang, name: string, replayWord: string): void => {
    this.#lit = lit;
    this.#signs.write(lit, lang, name, replayWord);
    this.#light();
  };

  readonly showOthers = (others: readonly Triple[]): void => {
    this.#others = others;
    this.#light();
  };

  readonly #light = (): void => {
    const now = this.#parts.showing.seconds;
    // A light pulses when it comes and again when its state changes.
    const bornAt = (life: string): number => {
      const at = this.#born.get(life) ?? now;
      this.#born.set(life, at);
      return at;
    };
    const others = this.#others.map((position) => ({
      position,
      form: "other" as const,
      chosen: false,
      bornAt: bornAt(`other ${position.join()}`),
    }));
    const lit = this.#lit.map(({ key, position, form, chosen }) => ({
      position,
      form,
      chosen,
      bornAt: bornAt(`${key} ${form}`),
    }));
    // Older first: when there are too many, the visitor's own stay.
    this.#parts.mountain.showLights([...others, ...lit]);
  };

  // Once a frame, after the view has moved. The route is walked up to the highest stop reached.
  readonly frame = (reached: StopId | undefined, following: Following): void => {
    const { step, calm } = following;
    const { camera, pane } = this.#view();
    this.#signs.follow(camera, pane, following);
    this.#pointer.frame(camera, pane, this.#parts.showing.seconds);
    const goal = reached ? this.#way.stops[reached].along : 0;
    this.#walked += (goal - this.#walked) * (calm ? 1 : 1 - Math.exp(-step / WALK_SETTLES));
    this.#parts.mountain.reach(this.#walked);
  };

  readonly #listen = (pick: (sign: Sign) => void): void => {
    const { stage } = this.#parts;
    onPress(stage, (event) => {
      const sign = this.#signAt(event);
      if (sign) {
        pick(sign);
      }
    });
    stage.addEventListener("pointermove", (event) => {
      const sign = this.#signAt(event);
      stage.classList.toggle("over-light", sign !== undefined);
      this.#signs.point(sign?.key);
    });
  };

  readonly #view = (): { camera: CameraPlace; pane: Pane } => {
    const { mountain, showing } = this.#parts;
    const pane = mountain.pane();
    return { pane, camera: cameraAt(showing.orbit, pane.width / pane.height, showing.frame) };
  };

  readonly #signAt = ({ clientX: x, clientY: y }: MouseEvent): Sign | undefined => {
    // On the way down the lights still shine, but their names and the card are gone.
    if (this.#parts.descent.place !== "mountain") {
      return;
    }
    const { camera, pane } = this.#view();
    const places = this.#lit.map(({ position }) => position);
    const at = pressed(this.#parts.relief, camera, places, { x, y, pane });
    return at === undefined ? undefined : this.#lit[at];
  };
}
