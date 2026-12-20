#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The bird's pixel-art rig: assets/purplemonkey/rig/bird/ from the nano banana sheet.

  tools/make_rig_bird_pixel.py

Replaces the ellipse stand-in (tools/make_rig_bird_placeholder.py, which still
regenerates it). Pipeline, all deterministic:

1. Segment parts-source-pixel-v2.png (nano banana, identity ref
   concept/bird-friend-midnight.png, style ref concept/bird-pixel-80px.png)
   into its 8 blobs: 7 parts + the assembled reference.
2. Downsample every blob by ONE common factor (the assembled chick -> 96 px
   tall), map through the curated 12-colour flat palette (nano always paints
   soft shading; the flat map is what makes it read as pixel art), binary alpha.
3. Keep each part's largest 8-connected component (drops a detached fragment
   on the body and two specks).
4. Bake arm_r 95 deg clockwise about its stump: nano drew that wing pointing
   up-right; rotated, it hangs down like arm_l.
5. Crop each part to its opaque bbox and write the parts + rig.json.

Pivots were measured on grid renders of the parts and iterated with a
paper-doll compositor against the firmware's transform semantics
(clockwise degrees relative to the parent, a child's pivot pinned at the
parent's `at`). The chick faces viewer-right: the big arm_l wing at the back
left reads as its tail, the small tail part hides behind it and shows when
the wing swings. idle/play/dance carried over from the stand-in.
"""
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/purplemonkey/rig/bird/parts-source-pixel-v2.png"
OUT = ROOT / "assets/purplemonkey/rig/bird"
TARGET_ASSEMBLED_H = 96
ARM_R_ROT_CW = 95.0

# the character's flat colours (an auto-quantized palette collapses to yellows
# and eats the eyes, cream belly and orange breast)
PALETTE = np.array([
    (0x4b, 0x29, 0x26), (0x1a, 0x10, 0x12), (0xff, 0xff, 0xff), (0xf9, 0xe8, 0xba),
    (0xf0, 0xc4, 0x6e), (0xf2, 0xbb, 0x52), (0xdd, 0xa6, 0x56), (0xf1, 0x8b, 0x50),
    (0xe7, 0x91, 0x4b), (0xd1, 0x7c, 0x41), (0xad, 0x71, 0x41), (0x80, 0x4a, 0x33),
], dtype=np.int32)

# expected blob centres in the sheet, named by role (viewer's left/right)
EXPECTED = {
    "assembled": (1039, 394), "body": (415, 407), "head": (242, 170),
    "arm_l": (157, 414), "arm_r": (672, 351), "tail": (654, 585),
    "leg_l": (375, 651), "leg_r": (507, 640),
}

# pivots in each part's own pixels (measured on grid renders; arm_r and the
# tail's are post-bake), and where each child's pivot pins into the body
RIG = {
    "note": "the bird's pixel-art rig: tools/make_rig_bird_pixel.py from parts-source-pixel-v2.png (nano banana + flat post-process). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 22,
    "parts": [
        {"name": "body", "file": "body.png", "pivot": [32, 50], "parent": None, "at": None},
        {"name": "tail", "file": "tail.png", "pivot": [17, 17], "parent": "body", "at": [14, 50]},
        {"name": "leg_l", "file": "leg_l.png", "pivot": [7, 5], "parent": "body", "at": [22, 52]},
        {"name": "leg_r", "file": "leg_r.png", "pivot": [5, 5], "parent": "body", "at": [44, 52]},
        {"name": "arm_l", "file": "arm_l.png", "pivot": [32, 5], "parent": "body", "at": [8, 24]},
        {"name": "head", "file": "head.png", "pivot": [27, 45], "parent": "body", "at": [36, 10]},
        {"name": "arm_r", "file": "arm_r.png", "pivot": [11, 5], "parent": "body", "at": [58, 16]},
    ],
    "order": ["tail", "leg_l", "leg_r", "arm_l", "body", "head", "arm_r"],
    "anims": {
        "idle": [
            {"ms": 1200, "root": [0, 0], "a": {"head": -3, "arm_l": 4, "arm_r": -4, "tail": -6}},
            {"ms": 1200, "root": [0, 2], "a": {"head": 3, "arm_l": 8, "arm_r": -8, "tail": 6}},
            {"ms": 300, "root": [0, 0], "a": {"head": 8, "arm_l": 30, "arm_r": -30}},
            {"ms": 250, "root": [0, 0], "a": {"head": 8, "arm_l": -10, "arm_r": 10}},
            {"ms": 250, "root": [0, 0], "a": {"head": 6, "arm_l": 35, "arm_r": -35}},
            {"ms": 400, "root": [0, 0], "a": {"head": 0, "arm_l": 4, "arm_r": -4}},
        ],
        "play": [
            {"ms": 150, "root": [0, 4], "a": {"body": -4, "head": 5, "arm_l": 55, "arm_r": -20, "leg_l": 6, "leg_r": -3, "tail": 16}},
            {"ms": 150, "root": [0, -4], "a": {"body": 0, "head": -3, "arm_l": 15, "arm_r": -60, "leg_l": 0, "leg_r": 0, "tail": -8}},
            {"ms": 150, "root": [0, 4], "a": {"body": 4, "head": -5, "arm_l": 20, "arm_r": -55, "leg_l": 3, "leg_r": -6, "tail": -16}},
            {"ms": 150, "root": [0, -4], "a": {"body": 0, "head": 3, "arm_l": 60, "arm_r": -15, "leg_l": 0, "leg_r": 0, "tail": 8}},
        ],
        "dance": [
            {"ms": 140, "root": [-6, 0], "a": {"body": -8, "head": -6, "arm_l": 120, "arm_r": -110, "leg_l": 18, "leg_r": -4, "tail": 24}},
            {"ms": 140, "root": [0, -10], "a": {"body": 0, "head": 0, "arm_l": 95, "arm_r": -95, "leg_l": -8, "leg_r": 8, "tail": 0}},
            {"ms": 140, "root": [6, 0], "a": {"body": 8, "head": 6, "arm_l": 110, "arm_r": -120, "leg_l": 4, "leg_r": -18, "tail": -24}},
            {"ms": 140, "root": [0, -10], "a": {"body": 0, "head": 0, "arm_l": 95, "arm_r": -95, "leg_l": -8, "leg_r": 8, "tail": 0}},
        ],
    },
}

# pre-bake pivots, used to carry the pivot through the arm_r rotation
PRE_BAKE_PIVOT = {"arm_r": (5, 18)}


def components(mask, min_area=300):
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    out = []
    for y in range(h):
        for x in np.flatnonzero(mask[y] & ~seen[y]):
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


def largest_component(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask, bool)
    best = None
    for y in range(h):
        for x in np.flatnonzero(mask[y] & ~seen[y]):
            if seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            pts = []
            while q:
                cy, cx = q.popleft()
                pts.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
            if best is None or len(pts) > len(best):
                best = pts
    out = np.zeros_like(mask)
    for cy, cx in best:
        out[cy, cx] = True
    return out


def main():
    im = Image.open(SRC).convert("RGBA")
    a = np.asarray(im)
    comps = components(a[:, :, 3] >= 128)
    assert len(comps) == 8, f"expected 8 blobs, got {len(comps)}"

    named = {}
    for bb, area in comps:
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        name = min(EXPECTED, key=lambda n: (EXPECTED[n][0] - cx) ** 2 + (EXPECTED[n][1] - cy) ** 2)
        assert name not in named, f"two blobs classified as {name}"
        named[name] = bb
    assert set(named) == set(EXPECTED), f"missing: {set(EXPECTED) - set(named)}"

    abb = named["assembled"]
    s = TARGET_ASSEMBLED_H / (abb[3] - abb[1])
    print(f"common scale {s:.4f} (assembled -> {TARGET_ASSEMBLED_H}px tall)")

    for name, bb in named.items():
        if name == "assembled":
            continue
        crop = im.crop(bb)
        w = max(1, round(crop.width * s))
        h = max(1, round(crop.height * s))
        small = crop.resize((w, h), Image.BOX)
        arr = np.asarray(small).astype(np.int32)
        rgb, alpha = arr[:, :, :3], arr[:, :, 3]
        d = ((rgb[:, :, None, :] - PALETTE[None, None, :, :]) ** 2).sum(axis=3)
        flat = np.dstack([PALETTE[d.argmin(axis=2)].astype(np.uint8),
                          (alpha >= 128).astype(np.uint8) * 255])
        part = Image.fromarray(flat, "RGBA")

        # keep the largest component only
        pa = np.asarray(part).copy()
        pa[:, :, 3] = np.where(largest_component(pa[:, :, 3] >= 128), 255, 0)
        part = Image.fromarray(pa, "RGBA")

        pivot = None
        if name == "arm_r":
            pad = 60
            canvas = Image.new("RGBA", (part.width + 2 * pad, part.height + 2 * pad), (0, 0, 0, 0))
            canvas.paste(part, (pad, pad), part)
            px, py = PRE_BAKE_PIVOT["arm_r"]
            pivot = (pad + px, pad + py)
            part = canvas.rotate(-ARM_R_ROT_CW, center=pivot, resample=Image.NEAREST)

        bb2 = part.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()
        part = part.crop(bb2)
        part.save(OUT / f"{name}.png")
        print(f"{name}: {part.width}x{part.height}")

    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"wrote {OUT}/rig.json")


if __name__ == "__main__":
    main()
