#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The turtle's storybook pixel-art rig: assets/purplemonkey/rig/turtle/

  tools/make_rig_turtle.py

Lovable, wise upright storybook band turtle (~120px tall, full band scale). Features a broad
domed tortoiseshell with bold moss & amber hexagonal scutes framing a golden-cream segmented
plastron belly, friendly turtle head with classic gentle snout/cheeks, modular eyes + mouth,
properly mirrored articulated 3-part turtle arms, 2-bone planted IK legs, and wagging tail.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import (ArtCanvas, INK, compute_feet, make_catdog_mouths,
                         make_dog_eyes, mirror_part, save_rig)

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/turtle"

# Cozy storybook olive-sage & chestnut tortoiseshell palette matching Cat & Dog
GREEN     = (108, 166, 108)   # warm olive-sage turtle skin
GREEN_SH  = (82, 132, 82)     # subtle edge shadow
SHELL     = (146, 102, 62)    # cozy chestnut carapace
SHELL_DK  = (104, 70, 42)     # carapace shade / scute lines
MOSS      = (114, 136, 74)    # soft moss scutes
PLAST     = (244, 232, 196)   # warm Cat/Dog cream plastron
PLAST_SH  = (216, 200, 160)   # subtle plastron shade
PLAST_LN  = (158, 132, 88)    # plastron plate lines
MOUTH_IN  = (96, 38, 46)      # soft dark mouth interior
TONGUE    = (210, 124, 120)   # muted rose tongue
WHITE     = (252, 250, 246)


def make_body():
    """Clean storybook tortoiseshell & warm cream plastron (flat gouache style, no shiny blobs)."""
    c = ArtCanvas(64, 60)
    shell = [
        (32, 5), (48, 9), (58, 20), (60, 34), (56, 48),
        (45, 56), (32, 58), (19, 56), (8, 48), (4, 34), (6, 20), (16, 9)
    ]
    c.fill_spline(shell, SHELL)
    c.save_mask("shell")
    c.shade_crescent("shell", SHELL_DK, -2.2, -2.2)
    for sx, sy, rx, ry in [(11, 22, 5.2, 5.8), (53, 22, 5.2, 5.8),
                           (10, 38, 5.0, 5.8), (54, 38, 5.0, 5.8),
                           (20, 11, 5.8, 4.2), (44, 11, 5.8, 4.2),
                           (32, 8,  5.6, 3.6)]:
        c.fill_ellipse(sx, sy, rx, ry, MOSS, clip="shell")
        c.stroke_spline([(sx - rx + 1, sy), (sx, sy + ry - 1), (sx + rx - 1, sy)], SHELL_DK, width=1.4, clip="shell")
    rim = [
        (32, 15), (43, 18), (48, 27), (48, 40),
        (41, 51), (32, 54), (23, 51), (16, 40), (16, 27), (21, 18)
    ]
    c.fill_spline(rim, INK, clip="shell")
    plast = [
        (32, 17), (41, 20), (46, 28), (46, 39),
        (40, 49), (32, 52), (24, 49), (18, 39), (18, 28), (23, 20)
    ]
    c.fill_spline(plast, PLAST, clip="shell")
    c.save_mask("plast")
    c.shade_crescent("plast", PLAST_SH, -2.0, -2.0)
    c.stroke_poly([(32, 19), (32, 50)], PLAST_LN, width=1.4, clip="plast")
    for py in (27, 36, 44):
        c.stroke_spline([(19, py - 1), (32, py + 1.0), (45, py - 1)], PLAST_LN, width=1.3, clip="plast")
    return c.render(outline=True, outline_mode="smooth"), [32, 38]


def make_neck():
    c = ArtCanvas(22, 22)
    c.fill_capsule((11, 16), (11, 6), 5.6, 4.8, GREEN)
    c.save_mask("n")
    c.shade_crescent("n", GREEN_SH, -1.6, -1.0)
    return c.render(outline=True, outline_mode="4"), [11, 16]


def make_head_shape():
    """Cute friendly Cat/Dog-proportioned turtle head with warm cream jaw (no pink blush ovals!)."""
    c = ArtCanvas(50, 44)
    head = [
        (25, 5), (34, 7), (40, 14), (43, 22), (45, 30),
        (41, 38), (33, 42), (25, 43), (17, 42), (9, 38),
        (5, 30), (7, 22), (10, 14), (16, 7)
    ]
    c.fill_spline(head, GREEN)
    c.save_mask("head")
    c.shade_crescent("head", GREEN_SH, -2.0, -2.0)
    # Cozy warm cream lower cheek/chin patch (matching Cat's friendly face contrast)
    c.fill_ellipse(25, 36, 16, 7.5, PLAST, clip="head")
    for sx, sy, rx, ry in [(11, 18, 2.2, 1.8), (39, 18, 2.2, 1.8)]:
        c.fill_ellipse(sx, sy, rx, ry, GREEN_SH, clip="head")
    return c.render(outline=True, outline_mode="smooth"), [25, 39]


def make_eyes():
    """Dog-style close-set glossy dark oval eyes + gentle tiny brows."""
    return make_dog_eyes(50, 44, lx=18.5, rx=31.5, ey=20.5, white=WHITE)


def make_mouths():
    """Exact Cat/Dog tiny dainty mouths sitting warmly on the cream chin."""
    return make_catdog_mouths(50, 44, cx=25.0, cy=30.0, tongue=TONGUE, mouth_in=MOUTH_IN)


def make_upper_arm_l():
    c = ArtCanvas(16, 19)
    c.fill_capsule((8, 5), (8, 14), 4.4, 4.0, GREEN)
    c.save_mask("a")
    c.shade_crescent("a", GREEN_SH, -1.6, -1.0)
    import numpy as np
    open_m = np.zeros((19, 16), dtype=bool)
    open_m[14:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 5]


def make_forearm_l():
    c = ArtCanvas(15, 16)
    c.fill_capsule((7.5, 4), (7.5, 12), 4.0, 3.6, GREEN)
    c.save_mask("f")
    c.shade_crescent("f", GREEN_SH, -1.5, -1.0)
    import numpy as np
    open_m = np.zeros((16, 15), dtype=bool)
    open_m[:4, :] = True
    open_m[12:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [7, 4]


def make_hand_l():
    c = ArtCanvas(16, 15)
    c.fill_capsule((8, 4), (8, 8.8), 3.6, 4.2, GREEN)
    for cx_c in (4.8, 8.0, 11.2):
        c.fill_ellipse(cx_c, 12.2, 1.4, 1.6, PLAST)
    import numpy as np
    open_m = np.zeros((15, 16), dtype=bool)
    open_m[:4, 4:12] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 4]


def make_upper_leg_l():
    c = ArtCanvas(18, 22)
    c.fill_capsule((9, 6), (9, 17), 5.4, 4.8, GREEN)
    c.save_mask("ul")
    c.shade_crescent("ul", GREEN_SH, -1.8, -1.2)
    import numpy as np
    open_m = np.zeros((22, 18), dtype=bool)
    open_m[17:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [9, 6]


def make_lower_leg_l():
    c = ArtCanvas(16, 20)
    c.fill_capsule((8, 5), (8, 16), 4.6, 4.2, GREEN)
    c.save_mask("ll")
    c.shade_crescent("ll", GREEN_SH, -1.6, -1.0)
    import numpy as np
    open_m = np.zeros((20, 16), dtype=bool)
    open_m[:5, :] = True
    open_m[16:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 5]


def make_foot_l():
    c = ArtCanvas(24, 14)
    c.fill_capsule((16, 5), (14, 9.2), 4.0, 3.8, GREEN)
    c.fill_capsule((15, 9.2), (6.5, 9.8), 3.8, 3.4, GREEN)
    c.save_mask("ft")
    c.shade_crescent("ft", GREEN_SH, -1.8, -1.8)
    for tx, ty in [(3.6, 9.4), (6.0, 11.2), (9.0, 11.6)]:
        c.fill_ellipse(tx, ty, 1.5, 1.3, PLAST)
    import numpy as np
    open_m = np.zeros((14, 24), dtype=bool)
    open_m[:5, 11:21] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [16, 5]


def make_tail():
    c = ArtCanvas(26, 18)
    c.fill_spline([(19, 6), (22, 10), (16, 15), (4, 13), (3, 10), (10, 7)], GREEN)
    c.save_mask("t")
    c.shade_crescent("t", GREEN_SH, 2.2, -2.2)
    return c.render(outline=True, outline_mode="4"), [19, 9]


def main():
    body_im, body_pv = make_body()
    neck_im, neck_pv = make_neck()
    head_im, head_pv = make_head_shape()
    eyes = make_eyes()
    mouths = make_mouths()
    tail_im, tail_pv = make_tail()

    ua_l, ua_l_pv = make_upper_arm_l()
    ua_r, ua_r_pv = mirror_part(ua_l, ua_l_pv)
    fa_l, fa_l_pv = make_forearm_l()
    fa_r, fa_r_pv = mirror_part(fa_l, fa_l_pv)
    ha_l, ha_l_pv = make_hand_l()
    ha_r, ha_r_pv = mirror_part(ha_l, ha_l_pv)

    ul_l, ul_l_pv = make_upper_leg_l()
    ul_r, ul_r_pv = mirror_part(ul_l, ul_l_pv)
    ll_l, ll_l_pv = make_lower_leg_l()
    ll_r, ll_r_pv = mirror_part(ll_l, ll_l_pv)
    ft_l, ft_l_pv = make_foot_l()
    ft_r, ft_r_pv = mirror_part(ft_l, ft_l_pv)

    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv, "parent": None,          "at": None},
        {"name": "tail",        "file": "tail.png",        "pivot": tail_pv, "parent": "body",        "at": [12, 46]},
        {"name": "upper_leg_l", "file": "upper_leg_l.png", "pivot": ul_l_pv, "parent": "body",        "at": [22, 50]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png", "pivot": ll_l_pv, "parent": "upper_leg_l", "at": [9, 17]},
        {"name": "foot_l",      "file": "foot_l.png",      "pivot": ft_l_pv, "parent": "lower_leg_l", "at": [8, 16]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png", "pivot": ul_r_pv, "parent": "body",        "at": [42, 50]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png", "pivot": ll_r_pv, "parent": "upper_leg_r", "at": [ul_r.width - 1 - 9, 17]},
        {"name": "foot_r",      "file": "foot_r.png",      "pivot": ft_r_pv, "parent": "lower_leg_r", "at": [ll_r.width - 1 - 8, 16]},
        {"name": "upper_arm_l", "file": "upper_arm_l.png", "pivot": ua_l_pv, "parent": "body",        "at": [8, 22]},
        {"name": "forearm_l",   "file": "forearm_l.png",   "pivot": fa_l_pv, "parent": "upper_arm_l", "at": [8, 14]},
        {"name": "hand_l",      "file": "hand_l.png",      "pivot": ha_l_pv, "parent": "forearm_l",   "at": [7, 12]},
        {"name": "upper_arm_r", "file": "upper_arm_r.png", "pivot": ua_r_pv, "parent": "body",        "at": [56, 22]},
        {"name": "forearm_r",   "file": "forearm_r.png",   "pivot": fa_r_pv, "parent": "upper_arm_r", "at": [ua_r.width - 1 - 8, 14]},
        {"name": "hand_r",      "file": "hand_r.png",      "pivot": ha_r_pv, "parent": "forearm_r",   "at": [fa_r.width - 1 - 7, 12]},
        {"name": "neck",        "file": "neck.png",        "pivot": neck_pv, "parent": "body",        "at": [32, 16]},
        {"name": "head_shape",  "file": "head_shape.png",  "pivot": head_pv, "parent": "neck",        "at": [11, 6]},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": head_pv, "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": head_pv, "parent": "head_shape",  "at": head_pv},
    ]

    images = {
        "body": body_im, "tail": tail_im, "neck": neck_im,
        "upper_leg_l": ul_l, "lower_leg_l": ll_l, "foot_l": ft_l,
        "upper_leg_r": ul_r, "lower_leg_r": ll_r, "foot_r": ft_r,
        "upper_arm_l": ua_l, "forearm_l": fa_l, "hand_l": ha_l,
        "upper_arm_r": ua_r, "forearm_r": fa_r, "hand_r": ha_r,
        "head_shape": head_im, "eyes": eyes["eyes_open.png"], "mouth": mouths["mouth_smile.png"],
    }
    variants = {}
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "tail",
        "upper_leg_l", "lower_leg_l", "foot_l",
        "upper_leg_r", "lower_leg_r", "foot_r",
        "upper_arm_l", "forearm_l", "hand_l",
        "upper_arm_r", "forearm_r", "hand_r",
        "body",
        "neck", "head_shape", "eyes", "mouth",
    ]
    rig = {
        "note": "Upright storybook band turtle rig with domed tortoiseshell, plastron, mirrored articulated limbs, planted 2-bone IK legs, and modular face layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1600, "root": [0, 0], "a": {"neck": -2, "head_shape": -2, "upper_arm_l": 16, "forearm_l": -26, "upper_arm_r": -16, "forearm_r": 26, "tail": -5}},
                {"ms": 1600, "root": [0, 3], "a": {"neck": 2,  "head_shape": 3,  "upper_arm_l": 22, "forearm_l": -34, "upper_arm_r": -22, "forearm_r": 34, "tail": 5}},
            ],
            "play": [
                {"ms": 320, "root": [-2, 4], "a": {"body": -3, "neck": -4, "head_shape": 6,  "upper_arm_l": 34, "forearm_l": -38, "upper_arm_r": -20, "forearm_r": 28, "tail": 10}},
                {"ms": 320, "root": [2, 4],  "a": {"body": 3,  "neck": 4,  "head_shape": -6, "upper_arm_l": 20, "forearm_l": -28, "upper_arm_r": -34, "forearm_r": 38, "tail": -10}},
            ],
            "dance": [
                {"ms": 240, "root": [-4, 5], "a": {"body": -5, "neck": -6, "head_shape": 8,  "upper_arm_l": 52, "forearm_l": -30, "upper_arm_r": -26, "forearm_r": 34, "tail": 14}},
                {"ms": 220, "root": [0, -3], "a": {"body": 0,  "neck": 0,  "head_shape": 0,  "upper_arm_l": 44, "forearm_l": -22, "upper_arm_r": -44, "forearm_r": 22, "tail": 0}},
                {"ms": 240, "root": [4, 5],  "a": {"body": 5,  "neck": 6,  "head_shape": -8, "upper_arm_l": 26, "forearm_l": -34, "upper_arm_r": -52, "forearm_r": 30, "tail": -14}},
                {"ms": 220, "root": [0, -3], "a": {"body": 0,  "neck": 0,  "head_shape": 0,  "upper_arm_l": 44, "forearm_l": -22, "upper_arm_r": -44, "forearm_r": 22, "tail": 0}},
            ],
        },
    }
    hw, hh = head_im.size
    face_meta = {
        "head_shape": {"file": "head_shape.png", "canvas": [hw, hh], "pivot": head_pv},
        "layers": {
            "eyes": {
                "canvas": [hw, hh], "pivot": head_pv, "default": "open",
                "frames": {"open": "eyes_open.png", "blink": "eyes_blink.png",
                           "happy": "eyes_happy.png", "surprised": "eyes_surprised.png"},
            },
            "mouth": {
                "canvas": [hw, hh], "pivot": head_pv, "default": "smile",
                "frames": {"smile": "mouth_smile.png", "sing": "mouth_sing.png",
                           "happy": "mouth_happy.png", "sleepy": "mouth_sleepy.png"},
            },
        },
        "expressions": {
            "neutral":   {"eyes": "open",      "mouth": "smile"},
            "blink":     {"eyes": "blink",     "mouth": "smile"},
            "happy":     {"eyes": "happy",     "mouth": "happy"},
            "sing":      {"eyes": "open",      "mouth": "sing"},
            "surprised": {"eyes": "surprised", "mouth": "sing"},
            "sleepy":    {"eyes": "blink",     "mouth": "sleepy"},
        },
    }
    save_rig(OUT, rig, images, variants=variants, face_meta=face_meta)


if __name__ == "__main__":
    main()
