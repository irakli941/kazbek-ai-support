// The look, in one place. Distances are kilometres; angles are degrees.

export type Triple = readonly [number, number, number];

export const LOOK = {
  // Heights are drawn this many times taller than they are, as relief maps do.
  stretch: 1.5,
  sinkFrom: 0.7,
  meshEvery: 2,
  fieldOfView: 24,
  distance: 30,
  lookAtKm: 3.75,
  // A view lifted past this (the sine of its angle) steps back and looks lower, at the middle of
  // the massif instead of at its summit.
  raisedFrom: 0.1,
  stepBack: 0.9,
  lookLower: 3.2,
  mistTopKm: 2.55,
  mistDepthKm: 0.5,
  // The sun climbs from below the horizon to here when the page opens.
  sunFrom: -2.5,
  sunTo: 3.6,
  sunriseSeconds: 9,
  exposure: 1.0,
  // The most pixels drawn, in millions. A bigger window is drawn a little softer, not slower.
  mostPixels: 3.2,
  // Ranges east of the data: this high, this far away.
  farRidgeKm: 4.4,
  farRidgeAwayKm: 22,
  // Ground holds snow from this flatness (the upward part of its normal) and is all snow from that.
  snowHoldsFrom: 0.34,
  snowHoldsBy: 0.7,
  // Where the moon hangs: right of the summit in the first view, as a compass direction and a height
  // over the horizon. It is drawn three times as wide as it looks from Earth.
  moonTowards: 300,
  moonUp: 3.9,
  moonAcross: 1.55,
  // The contour lines on the slopes: how strong they are, and the light they add in the shade.
  contourStrength: 1,
  contourGlow: 0.05,
} as const;
