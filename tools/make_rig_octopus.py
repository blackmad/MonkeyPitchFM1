#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 MonkeyPitch FM-1 contributors
"""The octopus's storybook pixel-art drumming rig: assets/purplemonkey/rig/octopus/

  tools/make_rig_octopus.py

Warm storybook gouache coral octopus (~116px tall) matching Cat & Dog's friendly
proportions: tall pear-bulbous mantle head with Cat-style close-set amber eyes and
dainty mouth, compact coral body, 2 planted standing tentacles (2-bone IK), 2 playful
upward-curling side tentacles, 2 upper drumming tentacles gripping wooden drumsticks,
and a red-and-cream storybook snare drum prop resting in front.
"""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import (ArtCanvas, INK, compute_feet, make_cat_eyes,
                         make_catdog_mouths, mirror_part, save_rig)

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/octopus"

# Warm muted storybook coral-terracotta gouache palette (matches Cat & Dog's matte warmth)
CORAL     = (214, 114, 100)   # warm storybook coral
CORAL_SH  = (176, 82, 74)     # gentle edge crescent shadow
CORAL_HI  = (234, 148, 132)   # soft mantle spots
BELLY     = (244, 226, 200)   # warm cream underside & suction dots
BELLY_SH  = (216, 194, 168)   # soft shade on underside
AMBER     = (226, 160, 60)    # warm Cat-v4 amber iris
AMBER_HI  = (246, 208, 114)   # iris highlight
MOUTH_IN  = (96, 38, 46)
TONGUE    = (210, 124, 120)
WHITE     = (252, 250, 246)
WOOD      = (196, 144, 84)    # warm wooden drumstick shaft
TIP       = (248, 240, 214)   # cream drumstick tip
DRUM_RED  = (194, 72, 66)     # storybook crimson drum shell
DRUM_SH   = (148, 48, 46)     # shell shadow
DRUM_GOLD = (224, 182, 86)    # brass rim & lugs
DRUM_TOP  = (244, 238, 218)   # drumhead parchment
STAND_GRY = (94, 90, 98)


def make_body():
    """Rounded octopus torso/mantle base with warm cream belly and subtle lower back-curl hints."""
    c = ArtCanvas(56, 48)
    torso = [
        (28, 4), (40, 9), (47, 20), (48, 33), (42, 43),
        (28, 46), (14, 43), (8, 33), (9, 20), (16, 9)
    ]
    c.fill_spline(torso, CORAL)
    c.save_mask("body")
    c.shade_crescent("body", CORAL_SH, -2.2, -2.2)
    c.fill_ellipse(28, 31, 13.5, 10.5, BELLY, clip="body")
    c.fill_ellipse(28, 39, 11.0, 3.2, BELLY_SH, clip="body")
    return c.render(outline=True, outline_mode="smooth"), [28, 30]


def make_head_shape():
    """Tall, charming pear-bulbous octopus mantle head matching Cat's visual presence."""
    c = ArtCanvas(62, 58)
    head = [
        (31, 4), (44, 7), (53, 17), (55, 31), (50, 45),
        (41, 53), (31, 55), (21, 53), (12, 45), (7, 31),
        (9, 17), (18, 7)
    ]
    c.fill_spline(head, CORAL)
    c.save_mask("head")
    c.shade_crescent("head", CORAL_SH, -2.4, -2.4)
    # Soft matte storybook mantle spots near crown
    for sx, sy, rx, ry in [(17, 15, 3.4, 2.5), (25, 10, 2.5, 2.0), (45, 16, 3.1, 2.3)]:
        c.fill_ellipse(sx, sy, rx, ry, CORAL_HI, clip="head")
    # Cozy warm cream lower cheek/chin patch
    c.fill_ellipse(31, 46, 16.5, 8.2, BELLY, clip="head")
    return c.render(outline=True, outline_mode="smooth"), [31, 49]


def make_eyes():
    """Warm close-set Cat-v4 eyes nestled neatly in the lower-mid mantle."""
    return make_cat_eyes(62, 58, lx=22.5, rx=39.5, ey=30.5, iris=AMBER, iris_hi=AMBER_HI, white=WHITE, scale=0.95)


def make_mouths():
    """Exact Cat/Dog dainty storybook mouths centered neatly on the warm cream chin."""
    return make_catdog_mouths(62, 58, cx=31.0, cy=42.5, tongue=TONGUE, mouth_in=MOUTH_IN)


def make_drum_arm_l():
    """Left upper tentacle curving cleanly down & inward, holding a crisp wooden drumstick over the drum."""
    c = ArtCanvas(40, 38)
    pts = [(31, 7), (22, 8), (15, 15), (15, 23), (20, 25)]
    for i in range(len(pts) - 1):
        r0 = 4.9 - i * 0.45
        r1 = 4.4 - i * 0.45
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("arm")
    c.shade_crescent("arm", CORAL_SH, -1.6, -1.6)
    for sx, sy in [(23, 12), (19, 18)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="arm")
    # Wooden drumstick held clearly in the tentacle curl, tip reaching inward over drum center
    c.fill_capsule((11, 20), (33, 30), 1.6, 1.4, WOOD)
    c.fill_circle(33.5, 30.2, 2.6, TIP)
    # Tentacle tip curl wrapping over stick handle
    c.fill_circle(17.5, 23.2, 3.0, CORAL)
    open_m = np.zeros((38, 40), dtype=bool)
    open_m[2:13, 29:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [31, 7]


def make_side_tent_l():
    """Playful sweeping side tentacle that curves outward and curls UPWARD like a classic octopus swirl."""
    c = ArtCanvas(42, 36)
    pts = [(36, 22), (27, 26), (17, 26), (9, 20), (8, 12), (14, 9)]
    for i in range(len(pts) - 1):
        r0 = 4.6 - i * 0.45
        r1 = 4.1 - i * 0.45
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("t")
    c.shade_crescent("t", CORAL_SH, -1.6, -1.6)
    for sx, sy in [(27, 29), (18, 28.5), (11, 23), (10, 15)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="t")
    open_m = np.zeros((36, 42), dtype=bool)
    open_m[16:28, 34:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [36, 22]


def make_upper_leg_l():
    """Left standing tentacle upper segment (planted 2-bone IK)."""
    c = ArtCanvas(22, 30)
    c.fill_capsule((12, 6), (10, 24), 5.6, 4.6, CORAL)
    c.save_mask("ul")
    c.shade_crescent("ul", CORAL_SH, -1.8, -1.2)
    c.fill_circle(13.5, 15, 1.5, BELLY, clip="ul")
    open_m = np.zeros((30, 22), dtype=bool)
    open_m[24:, :] = True
    return c.render(outline=True, outline_mode="smooth", open_outline_mask=open_m), [12, 6]


def make_lower_leg_l():
    """Left standing tentacle lower segment."""
    c = ArtCanvas(18, 28)
    c.fill_capsule((9, 5), (9, 23), 4.4, 3.8, CORAL)
    c.save_mask("ll")
    c.shade_crescent("ll", CORAL_SH, -1.5, -1.0)
    c.fill_circle(11.0, 14, 1.4, BELLY, clip="ll")
    open_m = np.zeros((28, 18), dtype=bool)
    open_m[:5, :] = True
    open_m[23:, :] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [9, 5]


def make_foot_l():
    """Left curled tentacle foot resting flat on the ground with outward spiral tip."""
    c = ArtCanvas(32, 16)
    pts = [(23, 5), (18, 11), (10, 12), (4, 8)]
    for i in range(len(pts) - 1):
        c.fill_capsule(pts[i], pts[i + 1], 4.0 - i * 0.55, 3.4 - i * 0.55, CORAL)
    c.save_mask("ft")
    c.shade_crescent("ft", CORAL_SH, -1.2, -1.2)
    for sx, sy in [(16, 12.5), (10, 12.8)]:
        c.fill_circle(sx, sy, 1.4, BELLY, clip="ft")
    open_m = np.zeros((16, 32), dtype=bool)
    open_m[:5, 18:28] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [23, 5]


def make_drum_prop():
    """Storybook crimson-and-cream snare drum on a compact stand resting on the ground."""
    c = ArtCanvas(48, 38)
    # Stand post & tripod legs
    c.fill_capsule((24, 20), (24, 32), 1.7, 1.7, STAND_GRY)
    c.fill_capsule((24, 28), (12, 35), 1.5, 1.5, STAND_GRY)
    c.fill_capsule((24, 28), (36, 35), 1.5, 1.5, STAND_GRY)
    # Drum shell cylinder
    shell = [(6, 10), (42, 10), (42, 23), (24, 27), (6, 23)]
    c.fill_poly(shell, DRUM_RED)
    c.save_mask("shell")
    c.shade_crescent("shell", DRUM_SH, -3.0, -2.0)
    for lx in (11, 19, 29, 37):
        c.fill_capsule((lx, 12), (lx, 22), 1.2, 1.2, DRUM_GOLD, clip="shell")
    c.stroke_spline([(6, 22.5), (24, 26.2), (42, 22.5)], DRUM_GOLD, width=2.3)
    c.fill_ellipse(24, 10.5, 18.5, 5.8, DRUM_GOLD)
    c.fill_ellipse(24, 10.0, 16.0, 4.4, DRUM_TOP)
    return c.render(outline=True, outline_mode="smooth"), [24, 20]


def main():
    body_im, body_pv = make_body()
    head_im, head_pv = make_head_shape()
    eyes = make_eyes()
    mouths = make_mouths()

    arm_l, arm_l_pv = make_drum_arm_l()
    arm_r, arm_r_pv = mirror_part(arm_l, arm_l_pv)
    tent_l, tent_l_pv = make_side_tent_l()
    tent_r, tent_r_pv = mirror_part(tent_l, tent_l_pv)

    ul_l, ul_l_pv = make_upper_leg_l()
    ul_r, ul_r_pv = mirror_part(ul_l, ul_l_pv)
    ll_l, ll_l_pv = make_lower_leg_l()
    ll_r, ll_r_pv = mirror_part(ll_l, ll_l_pv)
    ft_l, ft_l_pv = make_foot_l()
    ft_r, ft_r_pv = mirror_part(ft_l, ft_l_pv)

    drum_im, drum_pv = make_drum_prop()

    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv,   "parent": None,          "at": None},
        {"name": "upper_leg_l", "file": "upper_leg_l.png", "pivot": ul_l_pv,   "parent": "body",        "at": [17, 37]},
        {"name": "lower_leg_l", "file": "lower_leg_l.png", "pivot": ll_l_pv,   "parent": "upper_leg_l", "at": [10, 24]},
        {"name": "foot_l",      "file": "foot_l.png",      "pivot": ft_l_pv,   "parent": "lower_leg_l", "at": [9, 23]},
        {"name": "upper_leg_r", "file": "upper_leg_r.png", "pivot": ul_r_pv,   "parent": "body",        "at": [39, 37]},
        {"name": "lower_leg_r", "file": "lower_leg_r.png", "pivot": ll_r_pv,   "parent": "upper_leg_r", "at": [ul_r.width - 1 - 10, 24]},
        {"name": "foot_r",      "file": "foot_r.png",      "pivot": ft_r_pv,   "parent": "lower_leg_r", "at": [ll_r.width - 1 - 9, 23]},
        {"name": "tent_l",      "file": "tent_l.png",      "pivot": tent_l_pv, "parent": "body",        "at": [12, 31]},
        {"name": "tent_r",      "file": "tent_r.png",      "pivot": tent_r_pv, "parent": "body",        "at": [44, 31]},
        {"name": "head_shape",  "file": "head_shape.png",  "pivot": head_pv,   "parent": "body",        "at": [28, 11]},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": head_pv,   "parent": "head_shape",  "at": head_pv},
        {"name": "drum",        "file": "drum.png",        "pivot": drum_pv,   "parent": "body",        "at": [28, 66]},
        {"name": "arm_l",       "file": "arm_l.png",       "pivot": arm_l_pv,  "parent": "body",        "at": [11, 16]},
        {"name": "arm_r",       "file": "arm_r.png",       "pivot": arm_r_pv,  "parent": "body",        "at": [45, 16]},
    ]

    images = {
        "body": body_im,
        "upper_leg_l": ul_l, "lower_leg_l": ll_l, "foot_l": ft_l,
        "upper_leg_r": ul_r, "lower_leg_r": ll_r, "foot_r": ft_r,
        "tent_l": tent_l, "tent_r": tent_r,
        "head_shape": head_im, "eyes": eyes["eyes_open.png"], "mouth": mouths["mouth_smile.png"],
        "drum": drum_im,
        "arm_l": arm_l, "arm_r": arm_r,
    }
    variants = {}
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "tent_l", "tent_r",
        "upper_leg_l", "lower_leg_l", "foot_l",
        "upper_leg_r", "lower_leg_r", "foot_r",
        "body",
        "head_shape", "eyes", "mouth",
        "drum",
        "arm_l", "arm_r",
    ]
    rig = {
        "note": "Storybook drumming octopus rig with planted IK standing tentacles, upward-curling side tentacles, drumstick arms, ground snare drum prop, and modular facial layers.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1100, "root": [0, 0], "a": {"head_shape": -2, "arm_l": -6, "arm_r": 6,  "tent_l": 6,  "tent_r": -6}},
                {"ms": 1100, "root": [0, 3], "a": {"head_shape": 2,  "arm_l": 4,  "arm_r": -4, "tent_l": -8, "tent_r": 8}},
            ],
            "play": [
                {"ms": 220, "root": [-2, 4], "a": {"body": -3, "head_shape": 5,  "arm_l": -22, "arm_r": 12,  "tent_l": 16, "tent_r": -10}},
                {"ms": 220, "root": [2, 4],  "a": {"body": 3,  "head_shape": -5, "arm_l": -12, "arm_r": 22,  "tent_l": -10,"tent_r": 16}},
            ],
            "dance": [
                {"ms": 180, "root": [-3, 6],  "a": {"body": -5, "head_shape": 7,  "arm_l": -32, "arm_r": 10,  "tent_l": 24, "tent_r": -16}},
                {"ms": 180, "root": [0, -5],  "a": {"body": 0,  "head_shape": 0,  "arm_l": -18, "arm_r": 18,  "tent_l": -18,"tent_r": 18}},
                {"ms": 180, "root": [3, 6],   "a": {"body": 5,  "head_shape": -7, "arm_l": -10, "arm_r": 32,  "tent_l": -16,"tent_r": 24}},
                {"ms": 180, "root": [0, -5],  "a": {"body": 0,  "head_shape": 0,  "arm_l": -18, "arm_r": 18,  "tent_l": -18,"tent_r": 18}},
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
