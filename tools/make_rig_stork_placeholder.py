#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The stork's stand-in rig, drawn from ellipses: assets/purplemonkey/rig/stork/ (parts as PNGs and rig.json).

  tools/make_rig_stork_placeholder.py

NOT artwork, the same deal as tools/make_rig_bird_placeholder.py: it exists so the sixth pet can be wired,
heard and played in the emulator before the stork is drawn as real parts (docs/RIG-ART-SPEC.md; the concept
still direction is assets/purplemonkey/concept/BIRD-PROMPT.md's style). A stork facing you: white body with
black wingtips, a long orange beak, LONG orange legs (a stork is tall), a short black tail, with idle / play /
dance animations. Drawn at S x the design coordinates like the bird's. Replace the folder with real art when
it exists; the rig pipeline (tools/gen_pm_rig.py) reads whatever is in assets/purplemonkey/rig/stork/.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/stork"
K = 4                                  # drawn K*S x, scaled down: soft edges before the alpha threshold
S = 2                                  # the design coordinates below are 1x; the parts come out S x bigger
WHITE, BLACK, BEAK, INK, CREAM = (248, 244, 232), (44, 38, 58), (232, 130, 48), (30, 20, 44), (255, 236, 200)


def part(w, h, draw):
    """a w x h design-px part, drawn at K*S and reduced to w*S x h*S"""
    im = Image.new("RGBA", (w * K * S, h * K * S), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), K * S)
    return im.resize((w * S, h * S), Image.LANCZOS)


def body(g, k):
    g.ellipse((1 * k, 1 * k, 28 * k, 25 * k), fill=WHITE, outline=INK, width=k)
    g.ellipse((7 * k, 10 * k, 22 * k, 24 * k), fill=CREAM)           # a soft breast


def head(g, k):
    """the head with the stork's long beak, on a short neck stub"""
    g.rectangle((6 * k, 14 * k, 10 * k, 22 * k), fill=WHITE, outline=INK, width=k)   # the neck
    g.ellipse((2 * k, 2 * k, 14 * k, 16 * k), fill=WHITE, outline=INK, width=k)
    g.ellipse((5 * k, 6 * k, 8 * k, 10 * k), fill=INK)               # eyes
    g.ellipse((9 * k, 6 * k, 12 * k, 10 * k), fill=INK)
    g.polygon([(7 * k, 11 * k), (9 * k, 11 * k), (22 * k, 15 * k), (9 * k, 14 * k)],   # the long beak
              fill=BEAK, outline=INK)


def wing(g, k):
    """a white wing with the stork's black flight feathers at the tip"""
    g.ellipse((1 * k, 1 * k, 7 * k, 16 * k), fill=WHITE, outline=INK, width=k)
    g.ellipse((1 * k, 11 * k, 7 * k, 17 * k), fill=BLACK, outline=INK, width=k)


def tail(g, k):
    g.polygon([(1 * k, 6 * k), (10 * k, 1 * k), (10 * k, 7 * k)], fill=BLACK, outline=INK)


def leg(g, k):
    """a long thin stork leg"""
    g.line((2 * k, 1 * k, 2 * k, 14 * k), fill=BEAK, width=2 * k)
    g.line((2 * k, 14 * k, 0 * k, 15 * k), fill=BEAK, width=k)       # toes
    g.line((2 * k, 14 * k, 4 * k, 15 * k), fill=BEAK, width=k)


PARTS = {   # name: (image, pivot in the part (1x), parent, where the pivot sits in the parent (1x))
    "body": (part(30, 26, body), (15, 22), None, None),
    "tail": (part(11, 8, tail), (2, 6), "body", (3, 20)),
    "leg_l": (part(5, 16, leg), (2, 1), "body", (11, 23)),
    "leg_r": (part(5, 16, leg), (2, 1), "body", (19, 23)),
    "arm_l": (part(8, 18, wing), (4, 2), "body", (3, 8)),
    "head": (part(23, 23, head), (8, 21), "body", (15, 4)),
    "arm_r": (part(8, 18, wing), (4, 2), "body", (27, 8)),
}
ORDER = ["tail", "leg_l", "leg_r", "arm_l", "body", "head", "arm_r"]     # back to front


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": [root[0] * S, root[1] * S], "a": angles}


RIG = {
    "note": "the stork's stand-in rig: tools/make_rig_stork_placeholder.py (not artwork), drawn at 2x. Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 17 * S,       # px from the root part's pivot down to the ground (the long legs)
    "parts": [{"name": n, "file": f"{n}.png", "pivot": [v * S for v in PARTS[n][1]], "parent": PARTS[n][2],
               "at": [v * S for v in PARTS[n][3]] if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(1400, head=-3, arm_l=3, arm_r=-3, tail=-4), key(1400, (0, 1), head=3, arm_l=6, arm_r=-6, tail=4),
                 key(400, head=10, arm_l=8, arm_r=-8), key(300, head=-6, arm_l=3, arm_r=-3),
                 key(500, head=0, arm_l=3, arm_r=-3)],                    # a slow beak-dip: storks clatter
        "play": [key(180, (0, 2), body=-3, head=6, arm_l=45, arm_r=-15, leg_l=5, leg_r=-3, tail=12),
                 key(180, (0, -2), body=0, head=-3, arm_l=12, arm_r=-45, leg_l=0, leg_r=0, tail=-6),
                 key(180, (0, 2), body=3, head=-5, arm_l=15, arm_r=-40, leg_l=3, leg_r=-5, tail=-12),
                 key(180, (0, -2), body=0, head=3, arm_l=50, arm_r=-12, leg_l=0, leg_r=0, tail=6)],
        "dance": [key(160, (-3, 0), body=-6, head=-5, arm_l=100, arm_r=-90, leg_l=14, leg_r=-4, tail=18),
                  key(160, (0, -4), body=0, head=0, arm_l=80, arm_r=-80, leg_l=-6, leg_r=6, tail=0),
                  key(160, (3, 0), body=6, head=5, arm_l=90, arm_r=-100, leg_l=4, leg_r=-14, tail=-18),
                  key(160, (0, -4), body=0, head=0, arm_l=80, arm_r=-80, leg_l=-6, leg_r=6, tail=0)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"stork stand-in rig: {len(PARTS)} parts at {S}x -> {OUT}")
