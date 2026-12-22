// Soft noise that repeats without a seam, for the mist. Three layers in one picture: broad swells
// in red, mid-sized ones in green, fine ones in blue.

function mulberry(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d_2b_79_f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4_294_967_296;
  };
}

function fade(t: number): number {
  return t * t * t * (t * (t * 6 - 15) + 10);
}

// Gradient noise on a grid of `period` cells that wraps round, so the picture tiles.
function wrappedNoise(period: number, random: () => number): (x: number, y: number) => number {
  const angles = new Float32Array(period * period);
  for (let i = 0; i < angles.length; i++) {
    angles[i] = random() * Math.PI * 2;
  }
  const dot = (cellX: number, cellY: number, dx: number, dy: number): number => {
    const angle = angles[(cellY % period) * period + (cellX % period)] ?? 0;
    return Math.cos(angle) * dx + Math.sin(angle) * dy;
  };
  return (x, y) => {
    const x0 = Math.floor(x);
    const y0 = Math.floor(y);
    const fx = x - x0;
    const fy = y - y0;
    const u = fade(fx);
    const v = fade(fy);
    const top = dot(x0, y0, fx, fy) * (1 - u) + dot(x0 + 1, y0, fx - 1, fy) * u;
    const bottom = dot(x0, y0 + 1, fx, fy - 1) * (1 - u) + dot(x0 + 1, y0 + 1, fx - 1, fy - 1) * u;
    return top * (1 - v) + bottom * v;
  };
}

function layered(size: number, period: number, octaves: number, random: () => number): Float32Array {
  const out = new Float32Array(size * size);
  let amplitude = 1;
  let total = 0;
  for (let octave = 0; octave < octaves; octave++) {
    const cells = period * 2 ** octave;
    const noise = wrappedNoise(cells, random);
    const scale = cells / size;
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        out[y * size + x] = (out[y * size + x] ?? 0) + noise(x * scale, y * scale) * amplitude;
      }
    }
    total += amplitude;
    amplitude *= 0.5;
  }
  // Gradient noise stays within about 0.7 of its amplitude; this spreads it over 0 to 1.
  for (let i = 0; i < out.length; i++) {
    out[i] = Math.min(1, Math.max(0, 0.5 + ((out[i] ?? 0) / total) * 0.9));
  }
  return out;
}

export function mistNoise(size: number, seed = 5054): Uint8Array {
  const random = mulberry(seed);
  const layers = [layered(size, 3, 4, random), layered(size, 7, 4, random), layered(size, 17, 3, random)];
  const pixels = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    for (let channel = 0; channel < 3; channel++) {
      pixels[i * 4 + channel] = Math.round((layers[channel]?.[i] ?? 0) * 255);
    }
    pixels[i * 4 + 3] = 255;
  }
  return pixels;
}
