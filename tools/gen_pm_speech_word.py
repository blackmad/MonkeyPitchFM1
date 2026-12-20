#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""Add one word to the CHECKED-IN pm_speech_data.h without regenerating the rest.

  tools/gen_pm_speech_word.py WORD          (WORD must already be in gen_pm_speech.py's WORDS)

Why: a full run of gen_pm_speech.py re-speaks every word and re-derives the shared tables (the energy, pitch
and coefficient tables are fitted over all the words), so on a machine whose `say` or numpy differs even
slightly from the one that made the header in the tree, every existing word's frames shift a little. This tool
adds just the new word, quantised against the tables already in the header, and leaves every other word's
bytes untouched.

What it does:
  1. parses the header's tables (energy, pitch, chirp, the ten coefficient tables) and its word offsets;
  2. speaks the new word with the same defaults gen_pm_speech.py uses (macOS `say`, cached in build/speech_src/),
     and re-loads the other words from that cache only to recompute the median pitch the original quantisation
     used (a sample or two of drift there cannot move a word's pitch index: the table's steps are ~90 cents);
  3. quantises the new word's frames against the parsed tables and packs them (gen_pm_speech.py's own code);
  4. splices: the enum entry and the screen name at the word's position in WORDS, its byte offset into
     PM_LPC_WORD, its packed frames appended to PM_LPC_DATA (each word is byte-padded, so appending is clean),
     and the header comment's counts.

A full regeneration (gen_pm_speech.py) remains the way to rebuild the header from scratch; it now includes
every word in WORDS, this one too.
"""
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_pm_speech as G  # noqa: E402

HEADER = ROOT / "firmware" / "src" / "pm_speech_data.h"


def parse_array(text, name):
    m = re.search(rf"static const \w+ {name}\[\d+\] = \{{(.*?)\}};", text, re.S)
    if not m:
        sys.exit(f"{name}: not found in {HEADER}")
    return [int(x) for x in re.findall(r"-?\d+", m.group(1))]


def fmt_array(ctype, name, vals, per_line):
    lines = [", ".join(str(v) for v in vals[i:i + per_line]) for i in range(0, len(vals), per_line)]
    return f"static const {ctype} {name}[{len(vals)}] = {{\n    " + ",\n    ".join(lines) + "};\n"


def replace_array(text, name, ctype, vals, per_line):
    pat = re.compile(rf"static const \w+ {name}\[\d+\] = \{{.*?\}};\n", re.S)
    new = fmt_array(ctype, name, vals, per_line)
    out, n = pat.subn(lambda _: new, text, count=1)
    if n != 1:
        sys.exit(f"{name}: could not replace")
    return out


def quantise_one(frames, ktabs, pitches, chirp, energy, med, level, bend):
    """gen_pm_speech.quantise() for one word, against the tables already in the header (energy and the median
    pitch included), so the new word sits in the same scale as the old ones"""
    csum = np.cumsum(chirp.astype(float) ** 2)
    scale = level * (1 << G.OUT_SHIFT)
    peak = max(rms for rms, per, k in frames)
    rows = []
    for rms, per, k in frames:
        ki = [int(np.abs(G.lar(ktabs[i]) - G.lar(k[i])).argmin()) for i in range(G.ORDER)]
        kq = np.array([ktabs[i][ki[i]] for i in range(G.ORDER)])
        pi = int(np.abs(np.log(pitches / (med * (per / med) ** bend))).argmin()) + 1 if per else 0
        exc = rms / peak * 0.25 * np.sqrt(np.prod(1 - kq * kq)) * scale
        if per:
            p = pitches[pi - 1]
            exc /= np.sqrt(csum[min(p, G.CHIRP_N) - 1] / p)
        else:
            exc /= G.NOISE
        rows.append((exc if rms > peak * 0.012 else 0.0, pi, ki))
    out, prev = [], None
    for e, pi, ki in rows:
        ei = int(np.abs(np.log(energy[1:15]) - np.log(e)).argmin()) + 1 if e >= energy[1] * 0.7 else 0
        if not ei:
            out.append(None)
            continue
        rep = prev is not None and prev[1] == ki and (prev[0] != 0) == (pi != 0)
        out.append((ei, int(rep), pi, ki))
        prev = (pi, ki)
    while out and out[-1] is None:
        out.pop()
    while out and out[0] is None:
        out.pop(0)
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__.split("\n")[2].strip())
    word = sys.argv[1].upper()
    names = [n for n, _, _ in G.WORDS]
    if word not in names:
        sys.exit(f"{word}: not in gen_pm_speech.py's WORDS (add it there first: it is the single source of truth)")
    idx = names.index(word)

    text = HEADER.read_text()
    energy = parse_array(text, "PM_LPC_ENERGY")
    pitch32 = parse_array(text, "PM_LPC_PITCH")
    pitches = np.array(pitch32[1:], dtype=float)          # the leading 0 is "unvoiced"
    chirp = np.array(parse_array(text, "PM_LPC_CHIRP"), dtype=float)
    ktabs = [np.array(parse_array(text, f"PM_LPC_K{i + 1}"), dtype=float) / 32768.0 for i in range(G.ORDER)]
    offs = parse_array(text, "PM_LPC_WORD")
    data = parse_array(text, "PM_LPC_DATA")
    if len(offs) != len(names) - 1:
        sys.exit(f"the header has {len(offs)} word offsets but WORDS lists {len(names)} words: "
                 "regenerate the whole header with gen_pm_speech.py instead")

    # the words as audio: the cache gen_pm_speech.py keeps (speaking only what is missing), then analysed
    class A:
        src = None
        voice = "Reed (English (US))"
        rate = 150
        word_rate = 80
    words = G.load_words(A())
    frames = [G.analyse(x, 0.8) for x in words]
    med = float(np.median([per for fr in frames[:idx] + frames[idx + 1:] for rms, per, k in fr if per]))
    coded = quantise_one(frames[idx], ktabs, pitches, chirp, energy, med, 24000, 0.5)
    packed = G.pack(coded)

    # splice: enum + screen name at the word's position, offset into PM_LPC_WORD, frames appended to PM_LPC_DATA
    enum_line = re.search(r"enum \{ PM_W_A.*?PM_NWORD \};", text).group(0)
    if f"PM_W_{word}" in enum_line:
        sys.exit(f"{word}: already in the header's enum")
    anchor_before = names[idx - 1] if idx else None
    anchor_after = names[idx + 1] if idx + 1 < len(names) else None
    if anchor_before is None or anchor_after is None:
        sys.exit(f"{word}: only words between two others can be spliced in (this tool's anchors)")
    old = f"PM_W_{anchor_before}, PM_W_{anchor_after}"
    new = f"PM_W_{anchor_before}, PM_W_{word}, PM_W_{anchor_after}"
    assert old in text, f"enum anchor {old!r} not found"
    text = text.replace(old, new, 1)
    oldn = f'"{anchor_before}", "{anchor_after}"'
    newn = f'"{anchor_before}", "{word}", "{anchor_after}"'
    assert oldn in text, f"name anchor {oldn!r} not found"
    text = text.replace(oldn, newn, 1)

    offs.insert(idx, len(data))
    data += packed
    text = replace_array(text, "PM_LPC_WORD", "uint16_t", offs, 16)
    text = replace_array(text, "PM_LPC_DATA", "uint8_t", data, 24)

    # the comment's counts, honestly: the old words' frame count is not recoverable from the header, so say
    # what was added instead of inventing a total
    text = re.sub(r"\* \d+ words, \d+ frames \([\d.]+ s\), \d+ bytes\. \*/",
                  f"* {len(names)} words, {len(data)} bytes of frames ({word} added by gen_pm_speech_word.py, "
                  f"{len(coded)} frames, {len(packed)} bytes; the rest as gen_pm_speech.py made them). */", text)

    HEADER.write_text(text)
    print(f"{word}: {len(coded)} frames, {len(packed)} bytes appended at offset {offs[idx]}; "
          f"{len(names)} words, {len(data)} bytes total -> {HEADER}")


if __name__ == "__main__":
    main()
