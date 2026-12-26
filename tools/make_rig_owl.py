#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The owl's storybook pixel-art rig: assets/purplemonkey/rig/owl/

  tools/make_rig_owl.py

Plush storybook night owl (~120px tall) with rich chestnut plumage, scalloped cream belly,
heart-shaped facial disc, cleanly tucked separate feathered wings (no duplicate body wings!),
independent animated ear tufts (ear_l/ear_r with relaxed/perk/droop/flick), articulated
2-bone planted legs with golden talons, and modular eyes + expressive hooting beak.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import (ArtCanvas, INK, add_tufts, compute_feet, make_cat_eyes,
                         mirror_part, save_rig)

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/owl"

# Cozy storybook owl palette matching Cat & Dog's warm matte gouache look
CHESTNUT  = (146, 102, 68)
CARAMEL   = (184, 138, 96)
COCOA     = (108, 72, 46)
ESPRESSO  = (76, 48, 32)
CREAM     = (246, 236, 214)
CREAM_SH  = (222, 208, 182)
GOLD      = (242, 194, 88)
AMBER     = (216, 146, 52)
AMBER_DK  = (174, 102, 34)
MOUTH_IN  = (98, 40, 48)
TONGUE    = (210, 124, 120)
WHITE     = (252, 250, 246)


def make_body():
    """Cozy tufted owl torso matching Cat & Dog's slimmer pear silhouette."""
    c = ArtCanvas(56, 62)
    torso = [
        (28, 6), (39, 10), (47, 22), (49, 36), (46, 50),
        (38, 57), (28, 59), (18, 57), (10, 50), (7, 36), (9, 22), (17, 10)
    ]
    c.fill_spline(torso, CHESTNUT)
    add_tufts(c, [
        (9, 30, 5, 33, 2.2), (9, 42, 5, 45, 2.2),
        (47, 30, 51, 33, 2.2), (47, 42, 51, 45, 2.2),
    ], CHESTNUT)
    c.save_mask("body")
    c.shade_crescent("body", COCOA, -2.0, -2.0)
    belly = [
        (28, 15), (38, 20), (41, 34), (38, 50),
        (28, 55), (18, 50), (15, 34), (18, 20)
    ]
    c.fill_spline(belly, CREAM, clip="body")
    c.fill_ellipse(28, 54, 12, 3.8, CREAM_SH, clip="body")
    for row, y in enumerate([25, 33, 41, 48]):
        xs = [22, 28, 34] if row % 2 == 0 else [25, 31]
        for fx in xs:
            c.stroke_spline([(fx - 2.8, y), (fx, y + 2.0), (fx + 2.8, y)], CHESTNUT, width=1.4, clip="body")
    return c.render(outline=True, outline_mode="smooth"), [28, 41]


def make_head_shape():
    """Fluffy tufted Cat/Dog-style owl head with cozy cream heart facial disc (no blush circles!)."""
    c = ArtCanvas(56, 48)
    head = [
        (28, 7), (39, 9), (47, 17), (49, 28), (46, 39),
        (38, 45), (28, 46), (18, 45), (10, 39), (7, 28), (9, 17), (17, 9)
    ]
    c.fill_spline(head, CHESTNUT)
    add_tufts(c, [
        (8, 26, 4, 28, 2.4), (9, 33, 5, 36, 2.2),
        (48, 26, 52, 28, 2.4), (47, 33, 51, 36, 2.2),
        (25, 8, 24, 4, 2.0), (31, 8, 32, 4, 2.0),
    ], CHESTNUT)
    c.save_mask("head")
    c.shade_crescent("head", COCOA, -2.0, -2.0)
    # Soft heart-shaped warm cream facial disc
    c.fill_ellipse(20.0, 26.5, 11.2, 10.6, CREAM, clip="head")
    c.fill_ellipse(36.0, 26.5, 11.2, 10.6, CREAM, clip="head")
    c.fill_ellipse(28.0, 32.0, 11.5, 8.6, CREAM, clip="head")
    # Gentle V-brow between the eyes
    c.fill_poly([(20, 10), (36, 10), (28, 19)], CHESTNUT, clip="head")
    return c.render(outline=True, outline_mode="smooth"), [28, 41]


def make_ear_tufts():
    W, H = 28, 28
    pv_l = [19, 20]
    out_l, out_r = {}, {}
    shapes = {
        "relaxed": [(20, 22), (12, 19), (5, 9),  (10, 7),  (18, 14), (22, 19)],
        "perk":    [(20, 22), (13, 17), (8, 4),  (13, 4),  (19, 13), (22, 19)],
        "droop":   [(20, 22), (12, 21), (4, 16), (7, 12),  (15, 15), (22, 19)],
        "flick":   [(20, 22), (11, 18), (4, 6),  (9, 5),   (18, 13), (22, 19)],
    }
    for state, pts in shapes.items():
        c = ArtCanvas(W, H)
        c.fill_spline(pts, COCOA)
        c.save_mask("e")
        c.shade_crescent("e", CARAMEL, 2.0, 2.0)
        im_l = c.render(outline=True, outline_mode="4")
        im_r, pv_r = mirror_part(im_l, pv_l)
        out_l[f"ear_l_{state}.png"] = im_l
        out_r[f"ear_r_{state}.png"] = im_r
    return out_l, pv_l, out_r, pv_r


def make_eyes():
    """Cat-v4-style warm golden owl eyes — close-set, soft, and adorable (never glaring!)."""
    return make_cat_eyes(56, 48, lx=20.0, rx=36.0, ey=25.0, iris=AMBER, iris_hi=GOLD, white=WHITE, scale=1.08)


def make_mouths():
    """Tiny dainty owl beak matching Cat & Dog's delicate mouth scale."""
    W, H = 56, 48
    cx, cy = 28.0, 32.5
    out = {}

    # smile: tiny neat diamond beak
    c = ArtCanvas(W, H)
    bk = [(cx - 3.3, cy - 1.4), (cx, cy - 3.0), (cx + 3.3, cy - 1.4),
          (cx + 2.0, cy + 1.4), (cx, cy + 3.6), (cx - 2.0, cy + 1.4)]
    c.fill_spline(bk, AMBER)
    c.save_mask("b")
    c.fill_ellipse(cx, cy - 1.0, 2.0, 1.0, GOLD, clip="b")
    out["mouth_smile.png"] = c.render(outline=True, outline_mode="4")

    # sing: tiny gentle "hoo" beak
    c = ArtCanvas(W, H)
    c.fill_ellipse(cx, cy + 1.4, 2.4, 2.2, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.2, 1.5, 0.9, TONGUE)
    c.stroke_spline([(cx - 2.6, cy + 0.7), (cx, cy + 3.8), (cx + 2.6, cy + 0.7)], AMBER_DK, width=1.4)
    up = [(cx - 3.6, cy - 0.8), (cx, cy - 3.4), (cx + 3.6, cy - 0.8), (cx, cy + 0.5)]
    c.fill_spline(up, AMBER)
    out["mouth_sing.png"] = c.render(outline=True, outline_mode="4")

    # happy: sweet small joyful hoot
    c = ArtCanvas(W, H)
    c.fill_ellipse(cx, cy + 1.2, 2.8, 1.9, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.0, 1.6, 0.9, TONGUE)
    c.stroke_spline([(cx - 2.8, cy + 0.6), (cx, cy + 3.4), (cx + 2.8, cy + 0.6)], AMBER, width=1.4)
    up = [(cx - 3.8, cy - 1.0), (cx, cy - 3.4), (cx + 3.8, cy - 1.0), (cx, cy + 0.3)]
    c.fill_spline(up, AMBER)
    out["mouth_happy.png"] = c.render(outline=True, outline_mode="4")

    # sleepy
    c = ArtCanvas(W, H)
    bk = [(cx - 3.0, cy - 0.8), (cx, cy - 2.4), (cx + 3.0, cy - 0.8), (cx, cy + 3.0)]
    c.fill_spline(bk, AMBER)
    out["mouth_sleepy.png"] = c.render(outline=True, outline_mode="4")
    return out


def make_wing_l():
    c = ArtCanvas(26, 44)
    wing = [
        (17, 5), (23, 10), (22, 22), (17, 34),
        (11, 40), (6, 39), (4, 30), (6, 19), (11, 9)
    ]
    c.fill_spline(wing, COCOA)
    c.save_mask("w")
    c.shade_crescent("w", CARAMEL, 2.0, 1.5)
    for fy in [21, 27, 33]:
        c.stroke_spline([(6, fy), (12, fy + 2.0), (17, fy - 0.5)], ESPRESSO, width=1.4, clip="w")
    return c.render(outline=True, outline_mode="smooth"), [17, 10]


def make_tail():
    c = ArtCanvas(26, 20)
    c.fill_spline([(6, 6), (20, 6), (24, 15), (13, 17), (2, 15)], COCOA)
    c.save_mask("t")
    c.stroke_poly([(9, 7), (7, 15)], ESPRESSO, width=1.3, clip="t")
    c.stroke_poly([(13, 7), (13, 16)], ESPRESSO, width=1.3, clip="t")
    c.stroke_poly([(17, 7), (19, 15)], ESPRESSO, width=1.3, clip="t")
    return c.render(outline=True, outline_mode="4"), [13, 6]


def make_upper_leg_l():
    c = ArtCanvas(16, 18)
    c.fill_capsule((8, 6), (8, 12), 5.2, 4.2, CHESTNUT)
    c.save_mask("u")
    c.shade_crescent("u", COCOA, -1.6, -1.2)
    import numpy as np
    open_m = np.zeros((18, 16), dtype=bool)
    open_m[12:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 6]


def make_lower_leg_l():
    c = ArtCanvas(14, 16)
    c.fill_capsule((7, 4), (7, 12), 3.6, 2.8, CARAMEL)
    c.save_mask("l")
    c.shade_crescent("l", CHESTNUT, -1.4, -1.0)
    import numpy as np
    open_m = np.zeros((16, 14), dtype=bool)
    open_m[:4, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [7, 4]


def make_foot_l():
    c = ArtCanvas(22, 13)
    c.fill_capsule((13, 4), (12, 8.6), 3.0, 2.8, AMBER)
    for tx, ty in [(4.5, 9.6), (9.0, 10.6), (14.5, 10.4)]:
        c.fill_capsule((12, 8.2), (tx, ty), 2.1, 1.6, AMBER)
    c.fill_capsule((13, 8.2), (18, 9.2), 1.8, 1.4, AMBER_DK)
    return c.render(outline=True, outline_mode="4"), [13, 4]


def main():
    body_im, body_pv = make_body()
    head_im, head_pv = make_head_shape()
    ears_l, ear_l_pv, ears_r, ear_r_pv = make_ear_tufts()
    eyes = make_eyes()
    mouths = make_mouths()

    wing_l, wing_l_pv = make_wing_l()
    wing_r, wing_r_pv = mirror_part(wing_l, wing_l_pv)
    tail_im, tail_pv = make_tail()

    ul_l, ul_l_pv = make_upper_leg_l()
    ul_r, ul_r_pv = mirror_part(ul_l, ul_l_pv)
    ll_l, ll_l_pv = make_lower_leg_l()
    ll_r, ll_r_pv = mirror_part(ll_l, ll_l_pv)
    ft_l, ft_l_pv = make_foot_l()
    ft_r, ft_r_pv = mirror_part(ft_l, ft_l_pv)

    parts_spec = [
        {"name": "body",        "file": "body.png",          "pivot": body_pv,   "parent": None,          "at": None},
        {"name": "tail",        "file": "tail.png",          "pivot": tail_pv,   "parent": "body",        "at": [28, 53]},
        {"name": "upper_leg_l", "file": "upper_leg_l.png",   "pivot": ul_l_pv,   "parent": "body",        "at": [20, 53]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png",   "pivot": ll_l_pv,   "parent": "upper_leg_l", "at": [8, 12]},
        {"name": "foot_l",      "file": "foot_l.png",        "pivot": ft_l_pv,   "parent": "lower_leg_l", "at": [7, 12]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png",   "pivot": ul_r_pv,   "parent": "body",        "at": [36, 53]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png",   "pivot": ll_r_pv,   "parent": "upper_leg_r", "at": [ul_r.width - 1 - 8, 12]},
        {"name": "foot_r",      "file": "foot_r.png",        "pivot": ft_r_pv,   "parent": "lower_leg_r", "at": [ll_r.width - 1 - 7, 12]},
        {"name": "arm_l",       "file": "arm_l.png",         "pivot": wing_l_pv, "parent": "body",        "at": [11, 21]},
        {"name": "arm_r",       "file": "arm_r.png",         "pivot": wing_r_pv, "parent": "body",        "at": [45, 21]},
        {"name": "head_shape",  "file": "head_shape.png",    "pivot": head_pv,   "parent": "body",        "at": [28, 14]},
        {"name": "ear_l",       "file": "ear_l_relaxed.png", "pivot": ear_l_pv,  "parent": "head_shape",  "at": [14, 14]},
        {"name": "ear_r",       "file": "ear_r_relaxed.png", "pivot": ear_r_pv,  "parent": "head_shape",  "at": [42, 14]},
        {"name": "eyes",        "file": "eyes_open.png",     "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png",   "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
    ]

    images = {
        "body": body_im, "tail": tail_im,
        "upper_leg_l": ul_l, "lower_leg_l": ll_l, "foot_l": ft_l,
        "upper_leg_r": ul_r, "lower_leg_r": ll_r, "foot_r": ft_r,
        "arm_l": wing_l, "arm_r": wing_r,
        "head_shape": head_im,
        "ear_l": ears_l["ear_l_relaxed.png"], "ear_r": ears_r["ear_r_relaxed.png"],
        "eyes": eyes["eyes_open.png"], "mouth": mouths["mouth_smile.png"],
    }
    variants = {}
    variants.update(ears_l)
    variants.update(ears_r)
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "tail",
        "upper_leg_l", "lower_leg_l", "foot_l",
        "upper_leg_r", "lower_leg_r", "foot_r",
        "arm_l", "arm_r",
        "body",
        "ear_l", "ear_r",
        "head_shape", "eyes", "mouth",
    ]
    rig = {
        "note": "Plush storybook night owl rig with separate wings, animated ear tufts, planted 2-bone legs, and modular face layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1400, "root": [0, 0], "a": {"head_shape": -5, "arm_l": 3, "arm_r": -3}},
                {"ms": 1400, "root": [0, 2], "a": {"head_shape": 5, "arm_l": 6, "arm_r": -6}},
            ],
            "play": [
                {"ms": 240, "root": [-2, 3], "a": {"body": -3, "head_shape": 8, "arm_l": 28, "arm_r": -14}},
                {"ms": 240, "root": [2, 3],  "a": {"body": 3, "head_shape": -8, "arm_l": 14, "arm_r": -28}},
            ],
            "dance": [
                {"ms": 200, "root": [-3, 3], "a": {"body": -6, "head_shape": 10, "arm_l": 52, "arm_r": -38}},
                {"ms": 180, "root": [0, -6], "a": {"body": 0, "head_shape": 0, "arm_l": 44, "arm_r": -44}},
                {"ms": 200, "root": [3, 3],  "a": {"body": 6, "head_shape": -10, "arm_l": 38, "arm_r": -52}},
                {"ms": 180, "root": [0, -6], "a": {"body": 0, "head_shape": 0, "arm_l": 44, "arm_r": -44}},
            ],
        },
    }
    hw, hh = head_im.size
    ew, eh = ears_l["ear_l_relaxed.png"].size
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
            "ear_l": {
                "canvas": [ew, eh], "pivot": ear_l_pv, "default": "relaxed",
                "frames": {"relaxed": "ear_l_relaxed.png", "perk": "ear_l_perk.png",
                           "droop": "ear_l_droop.png", "flick": "ear_l_flick.png"},
            },
            "ear_r": {
                "canvas": [ew, eh], "pivot": ear_r_pv, "default": "relaxed",
                "frames": {"relaxed": "ear_r_relaxed.png", "perk": "ear_r_perk.png",
                           "droop": "ear_r_droop.png", "flick": "ear_r_flick.png"},
            },
        },
        "expressions": {
            "neutral":   {"eyes": "open",      "mouth": "smile",  "ear_l": "relaxed", "ear_r": "relaxed"},
            "blink":     {"eyes": "blink",     "mouth": "smile",  "ear_l": "relaxed", "ear_r": "relaxed"},
            "happy":     {"eyes": "happy",     "mouth": "happy",  "ear_l": "perk",    "ear_r": "perk"},
            "sing":      {"eyes": "open",      "mouth": "sing",   "ear_l": "flick",   "ear_r": "flick"},
            "surprised": {"eyes": "surprised", "mouth": "sing",   "ear_l": "perk",    "ear_r": "perk"},
            "sleepy":    {"eyes": "blink",     "mouth": "sleepy", "ear_l": "droop",   "ear_r": "droop"},
        },
    }
    save_rig(OUT, rig, images, variants=variants, face_meta=face_meta)


if __name__ == "__main__":
    main()
