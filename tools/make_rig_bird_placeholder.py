#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The bird's stand-in rig, drawn from ellipses: assets/purplemonkey/rig/bird/ (parts as PNGs and rig.json).

  tools/make_rig_bird_placeholder.py

NOT artwork, the same deal as tools/make_rig_placeholder.py's doll: it exists so the fifth pet can be wired,
heard and played in the emulator before the bird is drawn as real parts (docs/RIG-ART-SPEC.md says what that
art must look like). A round canary-facing-you: body, head (eyes and beak in its picture), two wings (named
arm_l / arm_r so the firmware's note reactions move them), a tail and two legs, with idle / play / dance
animations. Drawn at S x the design coordinates so the bird stands as tall as the 64 px pets (~110 px on the
240x240 screen; the first version at S=1 rendered at half their height). Replace the folder with real art
when it exists; the rig pipeline (tools/gen_pm_rig.py) reads whatever is in assets/purplemonkey/rig/bird/.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/bird"
K = 4                                  # drawn K*S x, scaled down: soft edges before the alpha threshold
S = 2                                  # the design coordinates below are 1x; the parts come out S x bigger
GOLD, BREAST, WING, BEAK, INK, CREAM = (250, 208, 84), (244, 152, 60), (226, 170, 60), (230, 120, 40), (30, 20, 44), (255, 236, 200)


def part(w, h, draw):
    """a w x h design-px part, drawn at K*S and reduced to w*S x h*S"""
    im = Image.new("RGBA", (w * K * S, h * K * S), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), K * S)
    return im.resize((w * S, h * S), Image.LANCZOS)


def body(g, k):
    g.ellipse((1 * k, 1 * k, 34 * k, 31 * k), fill=GOLD, outline=INK, width=k)
    g.ellipse((8 * k, 12 * k, 27 * k, 30 * k), fill=BREAST)          # the breast
    g.ellipse((12 * k, 16 * k, 23 * k, 28 * k), fill=CREAM)           # a lighter belly


def head(g, k):
    g.ellipse((1 * k, 1 * k, 22 * k, 22 * k), fill=GOLD, outline=INK, width=k)
    g.ellipse((6 * k, 8 * k, 9 * k, 12 * k), fill=INK)                 # eyes
    g.ellipse((14 * k, 8 * k, 17 * k, 12 * k), fill=INK)
    g.polygon([(10 * k, 14 * k), (13 * k, 14 * k), (11.5 * k, 19 * k)], fill=BEAK, outline=INK)  # the beak


def wing(g, k):
    g.ellipse((1 * k, 1 * k, 8 * k, 14 * k), fill=WING, outline=INK, width=k)


def tail(g, k):
    g.polygon([(1 * k, 8 * k), (12 * k, 1 * k), (12 * k, 9 * k)], fill=WING, outline=INK)


def leg(g, k):
    g.line((2 * k, 1 * k, 2 * k, 7 * k), fill=BEAK, width=2 * k)
    g.line((2 * k, 7 * k, 0 * k, 8 * k), fill=BEAK, width=k)           # a toe
    g.line((2 * k, 7 * k, 4 * k, 8 * k), fill=BEAK, width=k)


PARTS = {   # name: (image, pivot in the part (1x), parent, where the pivot sits in the parent (1x))
    "body": (part(36, 32, body), (18, 28), None, None),
    "tail": (part(13, 10, tail), (2, 8), "body", (3, 24)),
    "leg_l": (part(5, 9, leg), (2, 1), "body", (13, 29)),
    "leg_r": (part(5, 9, leg), (2, 1), "body", (23, 29)),
    "arm_l": (part(9, 15, wing), (4, 2), "body", (4, 12)),
    "head": (part(23, 23, head), (11, 21), "body", (18, 5)),
    "arm_r": (part(9, 15, wing), (4, 2), "body", (32, 12)),
}
ORDER = ["tail", "leg_l", "leg_r", "arm_l", "body", "head", "arm_r"]     # back to front


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": [root[0] * S, root[1] * S], "a": angles}


RIG = {
    "note": "the bird's stand-in rig: tools/make_rig_bird_placeholder.py (not artwork), drawn at 2x so it stands as tall as the other pets. Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 10 * S,        # px from the root part's pivot down to the ground (the legs)
    "parts": [{"name": n, "file": f"{n}.png", "pivot": [v * S for v in PARTS[n][1]], "parent": PARTS[n][2],
               "at": [v * S for v in PARTS[n][3]] if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(1200, head=-3, arm_l=4, arm_r=-4, tail=-6), key(1200, (0, 1), head=3, arm_l=8, arm_r=-8, tail=6),
                 key(300, head=8, arm_l=30, arm_r=-30), key(250, head=8, arm_l=-10, arm_r=10),
                 key(250, head=6, arm_l=35, arm_r=-35), key(400, head=0, arm_l=4, arm_r=-4)],
        "play": [key(150, (0, 2), body=-4, head=5, arm_l=55, arm_r=-20, leg_l=6, leg_r=-3, tail=16),
                 key(150, (0, -2), body=0, head=-3, arm_l=15, arm_r=-60, leg_l=0, leg_r=0, tail=-8),
                 key(150, (0, 2), body=4, head=-5, arm_l=20, arm_r=-55, leg_l=3, leg_r=-6, tail=-16),
                 key(150, (0, -2), body=0, head=3, arm_l=60, arm_r=-15, leg_l=0, leg_r=0, tail=8)],
        "dance": [key(140, (-3, 0), body=-8, head=-6, arm_l=120, arm_r=-110, leg_l=18, leg_r=-4, tail=24),
                  key(140, (0, -5), body=0, head=0, arm_l=95, arm_r=-95, leg_l=-8, leg_r=8, tail=0),
                  key(140, (3, 0), body=8, head=6, arm_l=110, arm_r=-120, leg_l=4, leg_r=-18, tail=-24),
                  key(140, (0, -5), body=0, head=0, arm_l=95, arm_r=-95, leg_l=-8, leg_r=8, tail=0)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"bird stand-in rig: {len(PARTS)} parts at {S}x -> {OUT}")
