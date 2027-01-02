#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 MonkeyPitch FM-1 contributors
"""The hidden dad's storybook pixel-art rig: assets/purplemonkey/rig/dad/

  tools/make_rig_dad.py

A quintessential millennial dad (~115 px tall, 18 parts), chibi storybook proportions
like Cat and Dog (big head, chunky limbs, rounded belly): soft brown hair with a
cowlick, close-set small eyes and a dainty mouth (the house style), a muted sage polo
shirt with a collar and buttons, khaki cargo shorts with pocket flaps, cream crew socks
with a polo-sage cuff stripe, brown leather sandals worn WITH the socks, and a BBQ
spatula (wooden handle, slotted steel blade) in his right hand.

Hierarchy follows the turtle's (tools/make_rig_turtle.py) so gen_pm_rig.py's default
reactions (forearm/hand strikes, head_shape + neck nods), default head bob and the
planted-feet knee IK (moves.json "planted") all apply unchanged:
  body -> neck -> head_shape -> eyes, mouth
  body -> upper_arm_l/r -> forearm_l/r -> hand_l/r (hand_r -> spatula)
  body -> upper_leg_l/r -> lower_leg_l/r -> foot_l/r

Angles are visually clockwise degrees: positive raises the LEFT arm out to the side,
negative raises the RIGHT arm out (the octopus's convention, make_rig_octopus.py).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_art_lib import ArtCanvas, INK, compute_feet, mirror_part, save_rig

OUT = Path(__file__).resolve().parent.parent / "assets/purplemonkey/rig/dad"

# Warm muted storybook gouache palette (matches Cat & Dog's friendly matte warmth;
# flat colors, no plastic gradients, no bright blush circles)
SKIN       = (230, 184, 148)   # warm storybook skin
SKIN_SH    = (198, 150, 118)   # gentle edge crescent shadow
SKIN_LIT   = (242, 204, 170)   # soft top-left gouache lift
HAIR       = (124, 92, 64)     # soft millennial brown
HAIR_SH    = (98, 70, 50)      # hair underside
POLO       = (96, 138, 122)    # muted sage polo shirt
POLO_SH    = (72, 106, 94)     # polo shadow / hem
POLO_LIT   = (118, 160, 142)   # polo top-left lift
COLLAR     = (78, 114, 100)    # collar, button placket
KHAKI      = (190, 166, 122)   # cargo shorts
KHAKI_SH   = (158, 136, 98)    # shorts shadow
KHAKI_DK   = (132, 112, 80)    # cargo pocket flaps
SOCK       = (240, 234, 218)   # cream crew socks
SOCK_SH    = (210, 202, 184)   # sock shadow
SOCK_STRIPE = (96, 138, 122)   # the sock cuff stripe, the polo's own sage
SANDAL     = (150, 108, 74)    # brown leather sandal sole
SANDAL_SH  = (116, 82, 56)     # sole underside
SANDAL_STRAP = (176, 132, 92)  # leather straps
WOOD       = (202, 148, 86)    # spatula handle
WOOD_SH    = (172, 120, 66)    # handle shadow
METAL      = (178, 182, 190)   # spatula blade steel
METAL_HI   = (216, 220, 226)   # blade sheen
METAL_SH   = (140, 144, 152)   # blade slots / underside
WHITE      = (252, 250, 246)   # eye catchlights
MOUTH_IN   = (96, 36, 44)
TONGUE     = (216, 118, 118)

BODY_W, BODY_H = 64, 54
BODY_PV = [32, 5]                      # the root pivot: the neck's base
HEAD_W, HEAD_H = 44, 42
HEAD_PV = [22, 36]                     # the head's pivot: under the chin, on the neck


def make_body():
    """Polo shirt over a pleasantly rounded dad belly, cargo shorts below."""
    c = ArtCanvas(BODY_W, BODY_H)
    # cargo shorts first (the polo hem overlaps their top)
    shorts = [(18, 36), (46, 36), (50, 48), (40, 52), (32, 47), (24, 52), (14, 48)]
    c.fill_spline(shorts, KHAKI)
    c.save_mask("shorts")
    c.shade_crescent("shorts", KHAKI_SH, 2.0, 2.0)
    for px in (15, 43):                                   # cargo pocket flaps, both sides
        c.fill_poly([(px, 40), (px + 6, 40), (px + 6, 45), (px, 45)], KHAKI_DK)
    # the polo: shoulders, a rounded belly, a straight hem over the shorts
    torso = [(32, 3), (45, 7), (51, 14), (52, 26), (49, 36), (42, 42), (32, 43),
             (22, 42), (15, 36), (12, 26), (13, 14), (19, 7)]
    c.fill_spline(torso, POLO)
    c.save_mask("all")
    c.mask_subtract("torso", "all", "shorts")             # the polo alone, not the shorts under it
    c.fill_ellipse(25, 15, 10.0, 8.0, POLO_LIT, clip="torso")    # top-left gouache lift
    c.shade_crescent("torso", POLO_SH, 2.2, 2.2)                 # bottom-right crescent
    c.fill_poly([(14, 38), (50, 38), (50, 42), (14, 42)], POLO_SH, clip="torso")  # hem band
    # collar: a V-neck with two flaps, and the button placket
    c.fill_poly([(25, 4), (32, 13), (39, 4), (36, 3), (32, 9), (28, 3)], COLLAR, clip="torso")
    c.fill_poly([(30, 11), (34, 11), (34, 38), (30, 38)], COLLAR, clip="torso")
    for by in (16, 22, 28):
        c.fill_circle(32, by, 1.0, POLO_LIT, clip="torso")
    return c.render(outline=True, outline_mode="smooth"), BODY_PV


def make_neck():
    """Barely there: the head sits almost on the collar."""
    c = ArtCanvas(13, 10)
    c.fill_capsule((6.5, 4), (6.5, 7), 5.0, 5.2, SKIN)
    c.save_mask("n")
    c.shade_crescent("n", SKIN_SH, 1.6, 1.6)
    return c.render(outline=True, outline_mode="smooth"), [6, 8]


def make_head():
    """Big round storybook head, soft brown hair with a cowlick, small ears."""
    c = ArtCanvas(HEAD_W, HEAD_H)
    c.fill_ellipse(22, 18, 15.5, 14.5, SKIN)
    c.save_mask("head")
    c.fill_ellipse(16, 11, 8.0, 6.0, SKIN_LIT, clip="head")       # top-left lift
    c.shade_crescent("head", SKIN_SH, 2.2, 1.7)                   # gentle bottom-right crescent
    for ex in (6.2, 37.8):                                        # small ears
        c.fill_ellipse(ex, 21, 2.2, 3.0, SKIN)
        c.fill_ellipse(ex, 21, 1.1, 1.7, SKIN_SH)
    c.save_mask("headears")
    # hair: a soft cap with a side sweep and one cowlick
    hair = [(22, 2.5), (31, 3.5), (37, 7), (39, 13), (35, 10.5), (29, 7.5), (22, 6.5),
            (15, 7.5), (9, 10.5), (5, 13), (7, 7), (13, 3.5)]
    c.fill_spline(hair, HAIR)
    c.fill_capsule((22, 3), (26, 0.5), 1.4, 1.0, HAIR)             # the cowlick
    for sx in (7.6, 36.4):                                         # short sideburns
        c.fill_capsule((sx, 13), (sx, 16), 1.4, 1.2, HAIR)
    c.save_mask("all")
    c.mask_subtract("hair", "all", "headears")            # the hair alone, not the head under it
    c.shade_crescent("hair", HAIR_SH, 1.8, 1.8)
    return c.render(outline=True, outline_mode="smooth"), HEAD_PV


def make_eyes():
    """Close-set small storybook eyes (the house style: no creepiness, big catchlights)."""
    w, h = HEAD_W, HEAD_H
    lx, rx, ey = 17.0, 27.0, 20.0
    out = {}
    c = ArtCanvas(w, h)                                            # open
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey, 2.4, 2.8, INK)
        c.fill_circle(ex - 0.8, ey - 1.0, 0.85, WHITE)
    out["eyes_open.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # blink
    for ex in (lx, rx):
        c.stroke_spline([(ex - 2.5, ey + 0.3), (ex, ey + 1.8), (ex + 2.5, ey + 0.3)], INK, width=1.8)
    out["eyes_blink.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # happy (^ ^)
    for ex in (lx, rx):
        c.stroke_spline([(ex - 2.7, ey + 1.1), (ex, ey - 1.4), (ex + 2.7, ey + 1.1)], INK, width=2.0)
    out["eyes_happy.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # surprised
    for ex in (lx, rx):
        c.fill_ellipse(ex, ey - 0.2, 2.7, 3.2, INK)
        c.fill_circle(ex - 0.9, ey - 1.3, 1.0, WHITE)
    out["eyes_surprised.png"] = c.render(outline=False)
    return out


def make_mouths():
    """Dainty small mouths right under the eyes."""
    w, h = HEAD_W, HEAD_H
    cx, cy = 22.0, 28.0
    out = {}
    c = ArtCanvas(w, h)                                            # smile
    c.stroke_spline([(cx - 3.6, cy - 0.4), (cx, cy + 1.6), (cx + 3.6, cy - 0.4)], INK, width=1.6)
    out["mouth_smile.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # sing
    c.fill_ellipse(cx, cy + 0.9, 2.5, 2.9, INK)
    c.fill_ellipse(cx, cy + 1.1, 1.6, 1.9, MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.0, 1.2, 0.8, TONGUE)
    out["mouth_sing.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # happy (open smile)
    c.fill_poly([(cx - 4.0, cy - 0.7), (cx + 4.0, cy - 0.7), (cx + 3.0, cy + 2.2),
                 (cx, cy + 3.3), (cx - 3.0, cy + 2.2)], INK)
    c.fill_poly([(cx - 2.7, cy + 0.2), (cx + 2.7, cy + 0.2), (cx + 1.9, cy + 1.9),
                 (cx, cy + 2.6), (cx - 1.9, cy + 1.9)], MOUTH_IN)
    c.fill_ellipse(cx, cy + 2.0, 1.5, 0.8, TONGUE)
    out["mouth_happy.png"] = c.render(outline=False)
    c = ArtCanvas(w, h)                                            # sleepy
    c.stroke_spline([(cx - 3.0, cy + 0.4), (cx, cy + 1.3), (cx + 3.0, cy + 0.4)], INK, width=1.4)
    out["mouth_sleepy.png"] = c.render(outline=False)
    return out


def make_upper_arm_l():
    """Polo sleeve + chunky upper arm; pivot at the shoulder. Positive swings it out."""
    c = ArtCanvas(14, 18)
    c.fill_capsule((7, 4), (7, 9), 5.0, 4.8, POLO)                  # the sleeve
    c.save_mask("sl")
    c.shade_crescent("sl", POLO_SH, 1.6, 1.6)
    c.fill_capsule((7, 9), (7, 15), 4.4, 4.0, SKIN)                 # the arm
    c.save_mask("all")
    c.mask_subtract("ua", "all", "sl")                     # the arm alone, not the sleeve
    c.shade_crescent("ua", SKIN_SH, 1.5, 1.5)
    return c.render(outline=True, outline_mode="smooth"), [7, 4]


def make_forearm_l():
    c = ArtCanvas(12, 14)
    c.fill_capsule((6, 3), (6, 11), 4.0, 3.5, SKIN)
    c.save_mask("fa")
    c.shade_crescent("fa", SKIN_SH, 1.4, 1.4)
    return c.render(outline=True, outline_mode="smooth"), [6, 3]


def make_hand_l():
    c = ArtCanvas(12, 12)
    c.fill_circle(6, 6.5, 4.0, SKIN)
    c.fill_circle(3.0, 4.5, 1.8, SKIN)                              # the thumb
    c.save_mask("h")
    c.shade_crescent("h", SKIN_SH, 1.3, 1.3)
    return c.render(outline=True, outline_mode="smooth"), [6, 3]


def make_spatula():
    """The BBQ spatula: short wooden handle, flat slotted steel blade. In the right hand."""
    c = ArtCanvas(13, 36)
    c.fill_capsule((6, 4), (6, 19), 1.9, 1.9, WOOD)
    c.save_mask("wd")
    c.shade_crescent("wd", WOOD_SH, 1.0, 1.0)
    c.fill_capsule((6, 19), (6, 22), 1.4, 2.6, METAL_SH)            # the blade's neck
    c.fill_poly([(1.5, 22), (11.5, 22), (11.5, 33), (10, 34.5), (3, 34.5), (1.5, 33)], METAL)
    c.fill_poly([(1.5, 22), (11.5, 22), (11.5, 24), (1.5, 24)], METAL_HI)   # the blade's sheen
    for sx in (4.0, 6.5, 9.0):                                      # the slots
        c.fill_capsule((sx, 26), (sx, 32.5), 0.7, 0.7, METAL_SH)
    c.save_mask("all")
    c.mask_subtract("bl", "all", "wd")                     # the blade alone, not the handle
    c.shade_crescent("bl", METAL_SH, 1.2, 1.2)
    return c.render(outline=True, outline_mode="smooth"), [6, 4]


def make_upper_leg_l():
    """A chunky cargo-short leg; pivot at the hip."""
    c = ArtCanvas(18, 22)
    c.fill_capsule((9, 3), (9, 18), 7.0, 6.2, KHAKI)
    c.save_mask("ul")
    c.shade_crescent("ul", KHAKI_SH, 1.8, 1.8)
    c.fill_poly([(1, 6), (6, 6), (6, 11), (1, 11)], KHAKI_DK)       # the cargo pocket
    return c.render(outline=True, outline_mode="smooth"), [9, 3]


def make_lower_leg_l():
    """Skin shin into a cream crew sock with the polo's sage stripe."""
    c = ArtCanvas(14, 24)
    c.fill_capsule((7, 3), (7, 12), 4.2, 3.8, SKIN)
    c.save_mask("ll")
    c.shade_crescent("ll", SKIN_SH, 1.4, 1.4)
    c.fill_capsule((7, 12), (7, 21), 4.4, 4.1, SOCK)
    c.save_mask("all")
    c.mask_subtract("sk", "all", "ll")                     # the sock alone, not the shin
    c.shade_crescent("sk", SOCK_SH, 1.4, 1.4)
    c.fill_capsule((3.0, 14.5), (11.0, 14.5), 1.1, 1.1, SOCK_STRIPE, clip="sk")
    return c.render(outline=True, outline_mode="smooth"), [7, 3]


def make_foot_l():
    """A brown leather sandal worn WITH the sock: sole, toes, two straps."""
    c = ArtCanvas(20, 11)
    c.fill_poly([(2, 6), (18, 6), (19, 8.5), (17, 10), (3, 10), (1, 8.5)], SANDAL)
    c.save_mask("so")
    c.shade_crescent("so", SANDAL_SH, 1.4, 1.4)
    c.fill_ellipse(10, 4.8, 7.0, 3.0, SKIN)                         # the foot in the sandal
    for tx in (6.0, 10.0, 14.0):                                    # toes
        c.fill_circle(tx, 2.6, 1.4, SKIN_LIT)
    c.fill_capsule((4.5, 3.6), (8.5, 6.6), 1.2, 1.2, SANDAL_STRAP)  # the straps
    c.fill_capsule((15.5, 3.6), (11.5, 6.6), 1.2, 1.2, SANDAL_STRAP)
    return c.render(outline=True, outline_mode="smooth"), [10, 3]


def main():
    body_im, body_pv = make_body()
    neck_im, neck_pv = make_neck()
    head_im, head_pv = make_head()
    eyes = make_eyes()
    mouths = make_mouths()

    ua_l, ua_l_pv = make_upper_arm_l()
    ua_r, ua_r_pv = mirror_part(ua_l, ua_l_pv)
    fa_l, fa_l_pv = make_forearm_l()
    fa_r, fa_r_pv = mirror_part(fa_l, fa_l_pv)
    ha_l, ha_l_pv = make_hand_l()
    ha_r, ha_r_pv = mirror_part(ha_l, ha_l_pv)
    spa_im, spa_pv = make_spatula()

    ul_l, ul_l_pv = make_upper_leg_l()
    ul_r, ul_r_pv = mirror_part(ul_l, ul_l_pv)
    ll_l, ll_l_pv = make_lower_leg_l()
    ll_r, ll_r_pv = mirror_part(ll_l, ll_l_pv)
    ft_l, ft_l_pv = make_foot_l()
    ft_r, ft_r_pv = mirror_part(ft_l, ft_l_pv)

    parts_spec = [
        {"name": "body",         "file": "body.png",         "pivot": body_pv,  "parent": None,          "at": None},
        {"name": "neck",         "file": "neck.png",         "pivot": neck_pv,  "parent": "body",        "at": [32, 3]},
        {"name": "head_shape",   "file": "head_shape.png",   "pivot": head_pv,  "parent": "neck",        "at": [6, 7]},
        {"name": "eyes",         "file": "eyes_open.png",    "pivot": head_pv,  "parent": "head_shape",  "at": head_pv},
        {"name": "mouth",        "file": "mouth_smile.png",  "pivot": head_pv,  "parent": "head_shape",  "at": head_pv},
        {"name": "upper_arm_l",  "file": "upper_arm_l.png",  "pivot": ua_l_pv,  "parent": "body",        "at": [15, 15]},
        {"name": "forearm_l",    "file": "forearm_l.png",    "pivot": fa_l_pv,  "parent": "upper_arm_l", "at": [7, 14]},
        {"name": "hand_l",       "file": "hand_l.png",       "pivot": ha_l_pv,  "parent": "forearm_l",   "at": [6, 10]},
        {"name": "upper_arm_r",  "file": "upper_arm_r.png",  "pivot": ua_r_pv,  "parent": "body",        "at": [49, 15]},
        {"name": "forearm_r",    "file": "forearm_r.png",    "pivot": fa_r_pv,  "parent": "upper_arm_r", "at": [ua_r.width - 1 - 7, 14]},
        {"name": "hand_r",       "file": "hand_r.png",       "pivot": ha_r_pv,  "parent": "forearm_r",   "at": [fa_r.width - 1 - 6, 10]},
        {"name": "spatula",      "file": "spatula.png",      "pivot": spa_pv,   "parent": "hand_r",      "at": [ha_r.width - 1 - 6, 6]},
        {"name": "upper_leg_l",  "file": "upper_leg_l.png",  "pivot": ul_l_pv,  "parent": "body",        "at": [22, 44]},
        {"name": "lower_leg_l",  "file": "lower_leg_l.png",  "pivot": ll_l_pv,  "parent": "upper_leg_l", "at": [9, 17]},
        {"name": "foot_l",       "file": "foot_l.png",       "pivot": ft_l_pv,  "parent": "lower_leg_l", "at": [7, 20]},
        {"name": "upper_leg_r",  "file": "upper_leg_r.png",  "pivot": ul_r_pv,  "parent": "body",        "at": [42, 44]},
        {"name": "lower_leg_r",  "file": "lower_leg_r.png",  "pivot": ll_r_pv,  "parent": "upper_leg_r", "at": [ul_r.width - 1 - 9, 17]},
        {"name": "foot_r",       "file": "foot_r.png",       "pivot": ft_r_pv,  "parent": "lower_leg_r", "at": [ll_r.width - 1 - 7, 20]},
    ]

    images = {
        "body": body_im, "neck": neck_im, "head_shape": head_im,
        "eyes": eyes["eyes_open.png"], "mouth": mouths["mouth_smile.png"],
        "upper_arm_l": ua_l, "forearm_l": fa_l, "hand_l": ha_l,
        "upper_arm_r": ua_r, "forearm_r": fa_r, "hand_r": ha_r,
        "spatula": spa_im,
        "upper_leg_l": ul_l, "lower_leg_l": ll_l, "foot_l": ft_l,
        "upper_leg_r": ul_r, "lower_leg_r": ll_r, "foot_r": ft_r,
    }
    variants = {}
    variants.update(eyes)
    variants.update(mouths)

    feet = compute_feet(parts_spec, images)
    order = [
        "upper_leg_l", "upper_leg_r", "lower_leg_l", "lower_leg_r", "foot_l", "foot_r",
        "body", "neck", "head_shape", "eyes", "mouth",
        "upper_arm_l", "upper_arm_r", "forearm_l", "forearm_r", "hand_l", "hand_r", "spatula",
    ]
    rig = {
        "note": "The hidden millennial dad: sage polo, cargo shorts, socks with sandals, BBQ spatula.",
        "feet": feet,
        "parts": parts_spec,
        "order": order,
        "anims": {
            "idle": [
                {"ms": 1400, "root": [0, 0],  "a": {"body": -1.5, "neck": 1, "head_shape": 1.5,
                                                     "upper_arm_l": 5, "upper_arm_r": -5,
                                                     "forearm_l": 3, "forearm_r": -3, "spatula": 4}},
                {"ms": 1400, "root": [0, -2], "a": {"body": 1.5, "neck": -1, "head_shape": -1.5,
                                                     "upper_arm_l": 8, "upper_arm_r": -8,
                                                     "forearm_l": 5, "forearm_r": -5, "spatula": -4}},
            ],
            "play": [
                {"ms": 220, "root": [-2, 0], "a": {"body": -4, "neck": -2, "head_shape": -5,
                                                    "upper_arm_l": 14, "forearm_l": 8,
                                                    "upper_arm_r": -34, "forearm_r": -26, "hand_r": -10,
                                                    "spatula": -18, "upper_leg_l": 3, "upper_leg_r": -3}},
                {"ms": 220, "root": [0, -4], "a": {"body": 0, "neck": 1, "head_shape": 3,
                                                    "upper_arm_l": 20, "forearm_l": 12,
                                                    "upper_arm_r": -52, "forearm_r": -38, "hand_r": 6,
                                                    "spatula": 14, "upper_leg_l": -2, "upper_leg_r": 2}},
                {"ms": 220, "root": [2, 0],  "a": {"body": 4, "neck": 2, "head_shape": 5,
                                                    "upper_arm_l": 14, "forearm_l": 8,
                                                    "upper_arm_r": -34, "forearm_r": -26, "hand_r": -10,
                                                    "spatula": -18, "upper_leg_l": -3, "upper_leg_r": 3}},
                {"ms": 220, "root": [0, -4], "a": {"body": 0, "neck": -1, "head_shape": -3,
                                                    "upper_arm_l": 20, "forearm_l": 12,
                                                    "upper_arm_r": -52, "forearm_r": -38, "hand_r": 6,
                                                    "spatula": 14, "upper_leg_l": 2, "upper_leg_r": -2}},
            ],
            "dance": [
                {"ms": 200, "root": [-3, 0], "a": {"body": -6, "head_shape": -6,
                                                    "upper_arm_l": 34, "forearm_l": 18,
                                                    "upper_arm_r": -18, "forearm_r": -10, "spatula": 10,
                                                    "upper_leg_l": 8, "lower_leg_l": -6, "upper_leg_r": -4}},
                {"ms": 200, "root": [0, -6], "a": {"body": 0, "head_shape": 0,
                                                    "upper_arm_l": 48, "forearm_l": 26,
                                                    "upper_arm_r": -48, "forearm_r": -26, "spatula": -12,
                                                    "upper_leg_l": -4, "upper_leg_r": 4}},
                {"ms": 200, "root": [3, 0],  "a": {"body": 6, "head_shape": 6,
                                                    "upper_arm_l": 18, "forearm_l": 10,
                                                    "upper_arm_r": -34, "forearm_r": -18, "spatula": 10,
                                                    "upper_leg_l": -8, "upper_leg_r": 4, "lower_leg_r": -6}},
                {"ms": 200, "root": [0, -6], "a": {"body": 0, "head_shape": 0,
                                                    "upper_arm_l": 48, "forearm_l": 26,
                                                    "upper_arm_r": -48, "forearm_r": -26, "spatula": -12,
                                                    "upper_leg_l": 4, "upper_leg_r": -4}},
            ],
        },
    }
    face_meta = {
        "head_shape": {"file": "head_shape.png", "canvas": [HEAD_W, HEAD_H], "pivot": head_pv},
        "layers": {
            "eyes": {
                "canvas": [HEAD_W, HEAD_H], "pivot": head_pv, "default": "open",
                "frames": {"open": "eyes_open.png", "blink": "eyes_blink.png",
                           "happy": "eyes_happy.png", "surprised": "eyes_surprised.png"},
            },
            "mouth": {
                "canvas": [HEAD_W, HEAD_H], "pivot": head_pv, "default": "smile",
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
