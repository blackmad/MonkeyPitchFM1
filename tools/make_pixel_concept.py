#!/usr/bin/env python3
"""Downsample the bird concept art into chunky pixel-art stills.

Segments the chick from the flat midnight background, downsamples with an
area average, quantizes to a small palette, and writes a comparison sheet
(nearest-neighbour enlarged for viewing) plus the native-size PNGs.

Usage: python3 tools/make_pixel_concept.py [heights...]
Default heights: 48 64 80 (pixels tall on the 240x240 screen).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/purplemonkey/concept/bird-friend-midnight.png"
OUT = ROOT / "assets/purplemonkey/concept"

# Crop around the chick (excludes the music notes and most of the grass).
CROP = (170, 190, 830, 880)


def segment(im: Image.Image) -> Image.Image:
    """RGBA cutout: pixels close to the modal background colour become clear."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    # Modal colour = the flat backdrop.
    flat = a.reshape(-1, 3)
    colors, counts = np.unique(flat, axis=0, return_counts=True)
    bg = colors[counts.argmax()]
    dist = np.abs(a - bg).sum(axis=2)
    mask = dist > 90  # tuned: backdrop is flat, the chick is warm/bright
    # Drop the thin grass strokes at the very bottom: keep the largest
    # vertical run per column so stray strokes below the feet go away.
    rgba = np.dstack([a, mask.astype(np.uint8) * 255]).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def pixelate(im: Image.Image, height: int, colors: int = 20) -> Image.Image:
    w = max(1, round(im.width * height / im.height))
    small = im.resize((w, height), Image.BOX)
    # Quantize on the composited RGB, then restore binary alpha.
    alpha = np.asarray(small.getchannel("A")) >= 128
    rgb = small.convert("RGB").quantize(colors=colors, method=Image.MEDIANCUT)
    rgb = rgb.convert("RGB")
    out = np.dstack([np.asarray(rgb), alpha.astype(np.uint8) * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def main() -> None:
    heights = [int(x) for x in sys.argv[1:]] or [48, 64, 80]
    im = Image.open(SRC)
    chick = segment(im.crop(CROP))
    print(f"segmented chick: {chick.width}x{chick.height}")

    natives, previews = [], []
    for h in heights:
        p = pixelate(chick, h)
        natives.append(p)
        n = OUT / f"bird-pixel-{h}px.png"
        p.save(n)
        print(f"wrote {n.name}: {p.width}x{p.height}")
        previews.append(p.resize((p.width * 4, p.height * 4), Image.NEAREST))

    pad, label = 16, 24
    W = sum(p.width for p in previews) + pad * (len(previews) + 1)
    H = max(p.height for p in previews) + pad * 2 + label
    sheet = Image.new("RGB", (W, H), (26, 26, 46))
    d = ImageDraw.Draw(sheet)
    x = pad
    for hgt, p in zip(heights, previews):
        sheet.paste(p, (x, pad + label), p)
        d.text((x, pad // 2), f"{hgt}px tall", fill=(240, 240, 240))
        x += p.width + pad
    sheet_path = OUT / "bird-pixel-sizes.png"
    sheet.save(sheet_path)
    print(f"wrote {sheet_path.name}: {sheet.width}x{sheet.height}")


if __name__ == "__main__":
    main()
