#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""The stork's storybook pixel-art rig: assets/purplemonkey/rig/stork/

  tools/make_rig_stork_pixel.py

Graceful Istanbul white stork (leylek) matching PurpleMonkey's storybook ink style (~130px tall,
matching Llama's regal height). Features a separate curved neck, snugly tucked white-and-black
feathered wings with circular shoulder overlap, articulated 2-bone planted long coral-red legs,
and modular face layers (expressive eyes + animated long coral-red beak).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import ArtCanvas, INK, add_tufts, compute_feet, make_dog_eyes, save_rig

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/stork"

# Cozy storybook Istanbul white stork palette matching Dog's clean white-fur & warm ink style
WHITE     = (250, 248, 244)
SILVER    = (224, 222, 228)
CHARCOAL  = (38, 36, 46)
SLATE_HL  = (78, 80, 98)
CORAL     = (226, 102, 68)
CORAL_DK  = (182, 72, 46)
MOUTH_IN  = (104, 40, 48)
TONGUE    = (212, 126, 122)


def make_body():
    """Clean fluffy-edged stork torso matching Dog's flat white fur + subtle 2px grey shadow."""
    c = ArtCanvas(56, 50)
    torso = [
        (34, 6), (45, 13), (50, 25), (47, 37),
        (38, 45), (25, 46), (13, 41), (7, 33), (9, 22), (19, 12)
    ]
    c.fill_spline(torso, WHITE)
    add_tufts(c, [
        (48, 20, 52, 22, 2.2), (48, 30, 52, 32, 2.2),
        (16, 41, 13, 45, 2.2), (28, 45, 26, 48, 2.2),
    ], WHITE)
    c.save_mask("body")
    c.shade_crescent("body", SILVER, 2.0, -2.2)
    return c.render(outline=True, outline_mode="smooth"), [29, 36]


def make_neck():
    """Graceful curved white stork neck in clean flat storybook style."""
    c = ArtCanvas(26, 44)
    neck = [
        (8, 38), (7, 27), (9, 15), (10, 6),
        (14, 4), (19, 7), (18, 17), (20, 28), (19, 39), (13, 41)
    ]
    c.fill_spline(neck, WHITE)
    add_tufts(c, [(8, 24, 5, 26, 2.0), (19, 29, 22, 31, 2.0)], WHITE)
    c.save_mask("n")
    c.shade_crescent("n", SILVER, 1.8, -1.2)
    return c.render(outline=True, outline_mode="smooth"), [13, 36]


def make_head_shape():
    """Fluffy Cat/Dog-style rounded stork head (NO pink blush circles, clean white plumage)."""
    c = ArtCanvas(62, 42)
    head = [
        (21, 8), (31, 10), (35, 18), (34, 28),
        (25, 34), (15, 33), (9, 26), (9, 16), (14, 10)
    ]
    c.fill_spline(head, WHITE)
    add_tufts(c, [
        (17, 10, 11, 4, 2.4), (20, 9, 17, 2, 2.4),
        (10, 22, 6, 24, 2.2), (10, 27, 7, 30, 2.0),
    ], WHITE)
    c.save_mask("h")
    c.shade_crescent("h", SILVER, 1.8, -2.0)
    return c.render(outline=True, outline_mode="smooth"), [21, 31]


def make_eyes():
    """Dog-style single cute glossy dark oval eye + delicate floating brow."""
    return make_dog_eyes(62, 42, lx=24.5, rx=24.5, ey=18.5, single=True, white=WHITE)


def make_mouths():
    W, H = 62, 42
    bx, by = 31.5, 21.0
    out = {}

    # smile: sleek flat warm coral stork beak
    c = ArtCanvas(W, H)
    beak = [(bx - 1, by - 3.6), (bx + 12, by - 2.1), (bx + 25, by - 0.3),
            (bx + 12, by + 1.9), (bx - 1, by + 3.2)]
    c.fill_poly(beak, CORAL)
    c.save_mask("bk")
    c.fill_poly([(bx - 1, by + 1.0), (bx + 24, by - 0.1), (bx + 12, by + 2.0), (bx - 1, by + 3.2)], CORAL_DK, clip="bk")
    c.stroke_spline([(bx, by + 0.3), (bx + 12, by + 0.2), (bx + 22, by - 0.2)], INK, width=1.1)
    out["mouth_smile.png"] = c.render(outline=True, outline_mode="4")

    # sing: tiny gentle parted whistling beak (subtle friendly gape)
    c = ArtCanvas(W, H)
    c.fill_poly([(bx, by - 0.9), (bx + 9, by - 1.3), (bx + 8, by + 2.0), (bx, by + 1.4)], MOUTH_IN)
    c.fill_ellipse(bx + 4.2, by + 1.0, 2.4, 1.0, TONGUE)
    up = [(bx - 1, by - 3.6), (bx + 12, by - 3.8), (bx + 24, by - 2.8),
          (bx + 12, by - 1.1), (bx - 1, by - 0.4)]
    c.fill_poly(up, CORAL)
    lo = [(bx - 1, by + 0.5), (bx + 12, by + 1.6), (bx + 23, by + 2.4),
          (bx + 11, by + 3.4), (bx - 1, by + 3.2)]
    c.fill_poly(lo, CORAL_DK)
    out["mouth_sing.png"] = c.render(outline=True, outline_mode="4")

    # happy: sweet slight happy open chirp
    c = ArtCanvas(W, H)
    c.fill_poly([(bx, by - 0.8), (bx + 9, by - 1.1), (bx + 8, by + 1.8), (bx, by + 1.2)], MOUTH_IN)
    c.fill_ellipse(bx + 4.0, by + 0.9, 2.2, 0.9, TONGUE)
    up = [(bx - 1, by - 3.6), (bx + 12, by - 3.3), (bx + 24, by - 2.0),
          (bx + 12, by - 1.0), (bx - 1, by - 0.4)]
    c.fill_poly(up, CORAL)
    lo = [(bx - 1, by + 0.5), (bx + 12, by + 1.4), (bx + 23, by + 1.9),
          (bx + 11, by + 3.0), (bx - 1, by + 3.0)]
    c.fill_poly(lo, CORAL_DK)
    out["mouth_happy.png"] = c.render(outline=True, outline_mode="4")

    # sleepy: peaceful closed beak tilted gently down
    c = ArtCanvas(W, H)
    beak = [(bx - 1, by - 3.0), (bx + 12, by - 0.5), (bx + 24, by + 2.0),
            (bx + 11, by + 3.2), (bx - 1, by + 3.0)]
    c.fill_poly(beak, CORAL)
    c.save_mask("bk")
    c.fill_poly([(bx - 1, by + 0.9), (bx + 23, by + 2.0), (bx + 11, by + 3.2), (bx - 1, by + 3.0)], CORAL_DK, clip="bk")
    c.stroke_spline([(bx, by + 0.4), (bx + 12, by + 1.3), (bx + 21, by + 1.8)], INK, width=1.1)
    out["mouth_sleepy.png"] = c.render(outline=True, outline_mode="4")
    return out


def make_wing_near():
    c = ArtCanvas(42, 36)
    wing = [
        (30, 6), (36, 10), (37, 17), (32, 24), (23, 30),
        (11, 33), (4, 31), (4, 24), (11, 16), (20, 9)
    ]
    c.fill_spline(wing, WHITE)
    c.save_mask("w")
    c.fill_poly([(25, 13), (38, 18), (27, 31), (4, 33), (3, 22), (14, 16)], SILVER, clip="w")
    bl = [(24, 18), (36, 22), (25, 33), (4, 34), (3, 24), (14, 20)]
    c.fill_spline(bl, CHARCOAL, clip="w")
    for p0, p1 in [((20, 22), (10, 28)), ((25, 23), (16, 30)), ((30, 24), (21, 30))]:
        c.stroke_poly([p0, p1], SLATE_HL, width=1.4, clip="w")
    import numpy as np
    open_m = np.zeros((36, 42), dtype=bool)
    open_m[:17, 27:] = True
    return c.render(outline=True, outline_mode="smooth", open_outline_mask=open_m), [30, 11]


def make_wing_far():
    c = ArtCanvas(40, 40)
    wing = [
        (10, 5), (17, 8), (22, 17), (22, 29), (17, 35),
        (11, 34), (6, 27), (5, 17), (6, 10)
    ]
    c.fill_spline(wing, WHITE)
    c.save_mask("wf")
    c.fill_poly([(5, 14), (22, 16), (22, 32), (10, 34), (5, 24)], SILVER, clip="wf")
    c.fill_spline([(6, 22), (22, 21), (23, 32), (17, 36), (10, 35), (6, 28)], CHARCOAL, clip="wf")
    for p0, p1 in [((10, 25), (13, 33)), ((15, 24), (18, 32))]:
        c.stroke_poly([p0, p1], SLATE_HL, width=1.4, clip="wf")
    return c.render(outline=True, outline_mode="smooth"), [10, 10]


def make_tail():
    c = ArtCanvas(26, 22)
    c.fill_spline([(20, 6), (23, 11), (18, 17), (6, 19), (3, 14), (8, 9), (15, 6)], CHARCOAL)
    c.save_mask("t")
    c.stroke_poly([(16, 10), (6, 13)], SLATE_HL, width=1.4, clip="t")
    c.stroke_poly([(17, 13), (9, 16)], SLATE_HL, width=1.4, clip="t")
    return c.render(outline=True, outline_mode="smooth"), [19, 10]


def make_upper_leg():
    c = ArtCanvas(14, 28)
    c.fill_capsule((7, 5), (7, 23), 2.7, 2.4, CORAL)
    c.save_mask("ul")
    c.shade_crescent("ul", CORAL_DK, -1.2, 0)
    c.fill_ellipse(7, 5, 4.2, 3.4, WHITE)
    import numpy as np
    open_m = np.zeros((28, 14), dtype=bool)
    open_m[23:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [7, 5]


def make_lower_leg():
    c = ArtCanvas(12, 28)
    c.fill_capsule((6, 4), (6, 24), 2.4, 2.2, CORAL)
    c.save_mask("ll")
    c.shade_crescent("ll", CORAL_DK, -1.1, 0)
    import numpy as np
    open_m = np.zeros((28, 12), dtype=bool)
    open_m[:4, :] = True
    open_m[24:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [6, 4]


def make_foot():
    c = ArtCanvas(24, 13)
    c.fill_capsule((8, 4), (9, 8.8), 2.4, 2.3, CORAL)
    c.fill_capsule((8, 8.8), (3, 9.4), 1.6, 1.3, CORAL_DK)
    c.fill_capsule((9, 8.8), (21, 9.0), 2.0, 1.4, CORAL)
    c.fill_capsule((9, 9.2), (19, 10.6), 1.7, 1.3, CORAL)
    c.fill_capsule((9, 8.4), (16, 7.8), 1.6, 1.2, CORAL_DK)
    import numpy as np
    open_m = np.zeros((13, 24), dtype=bool)
    open_m[:4, 4:12] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [8, 4]


def main():
    body_im, body_pv = make_body()
    neck_im, neck_pv = make_neck()
    head_im, head_pv = make_head_shape()
    eyes = make_eyes()
    mouths = make_mouths()
    wing_l_im, wing_l_pv = make_wing_near()
    wing_r_im, wing_r_pv = make_wing_far()
    tail_im, tail_pv = make_tail()
    ul_im, ul_pv = make_upper_leg()
    ll_im, ll_pv = make_lower_leg()
    ft_im, ft_pv = make_foot()

    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv,   "parent": None,          "at": None},
        {"name": "tail",        "file": "tail.png",        "pivot": tail_pv,   "parent": "body",        "at": [13, 36]},
        {"name": "arm_r",       "file": "arm_r.png",       "pivot": wing_r_pv, "parent": "body",        "at": [34, 17]},
        {"name": "upper_leg_l", "file": "upper_leg_l.png", "pivot": ul_pv,     "parent": "body",        "at": [22, 41]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png", "pivot": ll_pv,     "parent": "upper_leg_l", "at": [7, 23]},
        {"name": "foot_l",      "file": "foot_l.png",      "pivot": ft_pv,     "parent": "lower_leg_l", "at": [6, 24]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png", "pivot": ul_pv,     "parent": "body",        "at": [36, 41]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png", "pivot": ll_pv,     "parent": "upper_leg_r", "at": [7, 23]},
        {"name": "foot_r",      "file": "foot_r.png",      "pivot": ft_pv,     "parent": "lower_leg_r", "at": [6, 24]},
        {"name": "neck",        "file": "neck.png",        "pivot": neck_pv,   "parent": "body",        "at": [37, 13]},
        {"name": "head_shape",  "file": "head_shape.png",  "pivot": head_pv,   "parent": "neck",        "at": [13, 9]},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "arm_l",       "file": "arm_l.png",       "pivot": wing_l_pv, "parent": "body",        "at": [28, 18]},
    ]

    images = {
        "body": body_im, "tail": tail_im, "neck": neck_im,
        "arm_l": wing_l_im, "arm_r": wing_r_im,
        "upper_leg_l": ul_im, "lower_leg_l": ll_im, "foot_l": ft_im,
        "upper_leg_r": ul_im.copy(), "lower_leg_r": ll_im.copy(), "foot_r": ft_im.copy(),
        "head_shape": head_im, "eyes": eyes["eyes_open.png"], "mouth": mouths["mouth_smile.png"],
    }
    variants = {}
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "tail", "arm_r",
        "upper_leg_l", "lower_leg_l", "foot_l",
        "upper_leg_r", "lower_leg_r", "foot_r",
        "neck", "body", "arm_l",
        "head_shape", "eyes", "mouth",
    ]
    rig = {
        "note": "Istanbul white stork (leylek) storybook pixel-art rig with curved neck, planted 2-bone legs, and modular face layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1300, "root": [0, 0], "a": {"neck": -3, "head_shape": 3, "arm_l": 2, "arm_r": -2, "tail": -3}},
                {"ms": 1300, "root": [0, 1], "a": {"neck": 4, "head_shape": -4, "arm_l": 6, "arm_r": -6, "tail": 4}},
            ],
            "play": [
                {"ms": 240, "root": [-2, 2], "a": {"body": -3, "neck": -8, "head_shape": 10, "arm_l": 28, "arm_r": -22, "tail": 10}},
                {"ms": 240, "root": [2, 1],  "a": {"body": 3, "neck": 8, "head_shape": -8, "arm_l": 12, "arm_r": -34, "tail": -8}},
            ],
            "dance": [
                {"ms": 200, "root": [-3, 3], "a": {"body": -5, "neck": -12, "head_shape": 12, "arm_l": 46, "arm_r": -40, "tail": 14}},
                {"ms": 180, "root": [0, -3], "a": {"body": 0, "neck": 4, "head_shape": -4, "arm_l": 32, "arm_r": -32, "tail": 0}},
                {"ms": 200, "root": [3, 3],  "a": {"body": 5, "neck": 12, "head_shape": -10, "arm_l": 40, "arm_r": -46, "tail": -14}},
                {"ms": 180, "root": [0, -3], "a": {"body": 0, "neck": -4, "head_shape": 4, "arm_l": 32, "arm_r": -32, "tail": 0}},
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
