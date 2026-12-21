#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The frog's rig, chunky pixel art: assets/purplemonkey/rig/frog/ (parts as PNGs and rig.json).

  tools/make_rig_frog.py

Drawn at native pixel-art resolution (no anti-aliasing, hard edges, flat limited palette) — bigger and
chunkier than the first ellipse stand-in, matching the bird/stork scale (~60px body). A squat green frog:
wide flat body with darker spots, big eyes on top with yellow irises, a wide smile, folded back legs with
webbed feet, small front arms. Three animations (idle, play, dance).
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/frog"

# flat limited palette (r, g, b)
INK    = (20, 30, 20)       # near-black outline
GREEN  = (90, 190, 90)      # main body green
DGREEN = (50, 140, 50)      # dark green (spots, shade)
LGREEN = (140, 220, 120)    # light green (highlights)
CREAM  = (220, 255, 200)    # pale belly
YELLOW = (255, 220, 80)     # eye iris
RED    = (232, 70, 80)      # mouth interior
WHITE  = (255, 255, 255)    # eye sparkle


def px(w, h, draw):
    """Draw at native resolution — hard pixel edges, no anti-aliasing."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    return im


def body(g):
    # wide flat frog body, 60x50 — round rectangle with a flat bottom
    g.rounded_rectangle((2, 8, 57, 47), radius=18, fill=GREEN, outline=INK, width=2)
    # pale belly patch
    g.ellipse((14, 22, 45, 45), fill=CREAM)
    # darker spots on the back/sides
    for sx, sy, r in [(8, 14, 3), (50, 16, 3), (12, 36, 2), (48, 38, 2), (30, 10, 2)]:
        g.ellipse((sx - r, sy - r, sx + r, sy + r), fill=DGREEN)
    # light highlight on top
    g.ellipse((18, 10, 40, 16), fill=LGREEN)


def head(g):
    # wide frog head, 52x44 — with two big eye bumps on top
    # main head shape
    g.rounded_rectangle((2, 12, 49, 41), radius=14, fill=GREEN, outline=INK, width=2)
    # eye bumps (left and right, on top of the head)
    g.ellipse((6, 0, 22, 18), fill=GREEN, outline=INK, width=2)
    g.ellipse((30, 0, 46, 18), fill=GREEN, outline=INK, width=2)
    # eye whites/yellow irises
    g.ellipse((9, 3, 19, 15), fill=YELLOW, outline=INK, width=1)
    g.ellipse((33, 3, 43, 15), fill=YELLOW, outline=INK, width=1)
    # pupils (horizontal slits — frog eyes!)
    g.ellipse((12, 7, 16, 12), fill=INK)
    g.ellipse((36, 7, 40, 12), fill=INK)
    # eye sparkles
    g.point((13, 5), fill=WHITE)
    g.point((37, 5), fill=WHITE)
    # wide frog smile
    g.chord((8, 22, 43, 40), 10, 170, fill=RED, outline=INK, width=2)
    # nostril dots
    g.point((24, 20), fill=INK)
    g.point((28, 20), fill=INK)
    # cheek spots
    g.ellipse((4, 28, 8, 32), fill=DGREEN)
    g.ellipse((43, 28, 47, 32), fill=DGREEN)


def back_leg(g):
    # folded frog back leg, 28x26 — big thigh + webbed foot
    # thigh (big rounded haunch)
    g.ellipse((2, 2, 20, 22), fill=DGREEN, outline=INK, width=2)
    # lower leg folded forward
    g.rounded_rectangle((4, 16, 24, 22), radius=3, fill=GREEN, outline=INK, width=2)
    # webbed foot (three toes)
    g.polygon([(20, 18), (27, 14), (27, 22)], fill=GREEN, outline=INK)
    g.polygon([(20, 20), (27, 20), (27, 26)], fill=GREEN, outline=INK)
    g.line((22, 18, 26, 15), fill=INK, width=1)
    g.line((22, 22, 26, 24), fill=INK, width=1)


def front_arm(g):
    # small front arm, 10x20 — thin with a little hand
    g.rounded_rectangle((2, 2, 7, 16), radius=2, fill=GREEN, outline=INK, width=2)
    # hand (three fingers)
    g.ellipse((1, 14, 8, 19), fill=GREEN, outline=INK, width=1)
    g.line((3, 17, 3, 19), fill=INK, width=1)
    g.line((5, 17, 5, 19), fill=INK, width=1)


PARTS = {   # name: (image, pivot in the part, parent, where the pivot sits in the parent)
    "body": (px(60, 50, body), (30, 44), None, None),
    "leg_l": (px(28, 26, back_leg), (6, 6), "body", (8, 38)),
    "leg_r": (px(28, 26, back_leg), (6, 6), "body", (50, 38)),
    "arm_l": (px(10, 20, front_arm), (5, 4), "body", (6, 18)),
    "head": (px(52, 44, head), (26, 40), "body", (30, 6)),
    "arm_r": (px(10, 20, front_arm), (5, 4), "body", (52, 18)),
}
ORDER = ["leg_l", "leg_r", "arm_l", "body", "head", "arm_r"]     # back to front


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": list(root), "a": angles}


RIG = {
    "note": "the frog's rig: tools/make_rig_frog.py (chunky native pixel art). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 20,            # px from the root part's pivot down to the ground
    "parts": [{"name": n, "file": f"{n}.png", "pivot": list(PARTS[n][1]), "parent": PARTS[n][2],
               "at": list(PARTS[n][3]) if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(1200, head=-3, arm_l=4, arm_r=-4), key(1200, (0, 1), head=3, arm_l=8, arm_r=-8),
                 key(150, (0, -6), head=0, leg_l=-25, leg_r=-25),   # a little hop
                 key(300, (0, 0), head=0, leg_l=0, leg_r=0),
                 key(800, head=-2, arm_l=4, arm_r=-4)],
        "play": [key(140, (0, 3), body=-4, head=5, arm_l=60, arm_r=-20, leg_l=10, leg_r=-6),
                 key(140, (0, -3), body=0, head=-2, arm_l=15, arm_r=-70, leg_l=0, leg_r=0),
                 key(140, (0, 3), body=4, head=-5, arm_l=20, arm_r=-60, leg_l=4, leg_r=-8),
                 key(140, (0, -3), body=0, head=2, arm_l=70, arm_r=-15, leg_l=0, leg_r=0)],
        "dance": [key(120, (-3, 0), body=-8, head=-6, arm_l=140, arm_r=-130, leg_l=20, leg_r=-4),
                  key(120, (0, -10), body=0, head=0, arm_l=110, arm_r=-110, leg_l=-35, leg_r=-35),  # big hop
                  key(120, (3, 0), body=8, head=6, arm_l=130, arm_r=-140, leg_l=4, leg_r=-20),
                  key(120, (0, -10), body=0, head=0, arm_l=110, arm_r=-110, leg_l=-35, leg_r=-35)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"frog rig: {len(PARTS)} parts -> {OUT}")
    for n, (im, *_rest) in PARTS.items():
        print(f"  {n}.png: {im.size}")
