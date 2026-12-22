"""How the terrain's numbers are stored: rounded to the bits that can be seen, each as the
difference from its neighbours, then zipped. site/src/core/packing.ts reads it back.

A grid's differences are stored as all low bytes, then all high bytes, because the high ones are
nearly all zero and zip to almost nothing that way.
"""

from __future__ import annotations

import gzip

import numpy as np

U16 = 65535

type Whole = np.ndarray[tuple[int, int], np.dtype[np.uint16]]


def packed(grids: list[tuple[Whole, int]]) -> bytes:
    """Each grid with the number of bits it keeps."""
    planes = []
    for grid, bits in grids:
        kept = np.round(grid / U16 * ((1 << bits) - 1)).astype(np.int32)
        steps = np.diff(np.diff(kept, axis=0, prepend=0), axis=1, prepend=0)
        folded = np.where(steps < 0, -2 * steps - 1, 2 * steps).astype("<u2")
        planes += [(folded & 255).astype(np.uint8), (folded >> 8).astype(np.uint8)]
    # No date in the file, so the same tiles always give the same bytes.
    return gzip.compress(b"".join(plane.tobytes() for plane in planes), 9, mtime=0)


def unpacked(data: bytes, size: int, bits: list[int]) -> list[Whole]:
    raw = np.frombuffer(gzip.decompress(data), np.uint8).reshape(len(bits), 2, size, size)
    grids = []
    for (low, high), kept in zip(raw, bits, strict=True):
        folded = low.astype(np.int32) + (high.astype(np.int32) << 8)
        steps = np.where(folded & 1, -(folded + 1) // 2, folded // 2)
        whole = steps.cumsum(axis=0).cumsum(axis=1)
        grids.append(np.round(whole / ((1 << kept) - 1) * U16).astype(np.uint16))
    return grids
