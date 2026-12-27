#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 MonkeyPitch FM-1 contributors
"""The octopus's storybook pixel-art drumming rig: assets/purplemonkey/rig/octopus/

  tools/make_rig_octopus.py

Adorable storybook gouache coral octopus (~100px tall, 14 parts) sitting behind a
5-piece drum kit (left & right brass cymbals on stands, left crimson snare, center
cream-and-coral bass drum, right sea-teal floor tom). No human torso or neck — a
single plump bulbous octopus dome-mantle with cute low-set glossy eyes and tiny
smile, radiating 8 expressive tentacles (4 stick-wielding drumming arms + 4 curling
wave/base tentacles with cream suction cups).
"""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import ArtCanvas, INK, compute_feet, mirror_part, save_rig

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/octopus"

# Warm muted storybook gouache palette (matches Cat & Dog's friendly matte warmth)
CORAL      = (224, 108, 94)    # warm storybook coral octopus skin
CORAL_SH   = (178, 74, 66)     # gentle edge crescent shadow
CORAL_DK   = (146, 56, 54)     # deep fold / rear tentacle tone
CORAL_HI   = (244, 150, 132)   # soft matte mantle spots
CORAL_LIT  = (236, 132, 114)   # subtle top-left gouache lift
BELLY      = (246, 224, 194)   # warm cream suction cups
BELLY_SH   = (216, 188, 158)   # soft shade on suction cups
AMBER      = (214, 146, 54)    # warm inner eye glow crescent
MOUTH_IN   = (96, 36, 44)
TONGUE     = (216, 118, 118)
WHITE      = (252, 250, 246)
WOOD       = (202, 148, 86)    # wooden drumstick shaft
TIP        = (250, 242, 216)   # cream drumstick tip
DRUM_RED   = (196, 68, 64)     # left snare & kick shell
DRUM_REDSH = (146, 44, 44)     # crimson shell shadow
DRUM_TEAL  = (62, 146, 148)    # right floor tom shell
DRUM_TLSH  = (42, 104, 110)    # teal shell shadow
GOLD       = (232, 186, 78)    # brass cymbals, hoops & lugs
GOLD_HI    = (250, 224, 134)   # cymbal sheen
GOLD_SH    = (178, 132, 46)    # brass underside / shadow
DRUM_TOP   = (246, 238, 218)   # parchment drumheads
DRUM_TOPSH = (218, 206, 182)   # drumhead soft shading
STAND      = (92, 92, 102)     # drum hardware stands
STAND_HI   = (146, 148, 160)   # stand highlight


def make_body():
    """Plump bulbous storybook octopus dome-mantle — single organic octopus silhouette, no human torso/neck."""
    c = ArtCanvas(76, 62)
    # Classic squishy pear-bulbous octopus dome: wide rounded crown, soft lower cheeks,
    # gently rounded mantle base where all 8 tentacles fan directly out
    mantle = [
        (38, 6),  (53, 8),  (63, 18), (65, 31),
        (61, 44), (53, 52), (45, 55), (38, 56),
        (31, 55), (23, 52), (15, 44), (11, 31),
        (13, 18), (23, 8)
    ]
    c.fill_spline(mantle, CORAL)
    c.save_mask("m")
    # Soft matte gouache crown highlight & gentle bottom-right crescent shade
    c.fill_ellipse(30, 18, 16.0, 9.5, CORAL_LIT, clip="m")
    c.shade_crescent("m", CORAL_SH, -2.6, -2.6)
    # Cute matte octopus mantle spots on the upper dome (gives unmistakable octopus texture)
    for sx, sy, rx, ry in [
        (21, 18, 4.0, 2.8),
        (29, 12, 2.8, 2.1),
        (52, 16, 3.6, 2.6),
        (57, 25, 2.5, 2.0),
        (17, 27, 2.2, 1.8),
    ]:
        c.fill_ellipse(sx, sy, rx, ry, CORAL_HI, clip="m")
    return c.render(outline=True, outline_mode="smooth"), [38, 42]


def make_eyes():
    """Adorable low-set, slightly wide-set glossy storybook octopus eyes (zero eyebrows, zero creepiness)."""
    w, h = 76, 62
    lx, rx, ey = 25.5, 50.5, 35.5
    out = {}

    # 1. Open: plump glossy espresso ovals with warm amber lower glow & crisp white catchlight
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey, 4.1, 4.8, INK)
        # Warm golden-amber lower crescent glow inside bottom of eye
        c.fill_ellipse(ex + 0.3, ey + 2.1, 2.4, 1.5, AMBER)
        c.fill_ellipse(ex, ey + 0.6, 2.2, 2.0, INK)
        # Crisp top-left sparkle + tiny lower-right glint
        c.fill_circle(ex - 1.4, ey - 1.7, 1.5, WHITE)
        c.fill_circle(ex + 1.5, ey + 1.4, 0.75, WHITE)
    out["eyes_open.png"] = c.render(outline=False)

    # 2. Blink: gentle soft curved closed eyes
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.stroke_spline([(ex - 4.0, ey + 0.5), (ex, ey + 2.5), (ex + 4.0, ey + 0.5)], INK, width=2.2)
    out["eyes_blink.png"] = c.render(outline=False)

    # 3. Happy: joyful upturned smiling arches (^ ^)
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.stroke_spline([(ex - 4.2, ey + 1.4), (ex, ey - 2.2), (ex + 4.2, ey + 1.4)], INK, width=2.4)
    out["eyes_happy.png"] = c.render(outline=False)

    # 4. Surprised: slightly taller extra-sparkly glossy ovals
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey - 0.3, 4.4, 5.4, INK)
        c.fill_ellipse(ex + 0.2, ey + 2.2, 2.5, 1.5, AMBER)
        c.fill_ellipse(ex, ey + 0.6, 2.3, 2.1, INK)
        c.fill_circle(ex - 1.5, ey - 2.0, 1.8, WHITE)
        c.fill_circle(ex + 1.6, ey + 1.5, 0.9, WHITE)
    out["eyes_surprised.png"] = c.render(outline=False)

    return out


def make_mouths():
    """Tiny sweet storybook octopus mouths nestled right between the eyes."""
    w, h = 76, 62
    cx, cy = 38.0, 40.5
    out = {}

    # 1. Smile: sweet tiny curved smile
    c = ArtCanvas(w, h)
    c.stroke_spline([(cx - 4.2, cy - 0.6), (cx, cy + 2.2), (cx + 4.2, cy - 0.6)], INK, width=2.0)
    out["mouth_smile.png"] = c.render(outline=False)

    # 2. Sing / 'o': tiny cute surprised/grooving 'o'
    c = ArtCanvas(w, h)
    c.fill_ellipse(cx, cy + 1.2, 3.2, 3.6, INK)
    c.fill_ellipse(cx, cy + 1.3, 2.0, 2.4, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.4, 1.6, 1.0, TONGUE)
    out["mouth_sing.png"] = c.render(outline=False)

    # 3. Happy: cheerful little 'D' grin
    c = ArtCanvas(w, h)
    c.fill_poly([(cx - 5.2, cy - 0.6), (cx + 5.2, cy - 0.6), (cx + 4.0, cy + 3.2),
                 (cx, cy + 4.4), (cx - 4.0, cy + 3.2)], INK)
    c.fill_poly([(cx - 3.6, cy + 0.4), (cx + 3.6, cy + 0.4), (cx + 2.6, cy + 2.4),
                 (cx, cy + 3.2), (cx - 2.6, cy + 2.4)], MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.3, 2.2, 1.2, TONGUE)
    out["mouth_happy.png"] = c.render(outline=False)

    # 4. Sleepy: tiny soft curve
    c = ArtCanvas(w, h)
    c.stroke_spline([(cx - 3.2, cy + 0.6), (cx, cy + 1.8), (cx + 3.2, cy + 0.6)], INK, width=1.8)
    out["mouth_sleepy.png"] = c.render(outline=False)

    return out


def make_hi_arm_l():
    """Upper-left cymbal-drumming tentacle: sweeps smoothly left & up, gripping a drumstick poised cleanly ABOVE the left cymbal."""
    c = ArtCanvas(48, 38)
    pts = [(41, 25), (32, 22), (24, 16), (17, 11), (13, 14)]
    for i in range(len(pts) - 1):
        r0 = 4.6 - i * 0.50
        r1 = 4.1 - i * 0.50
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("arm")
    c.shade_crescent("arm", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(32, 25.5), (24, 19.5), (17, 14.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="arm")
    # Wooden drumstick poised cleanly above the left crash cymbal so downward strike (-24..-32 deg) lands right on top
    c.fill_capsule((21, 10), (5, 13), 1.6, 1.3, WOOD)
    c.fill_circle(4.5, 13.2, 2.5, TIP)
    # Tentacle tip wrapped neatly around stick grip
    c.fill_circle(14.5, 12.8, 2.9, CORAL)
    open_m = np.zeros((38, 48), dtype=bool)
    open_m[18:32, 39:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [41, 25]


def make_arm_l():
    """Mid-left snare-drumming tentacle: sweeps outward & gently up, gripping a drumstick poised cleanly ABOVE the left crimson snare."""
    c = ArtCanvas(48, 38)
    pts = [(40, 18), (31, 18), (23, 20), (17, 22), (21, 24)]
    for i in range(len(pts) - 1):
        r0 = 4.8 - i * 0.48
        r1 = 4.3 - i * 0.48
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("arm")
    c.shade_crescent("arm", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(31, 21.5), (23, 23.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="arm")
    # Wooden drumstick poised cleanly above left snare head so downward strike (-26..-34 deg) lands squarely on drumhead
    c.fill_capsule((25, 22), (10, 11), 1.6, 1.3, WOOD)
    c.fill_circle(9.5, 10.6, 2.6, TIP)
    # Tentacle curl gripping stick
    c.fill_circle(19.5, 20.8, 3.0, CORAL)
    open_m = np.zeros((38, 48), dtype=bool)
    open_m[11:25, 38:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [40, 18]


def make_tent_l():
    """Outer lower waving tentacle: sweeps gracefully outward-left and curls UPWARD so octopus swirls frame the kit."""
    c = ArtCanvas(46, 36)
    pts = [(40, 19), (31, 22), (21, 22), (12, 18), (8, 11), (13, 7)]
    for i in range(len(pts) - 1):
        r0 = 4.5 - i * 0.45
        r1 = 4.0 - i * 0.45
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("t")
    c.shade_crescent("t", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(31, 25.5), (21, 25.5), (13, 21.5), (9.5, 14.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="t")
    open_m = np.zeros((36, 46), dtype=bool)
    open_m[12:26, 38:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [40, 19]


def make_leg_l():
    """Bottom coiled octopus tentacle curving down and outward behind the drum kit."""
    c = ArtCanvas(38, 38)
    pts = [(29, 7), (25, 17), (20, 27), (12, 31), (6, 27)]
    for i in range(len(pts) - 1):
        r0 = 5.0 - i * 0.55
        r1 = 4.4 - i * 0.55
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL_SH)
    c.save_mask("lg")
    c.shade_crescent("lg", CORAL_DK, -1.4, -1.2)
    for sx, sy in [(22, 27), (15, 32), (9, 30.5)]:
        c.fill_circle(sx, sy, 1.4, BELLY_SH, clip="lg")
    open_m = np.zeros((38, 38), dtype=bool)
    open_m[:10, 22:35] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [29, 7]


def make_cymbal_l():
    """Left brass crash cymbal on a slim tripod stand (tilted down-right toward the octopus)."""
    c = ArtCanvas(40, 58)
    # Tripod base & slim vertical chrome stand
    c.fill_capsule((19, 15), (19, 48), 1.6, 1.6, STAND)
    c.fill_capsule((18.5, 16), (18.5, 45), 0.7, 0.7, STAND_HI)
    c.fill_capsule((19, 44), (9, 53), 1.5, 1.5, STAND)
    c.fill_capsule((19, 44), (29, 53), 1.5, 1.5, STAND)
    c.fill_capsule((19, 44), (19, 54), 1.4, 1.4, STAND)
    # Tilted golden brass crash cymbal plate (slanted slightly down-right)
    pts = [(4, 9), (12, 7), (22, 9), (34, 14), (35, 18), (26, 20), (14, 18), (4, 13)]
    c.fill_poly(pts, GOLD)
    c.save_mask("cym")
    c.shade_crescent("cym", GOLD_SH, -1.5, -2.5)
    c.stroke_spline([(6, 10), (18, 11), (32, 16)], GOLD_HI, width=1.8)
    # Brass bell dome in center of cymbal
    c.fill_ellipse(19.5, 11.2, 5.0, 2.8, GOLD_HI)
    c.fill_circle(19.5, 10.2, 1.6, STAND)
    return c.render(outline=True, outline_mode="smooth"), [19, 54]


def make_drums_front():
    """3-drum front kit prop: left crimson snare, center cream-and-coral bass drum, right sea-teal floor tom."""
    c = ArtCanvas(112, 48)

    # --- Stand legs behind drums ---
    # Left snare stand
    c.fill_capsule((21, 22), (21, 41), 1.5, 1.5, STAND)
    c.fill_capsule((21, 35), (11, 43), 1.4, 1.4, STAND)
    c.fill_capsule((21, 35), (30, 43), 1.4, 1.4, STAND)
    # Right floor tom legs
    c.fill_capsule((81, 26), (78, 43), 1.4, 1.4, STAND)
    c.fill_capsule((99, 26), (102, 43), 1.4, 1.4, STAND)
    c.fill_capsule((90, 28), (90, 44), 1.4, 1.4, STAND)
    # Center bass drum spurs
    c.fill_capsule((43, 35), (36, 44), 1.6, 1.6, STAND)
    c.fill_capsule((69, 35), (76, 44), 1.6, 1.6, STAND)

    # --- Left Crimson Snare Drum (x = 21, head at y = 11) ---
    snare_shell = [(6, 11), (36, 11), (36, 23), (21, 27), (6, 23)]
    c.fill_poly(snare_shell, DRUM_RED)
    c.save_mask("sn")
    c.shade_crescent("sn", DRUM_REDSH, -2.5, -1.8)
    for lx in (10, 17, 25, 32):
        c.fill_capsule((lx, 13), (lx, 22), 1.1, 1.1, GOLD, clip="sn")
    c.stroke_spline([(6, 22.5), (21, 26.2), (36, 22.5)], GOLD, width=2.0)
    c.fill_ellipse(21, 11.2, 15.2, 4.8, GOLD)
    c.fill_ellipse(21, 10.8, 13.0, 3.6, DRUM_TOP)

    # --- Right Sea-Teal Floor Tom (x = 91, head at y = 12) ---
    tom_shell = [(76, 12), (106, 12), (106, 28), (91, 32), (76, 28)]
    c.fill_poly(tom_shell, DRUM_TEAL)
    c.save_mask("tm")
    c.shade_crescent("tm", DRUM_TLSH, -2.5, -1.8)
    for lx in (80, 87, 95, 102):
        c.fill_capsule((lx, 14), (lx, 27), 1.1, 1.1, GOLD, clip="tm")
    c.stroke_spline([(76, 27.5), (91, 31.2), (106, 27.5)], GOLD, width=2.0)
    c.fill_ellipse(91, 12.2, 15.2, 4.8, GOLD)
    c.fill_ellipse(91, 11.8, 13.0, 3.6, DRUM_TOP)

    # --- Center Round Bass / Kick Drum (frontmost, x = 56, y = 26, r = 17) ---
    c.fill_circle(56, 26, 17.5, DRUM_RED)
    c.fill_circle(56, 26, 15.5, GOLD)
    c.fill_circle(56, 26, 13.5, DRUM_TOP)
    c.save_mask("bd")
    c.shade_crescent("bd", DRUM_TOPSH, -2.0, -2.0)
    # Cute coral wave / star badge on front bass drumhead
    c.stroke_spline([(47, 27), (51.5, 23), (56, 27), (60.5, 23), (65, 27)], CORAL, width=2.2)
    c.fill_circle(56, 21, 1.8, CORAL)

    return c.render(outline=True, outline_mode="smooth"), [56, 44]


def main():
    body_im, body_pv = make_body()
    eyes = make_eyes()
    mouths = make_mouths()

    hi_l, hi_l_pv = make_hi_arm_l()
    hi_r, hi_r_pv = mirror_part(hi_l, hi_l_pv)
    arm_l, arm_l_pv = make_arm_l()
    arm_r, arm_r_pv = mirror_part(arm_l, arm_l_pv)
    tent_l, tent_l_pv = make_tent_l()
    tent_r, tent_r_pv = mirror_part(tent_l, tent_l_pv)
    leg_l, leg_l_pv = make_leg_l()
    leg_r, leg_r_pv = mirror_part(leg_l, leg_l_pv)

    cym_l, cym_l_pv = make_cymbal_l()
    cym_r, cym_r_pv = mirror_part(cym_l, cym_l_pv)
    drums_im, drums_pv = make_drums_front()

    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv,  "parent": None,   "at": None},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": body_pv,  "parent": "body", "at": body_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": body_pv,  "parent": "body", "at": body_pv},
        {"name": "leg_l",       "file": "leg_l.png",       "pivot": leg_l_pv, "parent": "body", "at": [27, 52]},
        {"name": "leg_r",       "file": "leg_r.png",       "pivot": leg_r_pv, "parent": "body", "at": [49, 52]},
        {"name": "tent_l",      "file": "tent_l.png",      "pivot": tent_l_pv,"parent": "body", "at": [16, 46]},
        {"name": "tent_r",      "file": "tent_r.png",      "pivot": tent_r_pv,"parent": "body", "at": [60, 46]},
        {"name": "hi_arm_l",    "file": "hi_arm_l.png",    "pivot": hi_l_pv,  "parent": "body", "at": [15, 41]},
        {"name": "hi_arm_r",    "file": "hi_arm_r.png",    "pivot": hi_r_pv,  "parent": "body", "at": [61, 41]},
        {"name": "arm_l",       "file": "arm_l.png",       "pivot": arm_l_pv, "parent": "body", "at": [21, 47]},
        {"name": "arm_r",       "file": "arm_r.png",       "pivot": arm_r_pv, "parent": "body", "at": [55, 47]},
        {"name": "cymbal_l",    "file": "cymbal_l.png",    "pivot": cym_l_pv, "parent": "body", "at": [-19, 86]},
        {"name": "cymbal_r",    "file": "cymbal_r.png",    "pivot": cym_r_pv, "parent": "body", "at": [95, 86]},
        {"name": "drums_front", "file": "drums_front.png", "pivot": drums_pv, "parent": "body", "at": [38, 86]},
    ]

    images = {
        "body": body_im,
        "eyes": eyes["eyes_open.png"],
        "mouth": mouths["mouth_smile.png"],
        "leg_l": leg_l, "leg_r": leg_r,
        "tent_l": tent_l, "tent_r": tent_r,
        "hi_arm_l": hi_l, "hi_arm_r": hi_r,
        "arm_l": arm_l, "arm_r": arm_r,
        "cymbal_l": cym_l, "cymbal_r": cym_r,
        "drums_front": drums_im,
    }
    variants = {}
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "leg_l", "leg_r",
        "tent_l", "tent_r",
        "cymbal_l", "cymbal_r",
        "body", "eyes", "mouth",
        "drums_front",
        "hi_arm_l", "hi_arm_r",
        "arm_l", "arm_r",
    ]
    rig = {
        "note": "Storybook drumming octopus with plump mantle dome, 8 radiating tentacles (4 stick-wielding drumming arms + 4 curling tentacles), and a 5-piece drum kit.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 900, "root": [0, 0], "a": {"body": -3, "hi_arm_l": 16,  "hi_arm_r": -16, "arm_l": 16,  "arm_r": -16, "tent_l": 14,  "tent_r": -14}},
                {"ms": 900, "root": [0, 4], "a": {"body": 3,  "hi_arm_l": -8,  "hi_arm_r": 8,   "arm_l": -10, "arm_r": 10,  "tent_l": -14, "tent_r": 14}},
            ],
            "play": [
                {"ms": 190, "root": [-3, 3], "a": {"body": -6, "arm_l": -28, "arm_r": -44, "hi_arm_l": 36,  "hi_arm_r": 24,  "tent_l": 24,  "tent_r": -16}},
                {"ms": 190, "root": [0, -3], "a": {"body": 0,  "arm_l": 34,  "arm_r": -24, "hi_arm_l": 16,  "hi_arm_r": -20, "tent_l": -10, "tent_r": 10}},
                {"ms": 190, "root": [3, 3],  "a": {"body": 6,  "arm_l": 44,  "arm_r": 28,  "hi_arm_l": -24, "hi_arm_r": -36, "tent_l": -16, "tent_r": 24}},
                {"ms": 190, "root": [0, -3], "a": {"body": 0,  "arm_l": 24,  "arm_r": -34, "hi_arm_l": 20,  "hi_arm_r": -16, "tent_l": 10,  "tent_r": -10}},
            ],
            "dance": [
                {"ms": 160, "root": [-4, 4],  "a": {"body": -9, "arm_l": -30, "arm_r": -50, "hi_arm_l": 46,  "hi_arm_r": 26,  "tent_l": 32,  "tent_r": -22, "leg_l": 16, "leg_r": -12}},
                {"ms": 160, "root": [0, -7],  "a": {"body": 0,  "arm_l": 46,  "arm_r": -46, "hi_arm_l": 42,  "hi_arm_r": -42, "tent_l": -20, "tent_r": 20,  "leg_l": -12,"leg_r": 12}},
                {"ms": 160, "root": [4, 4],   "a": {"body": 9,  "arm_l": 50,  "arm_r": 30,  "hi_arm_l": -26, "hi_arm_r": -46, "tent_l": -22, "tent_r": 32,  "leg_l": -12,"leg_r": 16}},
                {"ms": 160, "root": [0, -7],  "a": {"body": 0,  "arm_l": 46,  "arm_r": -46, "hi_arm_l": 42,  "hi_arm_r": -42, "tent_l": -20, "tent_r": 20,  "leg_l": -12,"leg_r": 12}},
            ],
        },
    }
    bw, bh = body_im.size
    face_meta = {
        "head_shape": {"file": "body.png", "canvas": [bw, bh], "pivot": body_pv},
        "layers": {
            "eyes": {
                "canvas": [bw, bh], "pivot": body_pv, "default": "open",
                "frames": {"open": "eyes_open.png", "blink": "eyes_blink.png",
                           "happy": "eyes_happy.png", "surprised": "eyes_surprised.png"},
            },
            "mouth": {
                "canvas": [bw, bh], "pivot": body_pv, "default": "smile",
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
    # Clear any old part PNGs from the previous humanoid octopus rig
    if OUT.exists():
        for old in OUT.glob("*.png"):
            old.unlink()
    save_rig(OUT, rig, images, variants=variants, face_meta=face_meta)


if __name__ == "__main__":
    main()
