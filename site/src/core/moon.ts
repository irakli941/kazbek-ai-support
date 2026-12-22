// The moon's phase at a given moment, worked out from the time alone, so the page asks no service.
// The formulas are the short ones in Jean Meeus, "Astronomical Algorithms", chapters 25 and 47:
// good to about a third of a degree, and one degree of the moon's way round takes it two hours.

const RADIANS = Math.PI / 180;
const DAY = 86_400_000;
// Noon on 1 January 2000, which the formulas count days from.
const EPOCH = Date.UTC(2000, 0, 1, 12);

function sine(degrees: number): number {
  return Math.sin(degrees * RADIANS);
}

// How far the moon has moved round from the sun, in radians: 0 is new, half a turn is full.
export function moonPhase(at: Date): number {
  const days = (at.getTime() - EPOCH) / DAY;
  const sunMean = 357.529 + 0.985_600_28 * days;
  const sun = 280.459 + 0.985_647_36 * days + 1.915 * sine(sunMean) + 0.02 * sine(2 * sunMean);
  const moonMean = 134.963 + 13.064_993 * days;
  const apart = 297.85 + 12.190_749 * days;
  const latitude = 93.272 + 13.229_35 * days;
  const moon =
    218.316 +
    13.176_396 * days +
    6.289 * sine(moonMean) +
    1.274 * sine(2 * apart - moonMean) +
    0.658 * sine(2 * apart) +
    0.214 * sine(2 * moonMean) -
    0.186 * sine(sunMean) -
    0.114 * sine(2 * latitude);
  const ahead = (((moon - sun) % 360) + 360) % 360;
  return ahead * RADIANS;
}

// The share of the moon's face that is lit, 0 to 1.
export function moonLit(phase: number): number {
  return (1 - Math.cos(phase)) / 2;
}
