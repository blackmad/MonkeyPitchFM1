#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 MonkeyPitch FM-1 contributors
"""The octopus's storybook pixel-art drumming rig: assets/purplemonkey/rig/octopus/

  tools/make_rig_octopus.py

Tall (~114px) adorable storybook gouache coral octopus (14 parts) perched behind a
5-piece drum kit (tall left & right brass cymbals on stands, left crimson snare,
center cream-and-coral bass drum, right sea-teal floor tom).

Key geometry invariant:
  At angle 0 deg, every drumming tentacle's wooden drumstick tip sits EXACTLY ON TOP
  of its drumhead or cymbal (0 px penetration). Positive angles raise left arms UP
  above the drums; negative angles raise right arms UP above the drums. The firmware's
  Octopus drummer controller clamps left arms >= 0 and right arms <= 0 and snaps the
  exact matching arm down to 0 deg on each snare/tom/cymbal hit so sticks kiss the
  drums cleanly and never pass through them.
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
    """Tall, plump bulbous storybook octopus dome-mantle — unmistakable cute octopus silhouette."""
    c = ArtCanvas(82, 74)
    # Taller pear-bulbous octopus dome (63 px tall, 58 px wide) so Octopus matches Cat/Owl height
    mantle = [
        (41, 5),  (57, 8),  (68, 20), (70, 36),
        (66, 52), (57, 63), (48, 67), (41, 68),
        (34, 67), (25, 63), (16, 52), (12, 36),
        (14, 20), (25, 8)
    ]
    c.fill_spline(mantle, CORAL)
    c.save_mask("m")
    # Soft matte gouache crown lift & gentle bottom-right crescent shade
    c.fill_ellipse(33, 20, 17.0, 11.5, CORAL_LIT, clip="m")
    c.shade_crescent("m", CORAL_SH, -2.8, -2.8)
    # Cute matte octopus mantle spots across the taller dome
    for sx, sy, rx, ry in [
        (23, 21, 4.4, 3.1),
        (32, 13, 3.2, 2.3),
        (56, 19, 4.0, 2.9),
        (61, 30, 2.8, 2.2),
        (19, 32, 2.4, 2.0),
    ]:
        c.fill_ellipse(sx, sy, rx, ry, CORAL_HI, clip="m")
    return c.render(outline=True, outline_mode="smooth"), [41, 50]


def make_eyes():
    """Adorable low-set, wide-set glossy storybook octopus eyes (zero eyebrows, zero creepiness)."""
    w, h = 82, 74
    lx, rx, ey = 27.5, 54.5, 43.5
    out = {}

    # 1. Open: plump glossy espresso ovals with warm amber lower glow & crisp white catchlight
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey, 4.4, 5.1, INK)
        c.fill_ellipse(ex + 0.3, ey + 2.2, 2.6, 1.6, AMBER)
        c.fill_ellipse(ex, ey + 0.6, 2.4, 2.2, INK)
        c.fill_circle(ex - 1.5, ey - 1.8, 1.6, WHITE)
        c.fill_circle(ex + 1.6, ey + 1.5, 0.8, WHITE)
    out["eyes_open.png"] = c.render(outline=False)

    # 2. Blink: gentle soft curved closed eyes
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.stroke_spline([(ex - 4.3, ey + 0.6), (ex, ey + 2.7), (ex + 4.3, ey + 0.6)], INK, width=2.3)
    out["eyes_blink.png"] = c.render(outline=False)

    # 3. Happy: joyful upturned smiling arches (^ ^)
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.stroke_spline([(ex - 4.5, ey + 1.5), (ex, ey - 2.4), (ex + 4.5, ey + 1.5)], INK, width=2.5)
    out["eyes_happy.png"] = c.render(outline=False)

    # 4. Surprised: slightly taller extra-sparkly glossy ovals
    c = ArtCanvas(w, h)
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey - 0.3, 4.7, 5.7, INK)
        c.fill_ellipse(ex + 0.2, ey + 2.3, 2.7, 1.6, AMBER)
        c.fill_ellipse(ex, ey + 0.6, 2.5, 2.3, INK)
        c.fill_circle(ex - 1.6, ey - 2.1, 1.9, WHITE)
        c.fill_circle(ex + 1.7, ey + 1.6, 0.9, WHITE)
    out["eyes_surprised.png"] = c.render(outline=False)

    return out


def make_mouths():
    """Tiny sweet storybook octopus mouths nestled right between the eyes."""
    w, h = 82, 74
    cx, cy = 41.0, 49.0
    out = {}

    c = ArtCanvas(w, h)
    c.stroke_spline([(cx - 4.5, cy - 0.6), (cx, cy + 2.4), (cx + 4.5, cy - 0.6)], INK, width=2.1)
    out["mouth_smile.png"] = c.render(outline=False)

    c = ArtCanvas(w, h)
    c.fill_ellipse(cx, cy + 1.2, 3.4, 3.8, INK)
    c.fill_ellipse(cx, cy + 1.3, 2.1, 2.5, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.5, 1.7, 1.1, TONGUE)
    out["mouth_sing.png"] = c.render(outline=False)

    c = ArtCanvas(w, h)
    c.fill_poly([(cx - 5.5, cy - 0.6), (cx + 5.5, cy - 0.6), (cx + 4.2, cy + 3.4),
                 (cx, cy + 4.7), (cx - 4.2, cy + 3.4)], INK)
    c.fill_poly([(cx - 3.8, cy + 0.5), (cx + 3.8, cy + 0.5), (cx + 2.8, cy + 2.6),
                 (cx, cy + 3.4), (cx - 2.8, cy + 2.6)], MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.5, 2.3, 1.2, TONGUE)
    out["mouth_happy.png"] = c.render(outline=False)

    c = ArtCanvas(w, h)
    c.stroke_spline([(cx - 3.4, cy + 0.7), (cx, cy + 1.9), (cx + 3.4, cy + 0.7)], INK, width=1.9)
    out["mouth_sleepy.png"] = c.render(outline=False)

    return out


def make_hi_arm_l():
    """Upper-left cymbal-drumming tentacle.
    At 0 deg, drumstick tip sits at (6, 21) -> body (-22, 54), kissing the exact top
    surface of the left brass crash cymbal. Positive angles lift it HIGH above the cymbal."""
    c = ArtCanvas(52, 38)
    pts = [(45, 22), (36, 20), (27, 17), (19, 15), (15, 18)]
    for i in range(len(pts) - 1):
        r0 = 4.8 - i * 0.48
        r1 = 4.3 - i * 0.48
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("arm")
    c.shade_crescent("arm", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(36, 23.5), (27, 20.5), (19, 18.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="arm")
    # Wooden drumstick reaching cleanly onto top of left crash cymbal at (6, 21)
    c.fill_capsule((23, 14), (6.5, 20.5), 1.6, 1.3, WOOD)
    c.fill_circle(6.0, 20.8, 2.5, TIP)
    c.fill_circle(16.0, 16.8, 2.9, CORAL)
    open_m = np.zeros((38, 52), dtype=bool)
    open_m[15:29, 43:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [45, 22]


def make_arm_l():
    """Mid-left snare-drumming tentacle.
    At 0 deg, drumstick tip sits at (22, 23) -> body (3, 70), kissing the exact center
    of the left crimson snare drumhead. Positive angles lift it HIGH above the snare."""
    c = ArtCanvas(50, 36)
    pts = [(43, 13), (34, 15), (26, 19), (20, 21)]
    for i in range(len(pts) - 1):
        r0 = 5.0 - i * 0.50
        r1 = 4.5 - i * 0.50
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("arm")
    c.shade_crescent("arm", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(34, 18.5), (27, 22.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="arm")
    # Wooden drumstick angled cleanly down-left so cream tip kisses snare center (18, 23)
    c.fill_capsule((31, 18), (16.5, 23.5), 1.6, 1.3, WOOD)
    c.fill_circle(16.0, 23.8, 2.6, TIP)
    c.fill_circle(23.5, 20.5, 3.0, CORAL)
    open_m = np.zeros((36, 50), dtype=bool)
    open_m[6:20, 41:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [43, 13]


def make_tent_l():
    """Outer waving tentacle curling playfully UP behind the left cymbal with cream suction cups."""
    c = ArtCanvas(48, 38)
    pts = [(42, 21), (32, 24), (21, 23), (12, 18), (8, 11), (13, 7)]
    for i in range(len(pts) - 1):
        r0 = 4.6 - i * 0.45
        r1 = 4.1 - i * 0.45
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL)
    c.save_mask("t")
    c.shade_crescent("t", CORAL_SH, -1.5, -1.5)
    for sx, sy in [(32, 27.5), (21, 26.5), (13, 21.5), (9.5, 14.5)]:
        c.fill_circle(sx, sy, 1.5, BELLY, clip="t")
    open_m = np.zeros((38, 48), dtype=bool)
    open_m[14:28, 40:] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [42, 21]


def make_leg_l():
    """Bottom coiled octopus tentacle curving down and outward behind the drum kit to the floor."""
    c = ArtCanvas(42, 52)
    pts = [(32, 7), (28, 20), (22, 35), (13, 44), (6, 39)]
    for i in range(len(pts) - 1):
        r0 = 5.2 - i * 0.50
        r1 = 4.6 - i * 0.50
        c.fill_capsule(pts[i], pts[i + 1], r0, r1, CORAL_SH)
    c.save_mask("lg")
    c.shade_crescent("lg", CORAL_DK, -1.4, -1.2)
    for sx, sy in [(25, 34), (17, 44), (10, 44)]:
        c.fill_circle(sx, sy, 1.5, BELLY_SH, clip="lg")
    open_m = np.zeros((52, 42), dtype=bool)
    open_m[:10, 25:38] = True
    return c.render(outline=True, outline_mode="4", open_outline_mask=open_m), [32, 7]


def make_cymbal_l():
    """Tall slim brass crash cymbal on tripod stand (top brass plate sits at body y=54)."""
    c = ArtCanvas(42, 72)
    # Tall slim chrome stand & sturdy tripod base
    c.fill_capsule((21, 16), (21, 61), 1.7, 1.7, STAND)
    c.fill_capsule((20.5, 17), (20.5, 58), 0.7, 0.7, STAND_HI)
    c.fill_capsule((21, 56), (9, 67), 1.6, 1.6, STAND)
    c.fill_capsule((21, 56), (33, 67), 1.6, 1.6, STAND)
    c.fill_capsule((21, 56), (21, 68), 1.5, 1.5, STAND)
    # Tilted gleaming golden brass crash cymbal (slanted down-right toward octopus)
    pts = [(4, 10), (13, 8), (24, 10), (37, 15), (38, 19), (28, 21), (15, 19), (4, 14)]
    c.fill_poly(pts, GOLD)
    c.save_mask("cym")
    c.shade_crescent("cym", GOLD_SH, -1.5, -2.5)
    c.stroke_spline([(6, 11), (19, 12), (35, 17)], GOLD_HI, width=1.8)
    c.fill_ellipse(21.0, 12.2, 5.2, 2.9, GOLD_HI)
    c.fill_circle(21.0, 11.2, 1.6, STAND)
    return c.render(outline=True, outline_mode="smooth"), [21, 68]


def make_drums_front():
    """Taller 3-drum front kit prop: left crimson snare, center bass drum, right sea-teal floor tom.
    Snare top head at (20, 13) -> body (3, 70); tom top head at (96, 13) -> body (79, 70)."""
    c = ArtCanvas(116, 56)

    # --- Hardware stands behind drums ---
    # Left snare stand
    c.fill_capsule((20, 25), (20, 48), 1.6, 1.6, STAND)
    c.fill_capsule((20, 41), (10, 51), 1.5, 1.5, STAND)
    c.fill_capsule((20, 41), (30, 51), 1.5, 1.5, STAND)
    # Right floor tom legs
    c.fill_capsule((85, 30), (82, 51), 1.5, 1.5, STAND)
    c.fill_capsule((105, 30), (108, 51), 1.5, 1.5, STAND)
    c.fill_capsule((95, 32), (95, 52), 1.5, 1.5, STAND)
    # Center bass drum spurs
    c.fill_capsule((43, 42), (36, 52), 1.7, 1.7, STAND)
    c.fill_capsule((73, 42), (80, 52), 1.7, 1.7, STAND)

    # --- Left Crimson Snare Drum (x = 20, top head center at y = 13) ---
    snare_shell = [(5, 13), (35, 13), (35, 26), (20, 30), (5, 26)]
    c.fill_poly(snare_shell, DRUM_RED)
    c.save_mask("sn")
    c.shade_crescent("sn", DRUM_REDSH, -2.5, -1.8)
    for lx in (9, 16, 24, 31):
        c.fill_capsule((lx, 15), (lx, 25), 1.1, 1.1, GOLD, clip="sn")
    c.stroke_spline([(5, 25.5), (20, 29.2), (35, 25.5)], GOLD, width=2.1)
    c.fill_ellipse(20, 13.2, 15.5, 5.0, GOLD)
    c.fill_ellipse(20, 12.8, 13.2, 3.8, DRUM_TOP)

    # --- Right Sea-Teal Floor Tom (x = 96, top head center at y = 13) ---
    tom_shell = [(81, 13), (111, 13), (111, 32), (96, 36), (81, 32)]
    c.fill_poly(tom_shell, DRUM_TEAL)
    c.save_mask("tm")
    c.shade_crescent("tm", DRUM_TLSH, -2.5, -1.8)
    for lx in (85, 92, 100, 107):
        c.fill_capsule((lx, 15), (lx, 31), 1.1, 1.1, GOLD, clip="tm")
    c.stroke_spline([(81, 31.5), (96, 35.2), (111, 31.5)], GOLD, width=2.1)
    c.fill_ellipse(96, 13.2, 15.5, 5.0, GOLD)
    c.fill_ellipse(96, 12.8, 13.2, 3.8, DRUM_TOP)

    # --- Center Round Bass / Kick Drum (frontmost, x = 58, y = 31, r = 19.5) ---
    c.fill_circle(58, 31, 19.8, DRUM_RED)
    c.fill_circle(58, 31, 17.6, GOLD)
    c.fill_circle(58, 31, 15.4, DRUM_TOP)
    c.save_mask("bd")
    c.shade_crescent("bd", DRUM_TOPSH, -2.2, -2.2)
    c.stroke_spline([(48, 32), (53, 27.5), (58, 32), (63, 27.5), (68, 32)], CORAL, width=2.4)
    c.fill_circle(58, 25, 2.0, CORAL)

    return c.render(outline=True, outline_mode="smooth"), [58, 52]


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

    # Exact part indices relied on by firmware/src/pm_rig.c Octopus drummer controller:
    #   7=hi_arm_l, 8=hi_arm_r, 9=arm_l, 10=arm_r, 11=cymbal_l, 12=cymbal_r, 13=drums_front
    parts_spec = [
        {"name": "body",        "file": "body.png",        "pivot": body_pv,  "parent": None,   "at": None},
        {"name": "eyes",        "file": "eyes_open.png",   "pivot": body_pv,  "parent": "body", "at": body_pv},
        {"name": "mouth",       "file": "mouth_smile.png", "pivot": body_pv,  "parent": "body", "at": body_pv},
        {"name": "leg_l",       "file": "leg_l.png",       "pivot": leg_l_pv, "parent": "body", "at": [28, 63]},
        {"name": "leg_r",       "file": "leg_r.png",       "pivot": leg_r_pv, "parent": "body", "at": [54, 63]},
        {"name": "tent_l",      "file": "tent_l.png",      "pivot": tent_l_pv,"parent": "body", "at": [17, 57]},
        {"name": "tent_r",      "file": "tent_r.png",      "pivot": tent_r_pv,"parent": "body", "at": [65, 57]},
        {"name": "hi_arm_l",    "file": "hi_arm_l.png",    "pivot": hi_l_pv,  "parent": "body", "at": [17, 54]},
        {"name": "hi_arm_r",    "file": "hi_arm_r.png",    "pivot": hi_r_pv,  "parent": "body", "at": [65, 54]},
        {"name": "arm_l",       "file": "arm_l.png",       "pivot": arm_l_pv, "parent": "body", "at": [29, 59]},
        {"name": "arm_r",       "file": "arm_r.png",       "pivot": arm_r_pv, "parent": "body", "at": [53, 59]},
        {"name": "cymbal_l",    "file": "cymbal_l.png",    "pivot": cym_l_pv, "parent": "body", "at": [-21, 108]},
        {"name": "cymbal_r",    "file": "cymbal_r.png",    "pivot": cym_r_pv, "parent": "body", "at": [103, 108]},
        {"name": "drums_front", "file": "drums_front.png", "pivot": drums_pv, "parent": "body", "at": [41, 108]},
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
        "note": "Tall storybook drumming octopus with 5-piece kit and 0-deg exact drumhead contact geometry.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 900, "root": [0, 0],  "a": {"body": -2, "hi_arm_l": 36, "hi_arm_r": -36, "arm_l": 46, "arm_r": -46, "tent_l": 16,  "tent_r": -16}},
                {"ms": 900, "root": [0, -3], "a": {"body": 2,  "hi_arm_l": 28, "hi_arm_r": -28, "arm_l": 36, "arm_r": -36, "tent_l": -12, "tent_r": 12}},
            ],
            "play": [
                {"ms": 190, "root": [-2, 0],  "a": {"body": -5, "arm_l": 26, "arm_r": -44, "hi_arm_l": 36, "hi_arm_r": -24, "tent_l": 22,  "tent_r": -14}},
                {"ms": 190, "root": [0, -4],  "a": {"body": 0,  "arm_l": 38, "arm_r": -38, "hi_arm_l": 32, "hi_arm_r": -32, "tent_l": -10, "tent_r": 10}},
                {"ms": 190, "root": [2, 0],   "a": {"body": 5,  "arm_l": 44, "arm_r": -26, "hi_arm_l": 24, "hi_arm_r": -36, "tent_l": -14, "tent_r": 22}},
                {"ms": 190, "root": [0, -4],  "a": {"body": 0,  "arm_l": 38, "arm_r": -38, "hi_arm_l": 32, "hi_arm_r": -32, "tent_l": 10,  "tent_r": -10}},
            ],
            "dance": [
                {"ms": 160, "root": [-3, 0],  "a": {"body": -7, "arm_l": 28, "arm_r": -50, "hi_arm_l": 44, "hi_arm_r": -26, "tent_l": 30,  "tent_r": -20, "leg_l": 14,  "leg_r": -10}},
                {"ms": 160, "root": [0, -7],  "a": {"body": 0,  "arm_l": 48, "arm_r": -48, "hi_arm_l": 42, "hi_arm_r": -42, "tent_l": -18, "tent_r": 18,  "leg_l": -10, "leg_r": 10}},
                {"ms": 160, "root": [3, 0],   "a": {"body": 7,  "arm_l": 50, "arm_r": -28, "hi_arm_l": 26, "hi_arm_r": -44, "tent_l": -20, "tent_r": 30,  "leg_l": -10, "leg_r": 14}},
                {"ms": 160, "root": [0, -7],  "a": {"body": 0,  "arm_l": 48, "arm_r": -48, "hi_arm_l": 42, "hi_arm_r": -42, "tent_l": -18, "tent_r": 18,  "leg_l": -10, "leg_r": 10}},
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
    if OUT.exists():
        for old in OUT.glob("*.png"):
            old.unlink()
    save_rig(OUT, rig, images, variants=variants, face_meta=face_meta)


if __name__ == "__main__":
    main()
