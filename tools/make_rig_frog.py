#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The frog's rig, drawn from ellipses: assets/purplemonkey/rig/frog/ (parts as PNGs and rig.json).

  tools/make_rig_frog.py

A programmatic stand-in (like tools/make_rig_placeholder.py) so the frog pet works end-to-end before its
AI-generated pixel art exists (the bird and stork rigs came from nano banana sheets via
tools/make_rig_*_pixel.py; this one is drawn from ellipses). A squat green frog: a wide flat body, big eyes
on top of the head, folded back legs, small front arms, no tail. Three animations (idle, play, dance).
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/frog"
K = 4                                  # drawn 4x, scaled down: soft edges before the alpha threshold
GREEN, DARK, CREAM, INK, RED = (90, 180, 90), (50, 120, 50), (220, 255, 200), (20, 40, 20), (232, 70, 60)
YELLOW = (255, 220, 80)


def part(w, h, draw):
    im = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), K)
    return im.resize((w, h), Image.LANCZOS)


def limb(w, h, hand):
    def d(g, k):
        g.rounded_rectangle((k, k, (w - 1) * k, (h - 1) * k), radius=w * k // 2, fill=GREEN, outline=INK, width=k)
        g.ellipse((k, (h - w) * k, (w - 1) * k, (h - 1) * k), fill=hand, outline=INK, width=k)
    return part(w, h, d)


def body(g, k):
    # a wide, flat frog body: wider than tall
    g.ellipse((1 * k, 4 * k, 34 * k, 28 * k), fill=GREEN, outline=INK, width=k)
    g.ellipse((8 * k, 12 * k, 27 * k, 26 * k), fill=CREAM)       # the pale belly


def head(g, k):
    # a wide frog head with two big eyes on top
    g.ellipse((2 * k, 8 * k, 38 * k, 30 * k), fill=GREEN, outline=INK, width=k)
    # the eyes: two bumps on top with yellow irises and black pupils
    g.ellipse((6 * k, 0, 16 * k, 12 * k), fill=GREEN, outline=INK, width=k)
    g.ellipse((24 * k, 0, 34 * k, 12 * k), fill=GREEN, outline=INK, width=k)
    g.ellipse((8 * k, 2 * k, 14 * k, 10 * k), fill=YELLOW, outline=INK, width=k)
    g.ellipse((26 * k, 2 * k, 32 * k, 10 * k), fill=YELLOW, outline=INK, width=k)
    g.ellipse((10 * k, 4 * k, 13 * k, 9 * k), fill=INK)            # pupils
    g.ellipse((28 * k, 4 * k, 31 * k, 9 * k), fill=INK)
    # a wide frog smile
    g.chord((8 * k, 16 * k, 32 * k, 30 * k), 10, 170, fill=RED, outline=INK, width=k)
    # two nostril dots
    g.ellipse((17 * k, 14 * k, 19 * k, 16 * k), fill=INK)
    g.ellipse((21 * k, 14 * k, 23 * k, 16 * k), fill=INK)


def back_leg(g, k):
    # a folded frog back leg: a big thigh and a long foot
    def d(g, k):
        g.ellipse((1 * k, 1 * k, 14 * k, 18 * k), fill=DARK, outline=INK, width=k)       # the thigh
        g.rounded_rectangle((2 * k, 14 * k, 20 * k, 20 * k), radius=3 * k, fill=GREEN, outline=INK, width=k)  # the foot
    return part(22, 22, d)


PARTS = {   # name: (image, pivot in the part, parent, where the pivot sits in the parent)
    "body": (part(36, 30, body), (18, 26), None, None),
    "leg_l": (back_leg(22, 22), (4, 4), "body", (6, 22)),
    "leg_r": (back_leg(22, 22), (4, 4), "body", (28, 22)),
    "arm_l": (limb(8, 18, CREAM), (4, 3), "body", (4, 10)),
    "head": (part(40, 32, head), (20, 29), "body", (18, 4)),
    "arm_r": (limb(8, 18, CREAM), (4, 3), "body", (30, 10)),
}
ORDER = ["leg_l", "leg_r", "arm_l", "body", "head", "arm_r"]     # back to front


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": list(root), "a": angles}


RIG = {
    "note": "the frog's rig: tools/make_rig_frog.py (programmatic ellipses; AI pixel art pending). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 16,            # px from the root part's pivot down to the ground
    "parts": [{"name": n, "file": f"{n}.png", "pivot": list(PARTS[n][1]), "parent": PARTS[n][2],
               "at": list(PARTS[n][3]) if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(1200, head=-3, arm_l=4, arm_r=-4), key(1200, (0, 1), head=3, arm_l=8, arm_r=-8),
                 key(150, (0, -4), head=0, leg_l=-20, leg_r=-20),   # a little hop
                 key(300, (0, 0), head=0, leg_l=0, leg_r=0),
                 key(800, head=-2, arm_l=4, arm_r=-4)],
        "play": [key(140, (0, 3), body=-4, head=5, arm_l=60, arm_r=-20, leg_l=10, leg_r=-6),
                 key(140, (0, -3), body=0, head=-2, arm_l=15, arm_r=-70, leg_l=0, leg_r=0),
                 key(140, (0, 3), body=4, head=-5, arm_l=20, arm_r=-60, leg_l=4, leg_r=-8),
                 key(140, (0, -3), body=0, head=2, arm_l=70, arm_r=-15, leg_l=0, leg_r=0)],
        "dance": [key(120, (-3, 0), body=-8, head=-6, arm_l=140, arm_r=-130, leg_l=20, leg_r=-4),
                  key(120, (0, -8), body=0, head=0, arm_l=110, arm_r=-110, leg_l=-30, leg_r=-30),  # hop
                  key(120, (3, 0), body=8, head=6, arm_l=130, arm_r=-140, leg_l=4, leg_r=-20),
                  key(120, (0, -8), body=0, head=0, arm_l=110, arm_r=-110, leg_l=-30, leg_r=-30)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"frog rig: {len(PARTS)} parts -> {OUT}")
