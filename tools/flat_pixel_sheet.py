#!/usr/bin/env python3
"""Flatten a nano-banana parts sheet into true chunky pixel art.

Nano Banana always paints soft shading (tens of thousands of colors), so this
recovers the native pixel grid: segment the sheet's blobs, downsample every
blob by one common factor with an area average, map all blobs through ONE
shared flat palette, and threshold alpha to binary transparency.

Usage: python3 tools/flat_pixel_sheet.py <sheet.png> <out-prefix> [assembled-height]
Default assembled height: 96 px (the other pets assemble around 80 px; the
bird is deliberately a bit bigger).
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

# The character's flat colors, curated by hand: an auto-quantized palette
# collapses to yellows and eats the eyes, cream belly and orange breast.
# (dark outline, eye black, sparkle white, cream, three yellows, breast
# orange, deep orange, feet orange, two browns)
PALETTE = np.array([
    (0x4b, 0x29, 0x26),
    (0x1a, 0x10, 0x12),
    (0xff, 0xff, 0xff),
    (0xf9, 0xe8, 0xba),
    (0xf0, 0xc4, 0x6e),
    (0xf2, 0xbb, 0x52),
    (0xdd, 0xa6, 0x56),
    (0xf1, 0x8b, 0x50),
    (0xe7, 0x91, 0x4b),
    (0xd1, 0x7c, 0x41),
    (0xad, 0x71, 0x41),
    (0x80, 0x4a, 0x33),
], dtype=np.int16)


def components(mask: np.ndarray, min_area: int = 300):
    """8-connected components of a boolean mask; returns list of (bbox, area)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y in range(h):
        row = np.flatnonzero(mask[y] & ~seen[y])
        for x in row:
            if seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            xs, ys, area = [], [], 0
            while q:
                cy, cx = q.popleft()
                xs.append(cx)
                ys.append(cy)
                area += 1
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
            if area >= min_area:
                out.append(((min(xs), min(ys), max(xs) + 1, max(ys) + 1), area))
    return out


def main() -> None:
    src, prefix = Path(sys.argv[1]), Path(sys.argv[2])
    target_h = int(sys.argv[3]) if len(sys.argv) > 3 else 96

    im = Image.open(src).convert("RGBA")
    a = np.asarray(im)
    mask = a[:, :, 3] >= 128
    comps = components(mask)
    comps.sort(key=lambda c: -c[1])
    print(f"{len(comps)} blobs:")
    for i, (bb, area) in enumerate(comps):
        print(f"  [{i}] bbox={bb} area={area}")

    # The assembled reference is the rightmost large blob.
    right = max(comps, key=lambda c: c[0][0])
    assembled_h = right[0][3] - right[0][1]
    s = target_h / assembled_h
    print(f"assembled blob height {assembled_h}px -> scale {s:.4f} (target {target_h}px)")

    # Downsample every blob by the common factor.
    parts = []
    for bb, _ in comps:
        x0, y0, x1, y1 = bb
        crop = im.crop(bb)
        w = max(1, round(crop.width * s))
        h = max(1, round(crop.height * s))
        small = crop.resize((w, h), Image.BOX)
        parts.append((bb, small))
        print(f"  blob at {bb}: {crop.width}x{crop.height} -> {w}x{h}")

    # Map every blob through the shared curated palette, binary alpha.
    palette = PALETTE
    print(f"curated palette ({len(palette)} colors)")

    # Map every blob through the shared palette, binary alpha.
    flats = []
    for bb, p in parts:
        arr = np.asarray(p).astype(np.int32)
        rgb, alpha = arr[:, :, :3], arr[:, :, 3]
        d = ((rgb[:, :, None, :] - palette[None, None, :, :]) ** 2).sum(axis=3)
        idx = d.argmin(axis=2)
        flat_rgb = palette[idx].astype(np.uint8)
        flat = np.dstack([flat_rgb, (alpha >= 128).astype(np.uint8) * 255])
        flats.append((bb, Image.fromarray(flat, "RGBA")))

    # Recompose the sheet at native size (blobs keep their relative layout,
    # scaled by s), plus a 3x nearest-neighbour preview.
    W = max(round((bb[2]) * s) for bb, _ in flats) + 8
    H = max(round((bb[3]) * s) for bb, _ in flats) + 8
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for bb, f in flats:
        sheet.paste(f, (round(bb[0] * s), round(bb[1] * s)), f)
    sheet.save(str(prefix) + "-native.png")
    sheet.resize((W * 3, H * 3), Image.NEAREST).save(str(prefix) + "-preview3x.png")
    print(f"wrote {prefix}-native.png ({W}x{H}) and {prefix}-preview3x.png")


if __name__ == "__main__":
    main()
