#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""Shared storybook pixel-art rig drawing toolkit for PurpleMonkey FM-1.

Renders organic Catmull-Rom spline / tapered capsule shapes at 4x supersampling,
downsamples with strict palette-preserving majority voting (zero muddy anti-aliasing),
wraps silhouettes in crisp storybook dark ink outlines, and handles exact mirroring,
modular face-variant export, and ground-contact `feet` calculation.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

INK = (16, 12, 22)


def catmull_rom(pts, closed=True, steps=14):
    """Evaluate a smooth Catmull-Rom spline through 2D control points."""
    pts = [tuple(map(float, p)) for p in pts]
    n = len(pts)
    if n < 3:
        return pts
    out = []
    if closed:
        get = lambda i: pts[i % n]
        segs = n
    else:
        get = lambda i: pts[max(0, min(n - 1, i))]
        segs = n - 1
    for i in range(segs):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def capsule_poly(p0, p1, r0, r1, arc_steps=12):
    """Smooth tapered capsule polygon from p0 (radius r0) to p1 (radius r1)."""
    x0, y0 = map(float, p0)
    x1, y1 = map(float, p1)
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    if d < 1e-4:
        return [(x0 + r0 * math.cos(2 * math.pi * k / (2 * arc_steps)),
                 y0 + r0 * math.sin(2 * math.pi * k / (2 * arc_steps)))
                for k in range(2 * arc_steps)]
    ang = math.atan2(dy, dx)
    # tangent angle offset for tapered circles
    sin_off = max(-0.95, min(0.95, (r0 - r1) / d))
    off = math.asin(sin_off)
    pts = []
    # cap around p1
    a_start = ang - math.pi / 2 + off
    a_end = ang + math.pi / 2 - off
    for k in range(arc_steps + 1):
        a = a_start + (a_end - a_start) * k / arc_steps
        pts.append((x1 + r1 * math.cos(a), y1 + r1 * math.sin(a)))
    # cap around p0
    b_start = ang + math.pi / 2 - off
    b_end = ang + 3 * math.pi / 2 + off
    for k in range(arc_steps + 1):
        a = b_start + (b_end - b_start) * k / arc_steps
        pts.append((x0 + r0 * math.cos(a), y0 + r0 * math.sin(a)))
    return pts


def ellipse_poly(cx, cy, rx, ry, rot_deg=0.0, steps=36):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    pts = []
    for k in range(steps):
        a = 2 * math.pi * k / steps
        lx, ly = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + lx * c - ly * s, cy + lx * s + ly * c))
    return pts


class ArtCanvas:
    """4x supersampled sharp pixel-art canvas with palette-exact downsampling."""

    def __init__(self, w, h, ss=4):
        self.w = int(w)
        self.h = int(h)
        self.ss = int(ss)
        # store palette indices (0 = transparent) for 100% zero-bleed sharp colors!
        self.palette = [(0, 0, 0)]  # index 0 unused (transparent)
        self._col_to_idx = {}
        self.grid = Image.new("L", (self.w * self.ss, self.h * self.ss), 0)
        self.draw = ImageDraw.Draw(self.grid)
        self._masks = {}

    def _idx(self, col):
        if col is None:
            return 0
        col = tuple(int(c) for c in col[:3])
        if col not in self._col_to_idx:
            idx = len(self.palette)
            assert idx < 255, "too many raw colors on canvas"
            self.palette.append(col)
            self._col_to_idx[col] = idx
        return self._col_to_idx[col]

    def _s(self, pts):
        ss = self.ss
        return [(x * ss, y * ss) for x, y in pts]

    def _mask_from_poly(self, pts):
        m = Image.new("L", (self.w * self.ss, self.h * self.ss), 0)
        ImageDraw.Draw(m).polygon(self._s(pts), fill=255)
        return m

    def save_mask(self, name):
        """Snapshot currently opaque pixels as a clipping mask."""
        a = np.asarray(self.grid)
        self._masks[name] = (a > 0)

    def mask_subtract(self, name, a, b):
        """Save as `name` the pixels of mask `a` that are not in mask `b` (e.g. the hair
        over a head: save_mask snapshots everything opaque so far, so a shape drawn over
        earlier ones needs its own mask carved out of the whole)."""
        self._masks[name] = self._masks[a] & ~self._masks[b]

    def fill_poly(self, pts, color, clip=None):
        idx = self._idx(color)
        if clip is None:
            self.draw.polygon(self._s(pts), fill=idx)
        else:
            m = self._mask_from_poly(pts)
            ma = (np.asarray(m) > 0) & self._masks[clip]
            ga = np.asarray(self.grid).copy()
            ga[ma] = idx
            self.grid = Image.fromarray(ga, "L")
            self.draw = ImageDraw.Draw(self.grid)

    def fill_spline(self, pts, color, closed=True, steps=14, clip=None):
        self.fill_poly(catmull_rom(pts, closed=closed, steps=steps), color, clip=clip)

    def fill_ellipse(self, cx, cy, rx, ry, color, rot=0.0, clip=None):
        self.fill_poly(ellipse_poly(cx, cy, rx, ry, rot_deg=rot), color, clip=clip)

    def fill_circle(self, cx, cy, r, color, clip=None):
        self.fill_ellipse(cx, cy, r, r, color, clip=clip)

    def fill_capsule(self, p0, p1, r0, r1, color, clip=None):
        self.fill_poly(capsule_poly(p0, p1, r0, r1), color, clip=clip)

    def stroke_spline(self, pts, color, width=1.4, closed=False, steps=12, clip=None):
        sp = catmull_rom(pts, closed=closed, steps=steps)
        if closed:
            sp = sp + [sp[0]]
        self.stroke_poly(sp, color, width=width, clip=clip)

    def stroke_poly(self, pts, color, width=1.4, clip=None):
        idx = self._idx(color)
        rad = width * 0.5
        if clip is None:
            ss = self.ss
            for i in range(len(pts) - 1):
                x0, y0 = pts[i]
                x1, y1 = pts[i + 1]
                self.draw.polygon(self._s(capsule_poly((x0, y0), (x1, y1), rad, rad, arc_steps=8)), fill=idx)
        else:
            m = Image.new("L", (self.w * self.ss, self.h * self.ss), 0)
            md = ImageDraw.Draw(m)
            for i in range(len(pts) - 1):
                md.polygon(self._s(capsule_poly(pts[i], pts[i + 1], rad, rad, arc_steps=8)), fill=255)
            ma = (np.asarray(m) > 0) & self._masks[clip]
            ga = np.asarray(self.grid).copy()
            ga[ma] = idx
            self.grid = Image.fromarray(ga, "L")
            self.draw = ImageDraw.Draw(self.grid)

    def shade_crescent(self, mask_name, color, dx, dy, invert=False):
        """Apply crisp cel-shading along one edge of a saved mask.
        invert=False shades pixels inside mask that leave mask when shifted by (dx, dy)
        (e.g. dx=+2, dy=+2 shades bottom-right edge).
        """
        m = self._masks[mask_name]
        h, w = m.shape
        sdx, sdy = int(round(dx * self.ss)), int(round(dy * self.ss))
        shifted = np.zeros_like(m)
        y0s = max(0, sdy)
        y1s = min(h, h + sdy)
        x0s = max(0, sdx)
        x1s = min(w, w + sdx)
        y0d = max(0, -sdy)
        y1d = y0d + (y1s - y0s)
        x0d = max(0, -sdx)
        x1d = x0d + (x1s - x0s)
        if y1s > y0s and x1s > x0s:
            shifted[y0d:y1d, x0d:x1d] = m[y0s:y1s, x0s:x1s]
        band = m & (~shifted if not invert else shifted)
        ga = np.asarray(self.grid).copy()
        ga[band] = self._idx(color)
        self.grid = Image.fromarray(ga, "L")
        self.draw = ImageDraw.Draw(self.grid)

    def render(self, outline=True, ink=INK, outline_mode="8", clean_orphans=True,
               open_outline_mask=None):
        """Downsample to native (w, h) RGBA with crisp ink outline."""
        a = np.asarray(self.grid)
        ss = self.ss
        # Reshape into (h, ss, w, ss) -> (h, w, ss*ss)
        blocks = a.reshape(self.h, ss, self.w, ss).transpose(0, 2, 1, 3).reshape(self.h, self.w, ss * ss)
        opaque_cnt = (blocks > 0).sum(axis=2)
        is_opaque = opaque_cnt >= (ss * ss // 2)

        # Pick mode (most frequent non-zero palette index) per opaque pixel
        out_idx = np.zeros((self.h, self.w), dtype=np.uint8)
        ys, xs = np.nonzero(is_opaque)
        for y, x in zip(ys, xs):
            vals = blocks[y, x]
            nz = vals[vals > 0]
            # prioritize ink if >= 35% of subpixels are ink (keeps thin interior ink lines crisp!)
            ink_i = self._col_to_idx.get(tuple(ink), -1)
            if ink_i > 0 and (nz == ink_i).sum() >= max(2, int(ss * ss * 0.32)):
                out_idx[y, x] = ink_i
            else:
                u, c = np.unique(nz, return_counts=True)
                out_idx[y, x] = u[c.argmax()]

        if clean_orphans:
            # remove isolated 1-pixel stray specks
            mask = out_idx > 0
            nbr = np.zeros_like(mask, dtype=np.int32)
            nbr[1:, :] += mask[:-1, :]
            nbr[:-1, :] += mask[1:, :]
            nbr[:, 1:] += mask[:, :-1]
            nbr[:, :-1] += mask[:, 1:]
            out_idx[mask & (nbr == 0)] = 0

        if outline:
            ink_i = self._idx(ink)
            mask = out_idx > 0
            dil = np.zeros_like(mask)
            if outline_mode == "4":
                offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            else:
                offsets = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
            for dy, dx in offsets:
                y0s, y1s = max(0, -dy), min(self.h, self.h - dy)
                x0s, x1s = max(0, -dx), min(self.w, self.w - dx)
                dil[y0s + dy:y1s + dy, x0s + dx:x1s + dx] |= mask[y0s:y1s, x0s:x1s]
            border = dil & (~mask)
            if open_outline_mask is not None:
                border &= (~open_outline_mask)
            # For 8-connected outline, trim protruding outer diagonal corner pixels that only touch 1 diagonal
            # (gives classic smooth storybook pixel-art outline without boxy stair corners!)
            if outline_mode == "smooth":
                # 4-connected border + diagonal pixels that bridge two 4-connected border pixels
                dil4 = np.zeros_like(mask)
                for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    y0s, y1s = max(0, -dy), min(self.h, self.h - dy)
                    x0s, x1s = max(0, -dx), min(self.w, self.w - dx)
                    dil4[y0s + dy:y1s + dy, x0s + dx:x1s + dx] |= mask[y0s:y1s, x0s:x1s]
                b4 = dil4 & (~mask)
                # count how many 4-neighbors of a pixel are in b4
                c4 = np.zeros((self.h, self.w), dtype=np.int32)
                c4[1:, :] += b4[:-1, :]
                c4[:-1, :] += b4[1:, :]
                c4[:, 1:] += b4[:, :-1]
                c4[:, :-1] += b4[:, 1:]
                border = b4 | (border & (c4 >= 2))
                if open_outline_mask is not None:
                    border &= (~open_outline_mask)
            out_idx[border] = ink_i

        rgba = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        pal_arr = np.array(self.palette, dtype=np.uint8)
        nz_mask = out_idx > 0
        rgba[nz_mask, :3] = pal_arr[out_idx[nz_mask]]
        rgba[nz_mask, 3] = 255
        return Image.fromarray(rgba, "RGBA").copy()


def add_px_dots(img, pts, color):
    """Set crisp individual pixels on a rendered RGBA image."""
    p = img.load()
    w, h = img.size
    col = tuple(color[:3]) + (255,)
    for x, y in pts:
        ix, iy = int(round(x)), int(round(y))
        if 0 <= ix < w and 0 <= iy < h:
            p[ix, iy] = col


def add_tufts(canvas, tufts, color):
    """Add organic Cat/Dog-style triangular fur/feather tufts: each tuft is (bx, by, tx, ty, half_w)."""
    for bx, by, tx, ty, hw in tufts:
        dx, dy = tx - bx, ty - by
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * hw, dx / d * hw
        canvas.fill_poly([(bx + nx, by + ny), (tx, ty), (bx - nx, by - ny)], color)


def make_dog_eyes(W, H, lx, rx, ey, single=False, white=(252, 250, 246)):
    """Dog-style (rig-64-modular/dog) cute close-set glossy dark oval eyes + delicate brows."""
    xs = [lx] if single else [lx, rx]
    out = {}

    # open: compact dark vertical ovals with crisp 1px sparkle & tiny floating curved brow
    c = ArtCanvas(W, H)
    for ex in xs:
        c.fill_ellipse(ex, ey, 2.7, 3.8, INK)
        c.stroke_spline([(ex - 2.3, ey - 5.8), (ex, ey - 6.9), (ex + 2.3, ey - 5.6)], INK, width=1.2)
    im = c.render(outline=False)
    dots = []
    for ex in xs:
        ix, iy = int(round(ex)), int(round(ey))
        dots += [(ix - 1, iy - 2), (ix - 1, iy - 1), (ix + 1, iy + 1)]
    add_px_dots(im, dots, white)
    out["eyes_open.png"] = im

    # blink: tiny soft downward curves + tiny brows
    c = ArtCanvas(W, H)
    for ex in xs:
        c.stroke_spline([(ex - 2.7, ey + 0.3), (ex, ey + 1.8), (ex + 2.7, ey + 0.3)], INK, width=1.6)
        c.stroke_spline([(ex - 2.1, ey - 4.4), (ex, ey - 5.2), (ex + 2.1, ey - 4.2)], INK, width=1.1)
    out["eyes_blink.png"] = c.render(outline=False)

    # happy: tiny sweet happy ^ arcs + lifted brows
    c = ArtCanvas(W, H)
    for ex in xs:
        c.stroke_spline([(ex - 2.9, ey + 1.1), (ex, ey - 1.5), (ex + 2.9, ey + 1.1)], INK, width=1.8)
        c.stroke_spline([(ex - 2.1, ey - 5.2), (ex, ey - 6.2), (ex + 2.1, ey - 5.0)], INK, width=1.1)
    out["eyes_happy.png"] = c.render(outline=False)

    # surprised: Dog's exact surprised look — slightly taller oval with clean white rim & big dark pupil
    c = ArtCanvas(W, H)
    for idx, ex in enumerate(xs):
        sign = 1 if (single or idx == 1) else -1
        c.fill_ellipse(ex, ey - 0.3, 3.3, 4.3, INK)
        c.fill_ellipse(ex, ey - 0.3, 2.5, 3.4, white)
        c.fill_ellipse(ex - sign * 0.4, ey - 0.1, 1.9, 2.7, INK)
        c.stroke_spline([(ex - 2.2, ey - 6.6), (ex, ey - 7.8), (ex + 2.2, ey - 6.4)], INK, width=1.2)
    im = c.render(outline=False)
    dots = [(int(round(ex)) - 1, int(round(ey)) - 2) for ex in xs]
    add_px_dots(im, dots, white)
    out["eyes_surprised.png"] = im
    return out


def make_cat_eyes(W, H, lx, rx, ey, iris=(226, 152, 56), iris_hi=(246, 206, 114),
                  white=(252, 250, 246), scale=1.0):
    """Cat-v4-style (rig-64-cat-v4/cat) cute close-set warm amber eyes + delicate lashes & brows."""
    s = float(scale)
    out = {}

    # open: warm amber oval iris, big cute upright dark pupil, crisp 1px sparkle, soft upper lash
    c = ArtCanvas(W, H)
    for ex, sign in [(lx, -1), (rx, 1)]:
        c.fill_ellipse(ex, ey, 4.1 * s, 3.9 * s, INK)
        c.fill_ellipse(ex, ey + 0.1, 3.2 * s, 3.0 * s, iris)
        c.fill_ellipse(ex, ey - 0.4 * s, 2.4 * s, 1.8 * s, iris_hi)
        c.fill_ellipse(ex - sign * 0.25, ey, 2.1 * s, 2.6 * s, INK)
        c.stroke_spline([(ex - 3.6 * s, ey - 1.4 * s), (ex, ey - 3.7 * s),
                         (ex + 3.8 * s + sign * 0.9, ey - 1.6 * s)], INK, width=1.3)
        c.stroke_spline([(ex - 2.0 * s, ey - 5.5 * s), (ex + sign * 0.5, ey - 6.2 * s)], INK, width=1.1)
    im = c.render(outline=False)
    add_px_dots(im, [(int(round(lx - 1.0 * s)), int(round(ey - 1.2 * s))),
                     (int(round(rx - 1.0 * s)), int(round(ey - 1.2 * s)))], white)
    out["eyes_open.png"] = im

    # blink: Cat's exact tiny soft curved closed eyes + tiny brows
    c = ArtCanvas(W, H)
    for ex, sign in [(lx, -1), (rx, 1)]:
        c.stroke_spline([(ex - 3.0 * s, ey + 0.4), (ex, ey + 1.9 * s), (ex + 3.0 * s, ey + 0.4)], INK, width=1.6)
        c.stroke_spline([(ex - 2.0 * s, ey - 4.2 * s), (ex + sign * 0.5, ey - 4.9 * s)], INK, width=1.1)
    out["eyes_blink.png"] = c.render(outline=False)

    # happy: Cat's exact happy squinting smiles + brows
    c = ArtCanvas(W, H)
    for ex, sign in [(lx, -1), (rx, 1)]:
        c.stroke_spline([(ex - 3.2 * s, ey + 1.2 * s), (ex, ey - 1.6 * s), (ex + 3.2 * s, ey + 1.2 * s)],
                        INK, width=1.8)
        c.stroke_spline([(ex - 2.0 * s, ey - 5.0 * s), (ex + sign * 0.5, ey - 5.8 * s)], INK, width=1.1)
    out["eyes_happy.png"] = c.render(outline=False)

    # surprised: Cat's exact surprised — cute slightly rounder warm eyes, big pupil (never tiny pinpoints!)
    c = ArtCanvas(W, H)
    for ex, sign in [(lx, -1), (rx, 1)]:
        c.fill_ellipse(ex, ey - 0.3, 4.3 * s, 4.3 * s, INK)
        c.fill_ellipse(ex, ey - 0.2, 3.4 * s, 3.4 * s, iris)
        c.fill_ellipse(ex, ey - 0.7 * s, 2.5 * s, 2.0 * s, iris_hi)
        c.fill_ellipse(ex, ey - 0.2, 2.1 * s, 2.6 * s, INK)
        c.stroke_spline([(ex - 2.2 * s, ey - 6.2 * s), (ex + sign * 0.5, ey - 7.0 * s)], INK, width=1.1)
    im = c.render(outline=False)
    add_px_dots(im, [(int(round(lx - 1.0 * s)), int(round(ey - 1.5 * s))),
                     (int(round(rx - 1.0 * s)), int(round(ey - 1.5 * s)))], white)
    out["eyes_surprised.png"] = im
    return out


def make_catdog_mouths(W, H, cx, cy, tongue=(210, 126, 122), mouth_in=(92, 38, 46)):
    """Cat-v4 / Dog exact dainty tiny mouths: delicate smile, tiny 'o' sing, tiny happy U-smile."""
    out = {}

    # smile: delicate 8px curved storybook smile line (exact Cat-v4 scale)
    c = ArtCanvas(W, H)
    c.stroke_spline([(cx - 4.2, cy - 0.4), (cx, cy + 1.5), (cx + 4.2, cy - 0.4)], INK, width=1.4)
    out["mouth_smile.png"] = c.render(outline=False)

    # sing: tiny cute 5x6px "o" with soft muted pink tongue inside (exact Cat/Dog scale)
    c = ArtCanvas(W, H)
    c.fill_ellipse(cx, cy + 1.2, 2.3, 2.9, mouth_in)
    c.save_mask("m")
    c.fill_ellipse(cx, cy + 2.4, 1.8, 1.5, tongue, clip="m")
    out["mouth_sing.png"] = c.render(outline=True, outline_mode="4")

    # happy: cute tiny 8x5px Cat-v4 happy smile with muted pink tongue
    c = ArtCanvas(W, H)
    cav = [(cx - 3.8, cy - 0.5), (cx, cy + 0.4), (cx + 3.8, cy - 0.5),
           (cx + 2.6, cy + 3.2), (cx, cy + 4.0), (cx - 2.6, cy + 3.2)]
    c.fill_spline(cav, mouth_in)
    c.save_mask("m")
    c.fill_ellipse(cx, cy + 2.4, 2.4, 1.6, tongue, clip="m")
    c.stroke_spline([(cx - 4.4, cy - 0.8), (cx, cy + 0.5), (cx + 4.4, cy - 0.8)], INK, width=1.3)
    out["mouth_happy.png"] = c.render(outline=True, outline_mode="4")

    # sleepy: tiny gentle 6px calm curve
    c = ArtCanvas(W, H)
    c.stroke_spline([(cx - 3.2, cy + 0.4), (cx, cy + 1.5), (cx + 3.2, cy + 0.4)], INK, width=1.3)
    out["mouth_sleepy.png"] = c.render(outline=False)
    return out


def mirror_part(img, pivot):
    """Horizontally mirror an RGBA part and its local pivot."""
    return ImageOps.mirror(img), [img.width - 1 - int(pivot[0]), int(pivot[1])]


def compute_feet(parts_spec, images):
    """Compute exact `feet` (px from root pivot to lowest opaque pixel at rest)."""
    by = {p["name"]: p for p in parts_spec}
    pos = {}
    # topological solve at rest (angles = 0)
    while len(pos) < len(parts_spec):
        for p in parts_spec:
            n = p["name"]
            if n in pos:
                continue
            if p["parent"] is None:
                pos[n] = (0, 0)
            elif p["parent"] in pos:
                q = by[p["parent"]]
                qx, qy = pos[p["parent"]]
                pos[n] = (qx + p["at"][0] - q["pivot"][0],
                          qy + p["at"][1] - q["pivot"][1])
    max_y = 0
    for p in parts_spec:
        n = p["name"]
        im = images[n]
        bb = im.getchannel("A").getbbox()
        if bb:
            bottom = pos[n][1] - p["pivot"][1] + bb[3]
            if bottom > max_y:
                max_y = bottom
    return int(math.ceil(max_y))


def save_rig(out_dir, rig, parts, variants=None, face_meta=None):
    """Write all PNGs, rig.json, and optional face-variants.json, and validate."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale PNGs / json from older rigs (keep SOURCE-NOTES.md & source sheets)
    keep_exact = {"SOURCE-NOTES.md", "parts-source-pixel-v1.png", "parts-source-pixel-v2.png",
                  "flat-v2-native.png", "flat-v2-preview3x.png"}
    for f in out_dir.iterdir():
        if f.name in keep_exact:
            continue
        if f.suffix in (".png", ".json"):
            f.unlink()

    all_ims = dict(parts)
    if variants:
        all_ims.update(variants)

    colors = set()
    for fname, im in all_ims.items():
        arr = np.asarray(im)
        assert set(np.unique(arr[:, :, 3])) <= {0, 255}, f"{fname}: non-binary alpha"
        colors.update(map(tuple, arr[arr[:, :, 3] > 0, :3].tolist()))

    assert len(rig["parts"]) <= 24, f"too many parts: {len(rig['parts'])}"
    assert len(colors) <= 31, f"too many colors: {len(colors)} > 31"

    for p in rig["parts"]:
        parts[p["name"]].save(out_dir / p["file"])
    if variants:
        for vfile, im in variants.items():
            im.save(out_dir / vfile)

    (out_dir / "rig.json").write_text(json.dumps(rig, indent=1) + "\n")
    if face_meta is not None:
        (out_dir / "face-variants.json").write_text(json.dumps(face_meta, indent=1) + "\n")

    # Report cropped pixel cost (matching gen_pm_rig.py)
    part_bytes = 0
    for p in rig["parts"]:
        bb = parts[p["name"]].getchannel("A").getbbox()
        if bb:
            part_bytes += (bb[2] - bb[0]) * (bb[3] - bb[1])
    print(f"{out_dir.name:8s}: {len(rig['parts']):2d} parts, {len(colors):2d} colors, "
          f"feet={rig['feet']}, ~{part_bytes} B base pixels -> {out_dir}")
