#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The frog's storybook pixel-art rig: assets/purplemonkey/rig/frog/

  tools/make_rig_frog.py

Chunky, wide-headed charismatic upright storybook band frog (~118px tall) matching
PurpleMonkey's original four pets. Features wide joyful frog head with integrated eye domes,
plump spotted emerald body with broad cream belly, properly mirrored articulated 3-part arms
with webbed hands, 2-bone planted IK frog legs with big webbed feet, and modular face layers.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import (ArtCanvas, INK, compute_feet, make_cat_eyes,
                         make_catdog_mouths, mirror_part, save_rig)

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/frog"

# Cozy storybook meadow-sage frog palette matching Cat & Dog's warm gouache tones
GREEN     = (102, 168, 96)    # warm meadow green (no neon lime!)
GREEN_SH  = (76, 134, 72)     # subtle edge shadow
GREEN_DK  = (58, 106, 56)     # gentle flank spots
CREAM     = (242, 238, 212)   # warm Cat/Dog cream belly & chin
CREAM_SH  = (216, 210, 182)   # subtle belly edge shade
AMBER     = (226, 160, 60)    # warm Cat-v4 amber iris
AMBER_HI  = (246, 208, 114)   # iris highlight
MOUTH_IN  = (96, 38, 46)      # soft dark mouth interior
TONGUE    = (210, 124, 120)   # muted rose tongue
WHITE     = (252, 250, 246)


def make_body():
    """Slimmer upright pear-shaped storybook frog body matching Cat & Dog's proportions."""
    c = ArtCanvas(54, 58)
    torso = [
        (27, 5), (37, 9), (44, 20), (47, 34), (44, 47),
        (37, 54), (27, 56), (17, 54), (10, 47), (7, 34), (10, 20), (17, 9)
    ]
    c.fill_spline(torso, GREEN)
    c.save_mask("body")
    c.shade_crescent("body", GREEN_SH, -2.0, -2.0)
    # Clean flat warm-cream Cat-style belly
    belly = [
        (27, 14), (37, 18), (41, 32), (37, 47),
        (27, 53), (17, 47), (13, 32), (17, 18)
    ]
    c.fill_spline(belly, CREAM, clip="body")
    c.fill_ellipse(27, 52, 13, 3.8, CREAM_SH, clip="body")
    for sx, sy, rx, ry in [(11, 24, 2.8, 2.2), (43, 24, 2.8, 2.2),
                           (12, 38, 2.6, 2.0), (42, 38, 2.6, 2.0)]:
        c.fill_ellipse(sx, sy, rx, ry, GREEN_DK, clip="body")
    return c.render(outline=True, outline_mode="smooth"), [27, 36]


def make_head_shape():
    """Cute compact Cat/Dog-proportioned frog head with cozy close-set eye bumps & cream chin."""
    c = ArtCanvas(56, 48)
    head = [
        (16, 8), (22, 9), (25, 14), (28, 15), (31, 14),
        (34, 9), (40, 8), (45, 13), (47, 21), (50, 29),
        (48, 38), (40, 44), (28, 46), (16, 44), (8, 38),
        (6, 29), (9, 21), (11, 13)
    ]
    c.fill_spline(head, GREEN)
    c.save_mask("head")
    c.shade_crescent("head", GREEN_SH, -2.0, -2.0)
    # Cozy warm cream muzzle/chin patch matching Cat's lower face (NO pink blush ovals!)
    c.fill_ellipse(28, 37, 17, 9.0, CREAM, clip="head")
    return c.render(outline=True, outline_mode="smooth"), [28, 41]


def make_eyes():
    """Cat-v4 warm amber close-set eyes nestled snugly in the frog's gentle eye domes."""
    return make_cat_eyes(56, 48, lx=19.0, rx=37.0, ey=17.5, iris=AMBER, iris_hi=AMBER_HI, white=WHITE, scale=0.95)


def make_noses():
    W, H = 56, 48
    out = {}
    for name, dy in [("nose_neutral.png", 0.0), ("nose_scrunch.png", -1.0), ("nose_tilt.png", -0.5)]:
        c = ArtCanvas(W, H)
        c.fill_ellipse(25.5, 27.5 + dy, 1.1, 0.9, INK)
        c.fill_ellipse(30.5, 27.5 + dy, 1.1, 0.9, INK)
        out[name] = c.render(outline=False)
    return out


def make_mouths():
    """Exact Cat/Dog tiny dainty mouths centered neatly on the warm cream chin."""
    return make_catdog_mouths(56, 48, cx=28.0, cy=33.5, tongue=TONGUE, mouth_in=MOUTH_IN)


def make_upper_arm_l():
    c = ArtCanvas(15, 20)
    c.fill_capsule((7.5, 5), (7.5, 15), 4.0, 3.6, GREEN)
    c.save_mask("a")
    c.shade_crescent("a", GREEN_SH, -1.6, -1.0)
    import numpy as np
    open_m = np.zeros((20, 15), dtype=bool)
    open_m[15:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [7, 5]


def make_forearm_l():
    c = ArtCanvas(14, 18)
    c.fill_capsule((7, 4.5), (7, 13.5), 3.5, 3.2, GREEN)
    c.save_mask("f")
    c.shade_crescent("f", GREEN_SH, -1.5, -1.0)
    import numpy as np
    open_m = np.zeros((18, 14), dtype=bool)
    open_m[:5, :] = True
    open_m[14:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [7, 5]


def make_hand_l():
    c = ArtCanvas(18, 16)
    c.fill_capsule((9, 4), (9, 8.5), 3.2, 3.6, GREEN)
    for tx, ty in [(4.2, 12.2), (9.0, 13.8), (13.8, 12.2)]:
        c.fill_capsule((9, 8.2), (tx, ty), 1.8, 1.8, GREEN)
    import numpy as np
    open_m = np.zeros((16, 18), dtype=bool)
    open_m[:4, 5:13] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [9, 4]


def make_upper_leg_l():
    c = ArtCanvas(22, 28)
    c.fill_capsule((12, 7), (10, 21), 6.4, 5.2, GREEN)
    c.save_mask("ul")
    c.shade_crescent("ul", GREEN_SH, -2.0, -1.5)
    import numpy as np
    open_m = np.zeros((28, 22), dtype=bool)
    open_m[21:, :] = True
    return c.render(outline=True, outline_mode="smooth", open_outline_mask=open_m), [12, 7]


def make_lower_leg_l():
    c = ArtCanvas(16, 26)
    c.fill_capsule((8, 5), (8, 21), 4.6, 3.8, GREEN)
    c.save_mask("ll")
    c.shade_crescent("ll", GREEN_SH, -1.8, -1.0)
    import numpy as np
    open_m = np.zeros((26, 16), dtype=bool)
    open_m[:5, :] = True
    open_m[21:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 5]


def make_foot_l():
    c = ArtCanvas(28, 15)
    c.fill_capsule((19, 5), (17, 10.2), 3.8, 3.4, GREEN)
    web = [(20, 10.8), (14, 7.6), (4, 8.6), (3, 12.2), (18, 12.8)]
    c.fill_spline(web, GREEN_SH)
    for tx, ty in [(4.8, 8.8), (4.0, 11.2), (8.5, 12.2)]:
        c.fill_capsule((16, 10.2), (tx, ty), 2.1, 1.9, GREEN)
    import numpy as np
    open_m = np.zeros((15, 28), dtype=bool)
    open_m[:5, 14:24] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [19, 5]


def main():
    body_im, body_pv = make_body()
    head_im, head_pv = make_head_shape()
    eyes = make_eyes()
    noses = make_noses()
    mouths = make_mouths()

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
        {"name": "upper_leg_l", "file": "upper_leg_l.png", "pivot": ul_l_pv, "parent": "body",        "at": [16, 46]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png", "pivot": ll_l_pv, "parent": "upper_leg_l", "at": [10, 21]},
        {"name": "foot_l",      "file": "foot_l.png",      "pivot": ft_l_pv, "parent": "lower_leg_l", "at": [8, 21]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png", "pivot": ul_r_pv, "parent": "body",        "at": [38, 46]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png", "pivot": ll_r_pv, "parent": "upper_leg_r", "at": [ul_r.width - 1 - 10, 21]},
        {"name": "foot_r",      "file": "foot_r.png",      "pivot": ft_r_pv, "parent": "lower_leg_r", "at": [ll_r.width - 1 - 8, 21]},
        {"name": "upper_arm_l", "file": "upper_arm_l.png", "pivot": ua_l_pv, "parent": "body",        "at": [9, 17]},
        {"name": "forearm_l",   "file": "forearm_l.png",   "pivot": fa_l_pv, "parent": "upper_arm_l", "at": [7, 15]},
        {"name": "hand_l",      "file": "hand_l.png",      "pivot": ha_l_pv, "parent": "forearm_l",   "at": [7, 13]},
        {"name": "upper_arm_r", "file": "upper_arm_r.png", "pivot": ua_r_pv, "parent": "body",        "at": [45, 17]},
        {"name": "forearm_r",   "file": "forearm_r.png",   "pivot": fa_r_pv, "parent": "upper_arm_r", "at": [ua_r.width - 1 - 7, 15]},
        {"name": "hand_r",      "file": "hand_r.png",      "pivot": ha_r_pv, "parent": "forearm_r",   "at": [fa_r.width - 1 - 7, 13]},
        {"name": "head_shape",  "file": "head_shape.png",  "pivot": head_pv, "parent": "body",        "at": [27, 12]},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": head_pv, "parent": "head_shape",  "at": head_pv},
        {"name": "nose",        "file": "nose_neutral.png","pivot": head_pv, "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": head_pv, "parent": "head_shape",  "at": head_pv},
    ]

    images = {
        "body": body_im,
        "upper_leg_l": ul_l, "lower_leg_l": ll_l, "foot_l": ft_l,
        "upper_leg_r": ul_r, "lower_leg_r": ll_r, "foot_r": ft_r,
        "upper_arm_l": ua_l, "forearm_l": fa_l, "hand_l": ha_l,
        "upper_arm_r": ua_r, "forearm_r": fa_r, "hand_r": ha_r,
        "head_shape": head_im, "eyes": eyes["eyes_open.png"],
        "nose": noses["nose_neutral.png"], "mouth": mouths["mouth_smile.png"],
    }
    variants = {}
    variants.update(eyes)
    variants.update(noses)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "upper_leg_l", "lower_leg_l", "foot_l",
        "upper_leg_r", "lower_leg_r", "foot_r",
        "upper_arm_l", "forearm_l", "hand_l",
        "upper_arm_r", "forearm_r", "hand_r",
        "body",
        "head_shape", "eyes", "nose", "mouth",
    ]
    rig = {
        "note": "Storybook band frog rig with mirrored articulated limbs, planted 2-bone IK legs, and modular facial layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1100, "root": [0, 2], "a": {"head_shape": -2, "upper_arm_l": 20, "forearm_l": -32, "upper_arm_r": -20, "forearm_r": 32}},
                {"ms": 1100, "root": [0, 5], "a": {"head_shape": 2,  "upper_arm_l": 26, "forearm_l": -40, "upper_arm_r": -26, "forearm_r": 40}},
            ],
            "play": [
                {"ms": 240, "root": [-2, 7], "a": {"body": -4, "head_shape": 5, "upper_arm_l": 40, "forearm_l": -48, "upper_arm_r": -24, "forearm_r": 34}},
                {"ms": 240, "root": [2, 3],  "a": {"body": 4,  "head_shape": -5,"upper_arm_l": 24, "forearm_l": -34, "upper_arm_r": -40, "forearm_r": 48}},
            ],
            "dance": [
                {"ms": 180, "root": [-4, 8],  "a": {"body": -6, "head_shape": 6, "upper_arm_l": 58, "forearm_l": -35, "upper_arm_r": -30, "forearm_r": 40}},
                {"ms": 180, "root": [0, -10], "a": {"body": 0,  "head_shape": 0, "upper_arm_l": 68, "forearm_l": -24, "upper_arm_r": -68, "forearm_r": 24}},
                {"ms": 180, "root": [4, 8],   "a": {"body": 6,  "head_shape": -6,"upper_arm_l": 30, "forearm_l": -40, "upper_arm_r": -58, "forearm_r": 35}},
                {"ms": 180, "root": [0, -10], "a": {"body": 0,  "head_shape": 0, "upper_arm_l": 68, "forearm_l": -24, "upper_arm_r": -68, "forearm_r": 24}},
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
            "nose": {
                "canvas": [hw, hh], "pivot": head_pv, "default": "neutral",
                "frames": {"neutral": "nose_neutral.png", "scrunch": "nose_scrunch.png", "tilt": "nose_tilt.png"},
            },
            "mouth": {
                "canvas": [hw, hh], "pivot": head_pv, "default": "smile",
                "frames": {"smile": "mouth_smile.png", "sing": "mouth_sing.png",
                           "happy": "mouth_happy.png", "sleepy": "mouth_sleepy.png"},
            },
        },
        "expressions": {
            "neutral":   {"eyes": "open",      "nose": "neutral", "mouth": "smile"},
            "blink":     {"eyes": "blink",     "nose": "neutral", "mouth": "smile"},
            "happy":     {"eyes": "happy",     "nose": "scrunch", "mouth": "happy"},
            "sing":      {"eyes": "open",      "nose": "neutral", "mouth": "sing"},
            "surprised": {"eyes": "surprised", "nose": "tilt",    "mouth": "sing"},
            "sleepy":    {"eyes": "blink",     "nose": "neutral", "mouth": "sleepy"},
        },
    }
    save_rig(OUT, rig, images, variants=variants, face_meta=face_meta)


if __name__ == "__main__":
    main()
