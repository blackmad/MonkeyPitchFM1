#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The bird's storybook pixel-art rig: assets/purplemonkey/rig/bird/

  tools/make_rig_bird_pixel.py

Plump golden-yellow songbird matching PurpleMonkey's storybook ink style (~118px tall),
inspired by assets/purplemonkey/concept/bird-friend-midnight.png. Features articulated
2-bone planted legs, snugly tucked feathered wings with circular shoulder overlap,
prominent upturned fanned tail feathers, and modular face layers (eyes + expressive beak).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import (ArtCanvas, INK, add_tufts, compute_feet, make_dog_eyes,
                         mirror_part, save_rig)

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/bird"

# Cozy storybook gouache songbird palette matching Cat & Dog (clean flat colors, subtle edge shade)
GOLD      = (238, 198, 92)    # warm buttercup gold
GOLD_SH   = (208, 162, 66)    # subtle warm ochre edge shadow
GOLD_DK   = (172, 126, 48)    # feather detail
CORAL     = (224, 134, 92)    # soft muted robin-peach breast
CREAM     = (248, 240, 220)   # warm storybook cream belly (matching Cat/Dog)
CREAM_SH  = (226, 214, 190)   # subtle belly edge shade
BEAK      = (232, 148, 64)    # warm apricot-gold beak
BEAK_DK   = (186, 104, 44)    # beak shade / legs
MOUTH_IN  = (104, 42, 48)     # soft dark mouth interior
TONGUE    = (212, 126, 122)   # muted rose tongue (matching Cat/Dog)
WHITE     = (252, 250, 246)   # crisp eye sparkle


def make_body():
    """Slimmer, fluffy tufted pear-shaped songbird torso matching Cat & Dog's cozy silhouette."""
    c = ArtCanvas(56, 60)
    torso = [
        (28, 6), (38, 10), (45, 22), (48, 36), (45, 48),
        (37, 55), (28, 57), (19, 55), (11, 48), (8, 36), (11, 22), (18, 10)
    ]
    c.fill_spline(torso, GOLD)
    # Organic Cat/Dog-style fluffy feather tufts along sides & bottom
    add_tufts(c, [
        (10, 32, 6, 35, 2.2), (10, 42, 6, 45, 2.2),
        (46, 32, 50, 35, 2.2), (46, 42, 50, 45, 2.2),
        (20, 54, 18, 58, 2.2), (36, 54, 38, 58, 2.2),
    ], GOLD)
    c.save_mask("body")
    c.shade_crescent("body", GOLD_SH, -2.0, -2.0)
    # Soft peach-coral breast patch
    breast = [
        (28, 13), (37, 16), (41, 26), (39, 36),
        (28, 40), (17, 36), (15, 26), (19, 16)
    ]
    c.fill_spline(breast, CORAL, clip="body")
    # Warm cream lower belly (clean flat storybook style)
    belly = [
        (28, 32), (37, 34), (41, 43), (37, 52),
        (28, 55), (19, 52), (15, 43), (19, 34)
    ]
    c.fill_spline(belly, CREAM, clip="body")
    c.fill_ellipse(28, 54, 12, 3.5, CREAM_SH, clip="body")
    return c.render(outline=True, outline_mode="smooth"), [28, 39]


def make_head_shape():
    """Fluffy Cat/Dog-proportioned songbird head with organic crown & cheek feather tufts."""
    c = ArtCanvas(54, 50)
    head = [
        (27, 11), (37, 12), (44, 19), (46, 29), (44, 39),
        (36, 45), (27, 46), (18, 45), (10, 39), (8, 29), (10, 19), (17, 12)
    ]
    c.fill_spline(head, GOLD)
    # Fluffy organic crown tuft & Cat/Dog-style cheek tufts (NO pink blush circles!)
    add_tufts(c, [
        (24, 12, 20, 4, 2.6), (27, 11, 28, 2, 2.8), (30, 12, 35, 5, 2.6),
        (9, 27, 4, 28, 2.4), (9, 33, 5, 36, 2.4),
        (45, 27, 50, 28, 2.4), (45, 33, 49, 36, 2.4),
    ], GOLD)
    c.save_mask("head")
    c.shade_crescent("head", GOLD_SH, -2.0, -2.0)
    # Soft warm cream face/chin patch like Cat's cozy cream muzzle
    c.fill_ellipse(27, 36, 12.5, 9.5, CREAM, clip="head")
    return c.render(outline=True, outline_mode="smooth"), [27, 42]


def make_eyes():
    """Dog-style close-set glossy dark eyes + delicate brows aligned to head_shape (54x50)."""
    return make_dog_eyes(54, 50, lx=20.0, rx=34.0, ey=24.5, white=WHITE)


def make_mouths():
    """Dainty Cat/Dog-scale tiny songbird beaks aligned to head_shape (54x50)."""
    W, H = 54, 50
    cx, cy = 27.0, 32.0
    out = {}

    # smile: tiny dainty closed beak (8px wide, matching Cat/Dog tiny mouth scale!)
    c = ArtCanvas(W, H)
    upper = [(cx - 4.0, cy), (cx, cy - 2.8), (cx + 4.0, cy), (cx, cy + 2.2)]
    c.fill_spline(upper, BEAK)
    c.stroke_spline([(cx - 3.4, cy + 0.2), (cx, cy + 1.3), (cx + 3.4, cy + 0.2)], INK, width=1.1)
    out["mouth_smile.png"] = c.render(outline=True, outline_mode="4")

    # sing: tiny cute 5px parted chirping beak
    c = ArtCanvas(W, H)
    c.fill_ellipse(cx, cy + 1.6, 2.3, 2.3, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.5, 1.5, 1.0, TONGUE)
    c.stroke_spline([(cx - 2.8, cy + 0.6), (cx, cy + 4.0), (cx + 2.8, cy + 0.6)], BEAK_DK, width=1.4)
    up = [(cx - 4.0, cy + 0.1), (cx, cy - 3.0), (cx + 4.0, cy + 0.1), (cx, cy - 0.5)]
    c.fill_spline(up, BEAK)
    out["mouth_sing.png"] = c.render(outline=True, outline_mode="4")

    # happy: sweet small joyful chirping beak
    c = ArtCanvas(W, H)
    c.fill_ellipse(cx, cy + 1.5, 2.9, 2.1, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.4, 1.8, 1.0, TONGUE)
    c.stroke_spline([(cx - 3.2, cy + 0.5), (cx, cy + 3.7), (cx + 3.2, cy + 0.5)], BEAK, width=1.4)
    up = [(cx - 4.2, cy), (cx, cy - 3.2), (cx + 4.2, cy), (cx, cy - 0.6)]
    c.fill_spline(up, BEAK)
    out["mouth_happy.png"] = c.render(outline=True, outline_mode="4")

    # sleepy: tiny calm closed beak
    c = ArtCanvas(W, H)
    up = [(cx - 3.4, cy + 0.4), (cx, cy - 2.0), (cx + 3.4, cy + 0.4), (cx, cy + 1.8)]
    c.fill_spline(up, BEAK)
    out["mouth_sleepy.png"] = c.render(outline=True, outline_mode="4")
    return out


def make_wing_l():
    """Flat storybook feathered wing with subtle edge shade & feather notches."""
    c = ArtCanvas(26, 38)
    wing = [
        (18, 5), (23, 9), (22, 19), (17, 29),
        (11, 35), (6, 35), (4, 29), (6, 20), (10, 12), (14, 6)
    ]
    c.fill_spline(wing, GOLD)
    c.save_mask("w")
    c.shade_crescent("w", GOLD_SH, 2.0, -2.0)
    c.stroke_spline([(14, 20), (8, 25), (5, 26)], GOLD_DK, width=1.4, clip="w")
    c.stroke_spline([(16, 25), (10, 30), (6, 31)], GOLD_DK, width=1.4, clip="w")
    return c.render(outline=True, outline_mode="smooth"), [18, 10]


def make_tail():
    """Charming upturned fanned songbird tail in flat storybook style."""
    c = ArtCanvas(32, 28)
    f1 = [(26, 19), (15, 22), (4, 19), (7, 13), (22, 14)]
    f2 = [(25, 17), (13, 15), (3, 9), (8, 5), (23, 12)]
    f3 = [(26, 15), (17, 8), (11, 2), (17, 2), (25, 12)]
    c.fill_spline(f1, GOLD_SH)
    c.fill_spline(f2, GOLD)
    c.fill_spline(f3, GOLD)
    c.fill_circle(25, 17, 5.2, GOLD)
    return c.render(outline=True, outline_mode="smooth"), [25, 17]


def make_upper_leg_l():
    c = ArtCanvas(16, 20)
    c.fill_capsule((8, 6), (8, 14), 5.0, 3.6, GOLD)
    c.save_mask("u")
    c.shade_crescent("u", GOLD_SH, -1.6, -1.4)
    return c.render(outline=True, outline_mode="4"), [8, 6]


def make_lower_leg_l():
    c = ArtCanvas(12, 22)
    c.fill_capsule((6, 4), (6, 18), 2.4, 2.2, BEAK)
    c.save_mask("l")
    c.shade_crescent("l", BEAK_DK, -1.4, 0)
    import numpy as np
    open_m = np.zeros((22, 12), dtype=bool)
    open_m[18:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [6, 4]


def make_foot_l():
    c = ArtCanvas(24, 13)
    c.fill_capsule((15, 4), (13, 9.0), 2.6, 2.4, BEAK)
    c.fill_capsule((15, 8.4), (20, 9.2), 1.8, 1.4, BEAK_DK)
    c.fill_capsule((13, 8.4), (4, 9.0), 2.0, 1.5, BEAK)
    c.fill_capsule((13, 8.6), (7, 10.8), 1.9, 1.5, BEAK)
    c.fill_capsule((13, 8.8), (11, 11.2), 1.8, 1.4, BEAK)
    import numpy as np
    open_m = np.zeros((13, 24), dtype=bool)
    open_m[:4, 11:19] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [15, 4]


def main():
    body_im, body_pv = make_body()
    head_im, head_pv = make_head_shape()
    eyes = make_eyes()
    mouths = make_mouths()
    wing_l_im, wing_l_pv = make_wing_l()
    wing_r_im, wing_r_pv = mirror_part(wing_l_im, wing_l_pv)
    tail_im, tail_pv = make_tail()
    ul_l_im, ul_l_pv = make_upper_leg_l()
    ul_r_im, ul_r_pv = mirror_part(ul_l_im, ul_l_pv)
    ll_l_im, ll_l_pv = make_lower_leg_l()
    ll_r_im, ll_r_pv = mirror_part(ll_l_im, ll_l_pv)
    ft_l_im, ft_l_pv = make_foot_l()
    ft_r_im, ft_r_pv = mirror_part(ft_l_im, ft_l_pv)

    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv,   "parent": None,          "at": None},
        {"name": "tail",        "file": "tail.png",        "pivot": tail_pv,   "parent": "body",        "at": [12, 41]},
        {"name": "upper_leg_l", "file": "upper_leg_l.png", "pivot": ul_l_pv,   "parent": "body",        "at": [20, 50]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png", "pivot": ll_l_pv,   "parent": "upper_leg_l", "at": [8, 14]},
        {"name": "foot_l",      "file": "foot_l.png",      "pivot": ft_l_pv,   "parent": "lower_leg_l", "at": [6, 18]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png", "pivot": ul_r_pv,   "parent": "body",        "at": [36, 50]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png", "pivot": ll_r_pv,   "parent": "upper_leg_r", "at": [ul_r_im.width - 1 - 8, 14]},
        {"name": "foot_r",      "file": "foot_r.png",      "pivot": ft_r_pv,   "parent": "lower_leg_r", "at": [ll_r_im.width - 1 - 6, 18]},
        {"name": "arm_l",       "file": "arm_l.png",       "pivot": wing_l_pv, "parent": "body",        "at": [12, 22]},
        {"name": "arm_r",       "file": "arm_r.png",       "pivot": wing_r_pv, "parent": "body",        "at": [44, 22]},
        {"name": "head_shape",  "file": "head_shape.png",  "pivot": head_pv,   "parent": "body",        "at": [28, 13]},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
    ]

    images = {
        "body": body_im, "tail": tail_im,
        "upper_leg_l": ul_l_im, "lower_leg_l": ll_l_im, "foot_l": ft_l_im,
        "upper_leg_r": ul_r_im, "lower_leg_r": ll_r_im, "foot_r": ft_r_im,
        "arm_l": wing_l_im, "arm_r": wing_r_im,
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
        "arm_l", "arm_r",
        "body",
        "head_shape", "eyes", "mouth",
    ]
    rig = {
        "note": "Golden songbird storybook pixel-art rig with planted 2-bone legs and modular face layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1100, "root": [0, 0], "a": {"head_shape": -3, "arm_l": 4, "arm_r": -4, "tail": -5}},
                {"ms": 1100, "root": [0, 2], "a": {"head_shape": 3, "arm_l": 9, "arm_r": -9, "tail": 6}},
            ],
            "play": [
                {"ms": 220, "root": [-2, 3], "a": {"body": -4, "head_shape": 6, "arm_l": 34, "arm_r": -14, "tail": 14}},
                {"ms": 220, "root": [2, 3],  "a": {"body": 4, "head_shape": -6, "arm_l": 14, "arm_r": -34, "tail": -14}},
            ],
            "dance": [
                {"ms": 180, "root": [-4, 4], "a": {"body": -7, "head_shape": 5, "arm_l": 56, "arm_r": -42, "tail": 18}},
                {"ms": 160, "root": [0, -7], "a": {"body": 0, "head_shape": 0, "arm_l": 48, "arm_r": -48, "tail": 0}},
                {"ms": 180, "root": [4, 4],  "a": {"body": 7, "head_shape": -5, "arm_l": 42, "arm_r": -56, "tail": -18}},
                {"ms": 160, "root": [0, -7], "a": {"body": 0, "head_shape": 0, "arm_l": 48, "arm_r": -48, "tail": 0}},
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
