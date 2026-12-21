#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The owl's rig, chunky pixel art: assets/purplemonkey/rig/owl/ (parts as PNGs and rig.json).

  tools/make_rig_owl.py

A round brown owl with big forward-facing eyes, ear tufts, folded wings and small feet. Native pixel-art
resolution, flat limited palette. Three animations (idle, play, dance).
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/owl"

INK    = (30, 20, 15)       # near-black outline
BROWN  = (140, 100, 60)     # main body brown
DBROWN = (90, 60, 35)       # dark brown (wing shade)
CREAM  = (240, 220, 180)    # pale face/belly
YELLOW = (255, 200, 60)     # eye iris
ORANGE = (230, 140, 40)     # beak
WHITE  = (255, 255, 255)    # eye sparkle


def px(w, h, draw):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    return im


def body(g):
    # round owl body, 52x56 — egg-shaped
    g.ellipse((4, 4, 47, 53), fill=BROWN, outline=INK, width=2)
    # cream belly with feather marks
    g.ellipse((14, 20, 37, 50), fill=CREAM)
    for y in range(26, 48, 6):
        g.arc((16, y, 35, y + 8), 200, 340, fill=DBROWN, width=1)
    # wing shapes on the sides
    g.ellipse((0, 16, 12, 44), fill=DBROWN, outline=INK, width=2)
    g.ellipse((39, 16, 51, 44), fill=DBROWN, outline=INK, width=2)


def head(g):
    # round owl head, 48x42 — with ear tufts and huge eyes
    g.ellipse((2, 8, 45, 39), fill=BROWN, outline=INK, width=2)
    # ear tufts
    g.polygon([(6, 10), (2, 0), (14, 6)], fill=DBROWN, outline=INK)
    g.polygon([(41, 10), (45, 0), (33, 6)], fill=DBROWN, outline=INK)
    # facial disc (cream, heart-shaped)
    g.ellipse((8, 12, 39, 36), fill=CREAM)
    # huge forward-facing eyes
    g.ellipse((10, 14, 22, 28), fill=YELLOW, outline=INK, width=2)
    g.ellipse((25, 14, 37, 28), fill=YELLOW, outline=INK, width=2)
    g.ellipse((14, 18, 18, 24), fill=INK)   # pupils
    g.ellipse((29, 18, 33, 24), fill=INK)
    g.point((15, 17), fill=WHITE)            # sparkles
    g.point((30, 17), fill=WHITE)
    # small hooked beak
    g.polygon([(22, 28), (25, 28), (23, 34)], fill=ORANGE, outline=INK)


def wing(g):
    # folded wing, 14x30
    g.ellipse((2, 2, 11, 27), fill=DBROWN, outline=INK, width=2)
    for y in range(8, 24, 5):
        g.arc((3, y, 10, y + 6), 200, 340, fill=INK, width=1)


def foot(g):
    # small owl foot with talons, 12x8
    g.rounded_rectangle((2, 2, 9, 5), radius=2, fill=ORANGE, outline=INK, width=1)
    g.line((3, 5, 2, 7), fill=INK, width=1)
    g.line((6, 5, 6, 7), fill=INK, width=1)
    g.line((8, 5, 9, 7), fill=INK, width=1)


PARTS = {
    "body": (px(52, 56, body), (26, 50), None, None),
    "wing_l": (px(14, 30, wing), (7, 4), "body", (4, 20)),
    "wing_r": (px(14, 30, wing), (7, 4), "body", (46, 20)),
    "foot_l": (px(12, 8, foot), (6, 2), "body", (16, 52)),
    "head": (px(48, 42, head), (24, 38), "body", (26, 6)),
    "foot_r": (px(12, 8, foot), (6, 2), "body", (34, 52)),
}
ORDER = ["foot_l", "foot_r", "wing_l", "body", "head", "wing_r"]


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": list(root), "a": angles}


RIG = {
    "note": "the owl's rig: tools/make_rig_owl.py (chunky native pixel art). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 18,
    "parts": [{"name": n, "file": f"{n}.png", "pivot": list(PARTS[n][1]), "parent": PARTS[n][2],
               "at": list(PARTS[n][3]) if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(1500, head=-4, wing_l=3, wing_r=-3), key(1500, (0, 1), head=4, wing_l=6, wing_r=-6),
                 key(200, head=-8, wing_l=10, wing_r=-10),   # a slow head tilt
                 key(400, head=8, wing_l=6, wing_r=-6),
                 key(600, head=0, wing_l=3, wing_r=-3)],
        "play": [key(180, (0, 2), body=-3, head=4, wing_l=30, wing_r=-15),
                 key(180, (0, -2), body=0, head=-2, wing_l=10, wing_r=-40),
                 key(180, (0, 2), body=3, head=-4, wing_l=15, wing_r=-35),
                 key(180, (0, -2), body=0, head=2, wing_l=35, wing_r=-10)],
        "dance": [key(160, (-2, 0), body=-6, head=-5, wing_l=80, wing_r=-70),
                  key(160, (0, -5), body=0, head=0, wing_l=60, wing_r=-60),   # a little hover
                  key(160, (2, 0), body=6, head=5, wing_l=75, wing_r=-80),
                  key(160, (0, -5), body=0, head=0, wing_l=60, wing_r=-60)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"owl rig: {len(PARTS)} parts -> {OUT}")
    for n, (im, *_rest) in PARTS.items():
        print(f"  {n}.png: {im.size}")
