#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The turtle's rig, chunky pixel art: assets/purplemonkey/rig/turtle/ (parts as PNGs and rig.json).

  tools/make_rig_turtle.py

A friendly green sea turtle with a patterned shell, flippers and a small head. Native pixel-art resolution,
flat limited palette. Three animations (idle, play, dance).
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/turtle"

INK    = (20, 40, 25)       # near-black outline
GREEN  = (80, 170, 100)     # skin green
DGREEN = (40, 110, 60)      # dark green (shell shade)
SHELL  = (120, 90, 50)      # shell brown
DSHELL = (80, 55, 30)       # dark shell pattern
CREAM  = (230, 240, 200)    # pale belly
WHITE  = (255, 255, 255)    # eye sparkle


def px(w, h, draw):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    return im


def body(g):
    # turtle shell (top-down oval), 64x44 — the body IS the shell
    g.ellipse((2, 4, 61, 41), fill=SHELL, outline=INK, width=2)
    # shell pattern: hexagonal scutes
    for cx, cy in [(16, 14), (32, 10), (48, 14), (22, 28), (42, 28), (32, 22)]:
        g.ellipse((cx - 6, cy - 5, cx + 6, cy + 5), fill=DSHELL, outline=INK, width=1)
    # shell rim highlight
    g.arc((4, 6, 59, 39), 180, 360, fill=CREAM, width=2)


def head(g):
    # small turtle head, 24x20 — friendly with big eyes
    g.ellipse((2, 4, 21, 17), fill=GREEN, outline=INK, width=2)
    # eyes
    g.ellipse((6, 7, 10, 12), fill=WHITE, outline=INK, width=1)
    g.ellipse((14, 7, 18, 12), fill=WHITE, outline=INK, width=1)
    g.point((8, 9), fill=INK)
    g.point((16, 9), fill=INK)
    # smile
    g.arc((8, 12, 16, 17), 10, 170, fill=INK, width=1)
    # head spots
    g.point((4, 6), fill=DGREEN)
    g.point((19, 6), fill=DGREEN)


def flipper(g):
    # front flipper, 20x12 — paddle-shaped
    g.ellipse((2, 2, 17, 9), fill=GREEN, outline=INK, width=2)
    g.arc((4, 3, 15, 8), 200, 340, fill=DGREEN, width=1)


def back_flipper(g):
    # back flipper, 14x10 — smaller, rounder
    g.ellipse((2, 2, 11, 7), fill=GREEN, outline=INK, width=2)


PARTS = {
    "body": (px(64, 44, body), (32, 38), None, None),
    "flipper_l": (px(20, 12, flipper), (4, 6), "body", (2, 20)),
    "flipper_r": (px(20, 12, flipper), (4, 6), "body", (58, 20)),
    "back_l": (px(14, 10, back_flipper), (4, 5), "body", (10, 36)),
    "head": (px(24, 20, head), (12, 17), "body", (32, 2)),
    "back_r": (px(14, 10, back_flipper), (4, 5), "body", (52, 36)),
}
ORDER = ["back_l", "back_r", "flipper_l", "body", "head", "flipper_r"]


def key(ms, root=(0, 0), **angles):
    return {"ms": ms, "root": list(root), "a": angles}


RIG = {
    "note": "the turtle's rig: tools/make_rig_turtle.py (chunky native pixel art). Angles in degrees, clockwise on the screen, relative to the parent.",
    "feet": 14,
    "parts": [{"name": n, "file": f"{n}.png", "pivot": list(PARTS[n][1]), "parent": PARTS[n][2],
               "at": list(PARTS[n][3]) if PARTS[n][3] else None} for n in PARTS],
    "order": ORDER,
    "anims": {
        "idle": [key(2000, head=-2, flipper_l=2, flipper_r=-2), key(2000, (0, 1), head=2, flipper_l=4, flipper_r=-4),
                 key(500, head=-4, flipper_l=8, flipper_r=-8),   # a slow paddle
                 key(500, head=4, flipper_l=4, flipper_r=-4),
                 key(800, head=0, flipper_l=2, flipper_r=-2)],
        "play": [key(250, (0, 2), body=-2, head=3, flipper_l=25, flipper_r=-10),
                 key(250, (0, -2), body=0, head=-1, flipper_l=8, flipper_r=-30),
                 key(250, (0, 2), body=2, head=-3, flipper_l=12, flipper_r=-25),
                 key(250, (0, -2), body=0, head=1, flipper_l=28, flipper_r=-8)],
        "dance": [key(200, (-2, 0), body=-4, head=-3, flipper_l=50, flipper_r=-40),
                  key(200, (0, -4), body=0, head=0, flipper_l=35, flipper_r=-35),   # a slow spin
                  key(200, (2, 0), body=4, head=3, flipper_l=45, flipper_r=-50),
                  key(200, (0, -4), body=0, head=0, flipper_l=35, flipper_r=-35)],
    },
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (im, *_rest) in PARTS.items():
        im.save(OUT / f"{n}.png")
    (OUT / "rig.json").write_text(json.dumps(RIG, indent=1) + "\n")
    print(f"turtle rig: {len(PARTS)} parts -> {OUT}")
    for n, (im, *_rest) in PARTS.items():
        print(f"  {n}.png: {im.size}")
