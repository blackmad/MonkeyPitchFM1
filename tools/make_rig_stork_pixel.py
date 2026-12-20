#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The stork's pixel-art rig: assets/purplemonkey/rig/stork/ from the nano banana sheet.

  tools/make_rig_stork_pixel.py

Replaces the ellipse stand-in (tools/make_rig_stork_placeholder.py, which still
regenerates it). Same deterministic pipeline as tools/make_rig_bird_pixel.py:

1. Segment parts-source-pixel-v1.png (nano banana, style ref the bird's
   flat-v2-native.png) into its 8 blobs: 7 parts + the assembled reference.
2. Downsample every blob by ONE common factor (the assembled stork -> 110 px
   tall), map through a curated 10-colour flat palette sampled from the sheet,
   binary alpha.
3. Keep each part's largest 8-connected component (drops the body's detached
   specks and a wing speck).
4. Crop each part to its opaque bbox and write the parts + rig.json.

Pivots were measured on grid renders and iterated with a paper-doll compositor
against the firmware's transform semantics. The stork faces viewer-right: the
back-left wing sweeps down-back like the assembled reference, the near wing
tucks at the body's right side, the small black tail hides behind the body and
shows when the wings swing. idle/play/dance carried over from the stand-in.
"""
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/purplemonkey/rig/stork/parts-source-pixel-v1.png"
OUT = ROOT / "assets/purplemonkey/rig/stork"
TARGET_ASSEMBLED_H = 110

# curated from the sheet's dominant colours (an auto-quantized palette keeps
# too many near-whites and greys)
PALETTE = np.array([
    (0xf3, 0xee, 0xe5),  # white
    (0xde, 0xdc, 0xd5),  # light grey
    (0xc1, 0xb4, 0xad),  # mid grey shade
    (0x42, 0x31, 0x35),  # warm dark grey
    (0x2c, 0x2a, 0x31),  # outline dark
    (0x15, 0x14, 0x1a),  # black (feathers, eye)
    (0xff, 0xff, 0xff),  # sparkle white
    (0xe7, 0x5e, 0x39),  # orange-red (beak, legs)
    (0xa8, 0x34, 0x29),  # dark orange-red shade
    (0x92, 0x2a, 0x26),  # deep red-brown
], dtype=np.int32)

# expected blob centres in the sheet, named by role (viewer's left/right)
EXPECTED = {
    "assembled": (1108, 399), "body": (425, 310), "head": (315, 131),
    "arm_l": (162, 357), "arm_r": (724, 367), "tail": (656, 525),
    "leg_l": (388, 604), "leg_r": (514, 593),
}

RIG = {
    "note": "the stork's pixel-art rig: tools/make_rig_stork_pixel.py from parts-source-pixel-v1.png (nano banana + flat post-process). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 43,
    "parts": [
        {"name": "body", "file": "body.png", "pivot": [28, 48], "parent": None, "at": None},
        {"name": "tail", "file": "tail.png", "pivot": [22, 16], "parent": "body", "at": [6, 42]},
        {"name": "arm_l", "file": "arm_l.png", "pivot": [43, 8], "parent": "body", "at": [10, 18]},
        {"name": "leg_l", "file": "leg_l.png", "pivot": [9, 4], "parent": "body", "at": [20, 48]},
        {"name": "leg_r", "file": "leg_r.png", "pivot": [7, 4], "parent": "body", "at": [36, 48]},
        {"name": "head", "file": "head.png", "pivot": [14, 33], "parent": "body", "at": [44, 6]},
        {"name": "arm_r", "file": "arm_r.png", "pivot": [5, 7], "parent": "body", "at": [47, 25]},
    ],
    "order": ["tail", "arm_l", "leg_l", "leg_r", "body", "head", "arm_r"],
    "anims": {
        "idle": [
            {"ms": 1400, "root": [0, 0], "a": {"head": -3, "arm_l": 3, "arm_r": -3, "tail": -4}},
            {"ms": 1400, "root": [0, 2], "a": {"head": 3, "arm_l": 6, "arm_r": -6, "tail": 4}},
            {"ms": 400, "root": [0, 0], "a": {"head": 10, "arm_l": 8, "arm_r": -8}},
            {"ms": 300, "root": [0, 0], "a": {"head": -6, "arm_l": 3, "arm_r": -3}},
            {"ms": 500, "root": [0, 0], "a": {"head": 0, "arm_l": 3, "arm_r": -3}},
        ],
        "play": [
            {"ms": 180, "root": [0, 4], "a": {"body": -3, "head": 6, "arm_l": 45, "arm_r": -15, "leg_l": 5, "leg_r": -3, "tail": 12}},
            {"ms": 180, "root": [0, -4], "a": {"body": 0, "head": -3, "arm_l": 12, "arm_r": -45, "leg_l": 0, "leg_r": 0, "tail": -6}},
            {"ms": 180, "root": [0, 4], "a": {"body": 3, "head": -5, "arm_l": 15, "arm_r": -40, "leg_l": 3, "leg_r": -5, "tail": -12}},
            {"ms": 180, "root": [0, -4], "a": {"body": 0, "head": 3, "arm_l": 50, "arm_r": -12, "leg_l": 0, "leg_r": 0, "tail": 6}},
        ],
        "dance": [
            {"ms": 160, "root": [-6, 0], "a": {"body": -6, "head": -5, "arm_l": 100, "arm_r": -90, "leg_l": 14, "leg_r": -4, "tail": 18}},
            {"ms": 160, "root": [0, -8], "a": {"body": 0, "head": 0, "arm_l": 80, "arm_r": -80, "leg_l": -6, "leg_r": 6, "tail": 0}},
            {"ms": 160, "root": [6, 0], "a": {"body": 6, "head": 5, "arm_l": 90, "arm_r": -100, "leg_l": 4, "leg_r": -14, "tail": -18}},
            {"ms": 160, "root": [0, -8], "a": {"body": 0, "head": 0, "arm_l": 80, "arm_r": -80, "leg_l": -6, "leg_r": 6, "tail": 0}},
        ],
    },
}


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

        pa = np.asarray(part).copy()
        pa[:, :, 3] = np.where(largest_component(pa[:, :, 3] >= 128), 255, 0)
        part = Image.fromarray(pa, "RGBA")

        bb2 = part.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()
        part = part.crop(bb2)
        part.save(OUT / f"{name}.png")
        print(f"{name}: {part.width}x{part.height}")

    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"wrote {OUT}/rig.json")


if __name__ == "__main__":
    main()
