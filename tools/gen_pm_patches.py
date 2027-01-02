#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 PurpleMonkey FM-1 contributors
"""PurpleMonkey's sounds: a bank of PM_NPRESET voices (firmware/src/pm_sound.c) -> a C header.

  tools/gen_pm_patches.py OUT.h

The bank is nine groups of four (nine pets, the pet's own sound first in its group, pm_engine.h
pm_preset_home: pet * 4), then the hidden dad's stash of thirty-four classic timbres (PM_DAD_PRESET_HOME..,
pm_engine.h PM_NDAD_PRESETS) — synthesized homages only, no sample of any record. Each pet only plays its
own four (pm_set_knob wraps SOUND within the group; the dad within his stash). SOUND (the PRESETS knob)
steps through all seventy, HOME and a pet change go to the pet's own (the environment is WORLD's, the ALGORITHM knob:
pm_ui.c). Each preset carries its ENGINE (the sound
follows the preset, not the pet: stepping SOUND across pets switches engine, through voice.c's fade):
  Monkey and Bird play FM6 (a 128-byte packed voice, as before);
  Cat plays ANALOG, Dog TRIO, Llama PHYS — their presets are the engine's eight P_E values, its ADSR
  (ATK DEC SUS REL), the ENV->FLT amount, and a TONE recipe (per detent, how far each P_E moves; pm_sound.c
  clamps against the engine's own edit[] ranges). Their values are adapted from Felucca's factory presets
  (eng_analog.c / eng_trio.c / eng_phys.c, Leo Kuroshita, Hügelton Instruments, GPL-3.0-only, the same
  codebase this firmware is built on), voiced for small hands: attacks kept quick enough to say "you pressed
  a key", nothing harsh when eight sound at once.
An FM6 preset carries
  a voice   written here as operator settings with gen_fm6_patches.py's helpers (no factory ROM data of any
            instrument), voiced for small hands and a small speaker: an instant attack that says "you pressed a
            key", a mellow body, nothing harsh when eight sound at once;
  a morph   what TONE (KNOB 1 in SYNTH, -8 .. 8) does to it: per detent, how far each of FM6's own macros
            moves (fb feedback, mlvl modulator level = brightness, mrat modulator ratio, meg modulator envelope
            rate, vmod velocity sensitivity, dtun carrier detune spread) and len, the envelopes' decay and
            release (pm_sound.c). Bounded: at the knob's ends the sound is still the sound;
            and an accent colour the sky drifts towards.
For the other engines TONE moves their own P_E values (the recipe above), WOBBLE opens the track LFO's pitch
depth, and LENGTH stretches the ADSR's decay and release instead of FM6's operator rates.
Algorithm 5 = three pairs (1<-2, 3<-4, 5<-6 with the feedback); 32 = six carriers.
Engine ids (engines.c ENGINES[], append-only): ANALOG 0, PHASE 2, LOFI 3, TRIO 6, WHEEL 7, PHYS 9, FM6 12,
VA 13, MOOG 14 (the LADDER engine, eng_moog.c — a credited FMini-1 port; its patches are MOOG_PATCHES below,
emitted to pm_moog.h).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gen_fm6_patches import op, voice, pack  # noqa: E402

ENGI_ANALOG, ENGI_PHASE, ENGI_LOFI, ENGI_TRIO, ENGI_WHEEL, ENGI_PHYS, ENGI_FM6, ENGI_VA, ENGI_MOOG = (
    0, 2, 3, 6, 7, 9, 12, 13, 14
)

PETS = ["MONKEY", "CAT", "DOG", "LLAMA", "BIRD", "STORK", "FROG", "OWL", "TURTLE"]
MORPH_KEYS = ["fb", "mlvl", "mrat", "meg", "vmod", "dtun", "len"]

# the VA group (the eighth group of four, the owl's): each preset loads its patch from eng_va.c's factory
# presets (VA_PRESETS, append-only) through the engine vtable's blob_preset (pm_sound.c), and carries the
# track's voice mode (core.h: V_POLY 0, V_MONO 1, V_LEGATO 2, V_UNISON 3). Soft night sounds since the
# owner found the old '90s saw stacks too annoying; the engine itself remains inspired by Baud Girl's
# closed-source FM-1+VA (detuned-oscillator '90s VAs); no code taken — credit: Baud Girl,
# baudgirl.com/work/FM-1+VA.
VA_K = {"CLOUDPAD": 23, "BELLS": 12, "SOFTAAH": 14, "HOLLOW": 11}
VOICE_OF = {}                                 # the owl's four all stay poly (was: UNIBASS was V_UNISON)

# the LADDER group (the FROG's own, the seventh pet): the Minimoog-style engine (eng_moog.c, a credited FMini-1
# port — credit: Guilherme Ruppert / FMini-1, and the CA-72 calibration facts). Each preset carries its
# 32-byte patch (FMini-1's FG_* layout: ranges, waves, mixer levels, switches, tuning, detune; the tempo
# bytes stay 0 — no patch-driven tempo, and the KBD byte is unused, P_E7 holds the keyboard tracking live).
# FG indices: 0 R1, 1 R2, 2 R3, 3 W1, 4 W2, 5 W3, 6 F2, 7 F3, 8 L1, 9 L2, 10 L3, 11 LN, 12 SW1, 13 SW2,
# 14 TUNE, 15 MMIX, 16 KBD, 17 GLID, 18 DC2L, 19 DC2H, 20 DC3L, 21 DC3H, 22 BPML, 23 BPMH, 24..31 padding.
# Waves: 0 TRI, 1 SHARK, 2 SAW, 3 SQR, 4 PLS W, 5 PLS N, 6 SIN. Ranges: 0 LO, 1 32', 2 16', 3 8', 4 4', 5 2'.
# SW1 bits: O1 1, O2 2, O3 4, NZ 8, PINK 16, MOSC 32 (off everywhere: WOBBLE reaches the pitch via voice.c),
# MFLT 64. SW2 bits: GLIDE 1, SQR 2, HP 4. Detune cents c: byte lo = |c| & 127, byte hi = (|c| >> 7 & 7) | (8 if c < 0).
def moog_patch(r=(3, 3, 3), w=(2, 2, 2), f=(64, 64), l=(100, 80, 50, 0), sw1=0x47, sw2=0, tune=64, mmix=0,
               glid=40, dc2=0, dc3=0):
    """the 32-byte patch row; sw1 default 0x47 = O1|O2|O3|MFLT"""
    row = list(r) + list(w) + list(f) + list(l) + [sw1, sw2, tune, mmix, 0, glid]
    for c in (dc2, dc3):
        m = abs(c)
        row += [m & 127, (m >> 7 & 7) | (8 if c < 0 else 0)]
    row += [0, 0]                                      # BPML, BPMH: no patch-driven tempo
    row += [0] * (32 - len(row))
    assert len(row) == 32
    return row

MOOG_PATCHES = {
    "LADDER": moog_patch(r=(3, 3, 2), w=(2, 2, 0), l=(100, 80, 55, 0), dc2=7),                    # dual saw + sub triangle
    "BASS":   moog_patch(r=(2, 1, 2), w=(2, 3, 0), l=(110, 85, 0, 0), sw1=0x43, dc2=-5),          # saw + sub-octave square
    "SOLO":   moog_patch(r=(3, 3, 4), w=(1, 2, 4), l=(95, 70, 35, 0), sw2=1, glid=26, dc2=8),     # shark + saw + high pulse, gentle glide
    "ACID":   moog_patch(r=(2, 2, 2), w=(2, 3, 2), l=(115, 65, 0, 0), sw1=0x43, dc2=4),           # punchy 303 saw + square bite
    "RDYFLOOR": moog_patch(r=(3, 2, 3), w=(2, 4, 0), l=(100, 70, 0, 0), sw1=0x43, dc2=6),         # bouncy saw + sub-octave pulse
}

# the scales (pm_engine.h PM_SC_*): every preset but the stork's plays today's C pentatonic; the stork's
# leads each carry their makam, and the scale follows the preset like the engine does (pm_out.c applies
# both when SOUND changes). PM_PRESET_SCALE is emitted below.
SCALE_ID = {"PENT": 0, "HICAZ": 1, "RAST": 2, "USSAK": 3}
SCALE_OF = {"HICAZ": "HICAZ", "RAST": "RAST", "USSAK": "USSAK", "LEYLEK": "HICAZ"}

# the makams' cents per semitone class (0 .. 11 = C .. B), on the stork's tonic D3 (class 2): Arel-Ezgi-
# Uzdilek commas (1 comma = 1200/53 cents), transposed to D. HICAZ 0,5,17,22,31,36,44 commas; RAST
# 0,9,17,22,31,40,48; USSAK 0,8,13,22,31,35,44. EDITABLE DATA: intonation is a matter of ear — the
# owner's wife is the final judge, and these numbers are one table to retune. Emitted as PM_PRESET_FINE
# in voice.c's fine units (1 cent ~= 2.367 units).
CENTS = {
    "HICAZ": {0: -4, 3: 13, 6: -15, 7: -2, 9: 3, 10: 15},        # D Eb F# G A Bb C
    "RAST":  {1: -13, 4: 4, 6: -15, 7: -2, 9: 3, 11: 6},          # D E F# G A B C#
    "USSAK": {0: -4, 4: -19, 5: -6, 7: -2, 9: 2, 10: -7},         # D E F G A Bb C
}


def fine_row(name):
    """the 12 fine units (per semitone class) of a preset's tuning map; zeros = equal temperament"""
    cents = CENTS.get(SCALE_OF.get(name, ""), {})
    return [round(cents.get(c, 0) * 2367 / 1000) for c in range(12)]


def morph(**w):
    """per detent of MORPH: how far each macro moves (fb 1/8 steps, mlvl 1, mrat 1/8, meg 1, vmod 1/8, dtun 1, len 1)"""
    return [int(w.get(k, 0)) for k in MORPH_KEYS]


# pleasant plucks and bells share these envelope shapes (ms-ish rates on the DX7 scale)
BANK = [
    # ---- MONKEY: wood and thumbs ----
    ("KALIMBA", "a round thumb-piano pluck with a little bass in it",
     voice("PM KALIMBA", 5, [
         op(r=(99, 46, 32, 38), l=(99, 62, 0, 0), ol=99, kvs=2, rs=2),
         op(r=(99, 68, 44, 50), l=(99, 34, 0, 0), ol=66, fc=1, kvs=4, rs=3),
         op(r=(99, 54, 36, 40), l=(99, 40, 0, 0), ol=88, fc=2, kvs=2, rs=3, det=8),
         op(r=(99, 80, 60, 60), l=(99, 0, 0, 0), ol=58, fc=7, kvs=5, rs=4),
         op(r=(99, 40, 30, 36), l=(99, 70, 0, 0), ol=86, fc=0, kvs=1, rs=1),
         op(r=(99, 60, 40, 46), l=(99, 30, 0, 0), ol=48, fc=1, kvs=3)],
         fb=2),
     morph(mlvl=3, len=1)),   # soft and short .. bright and ringing
    ("MARIMBA", "a hollow wooden bar, warm and quick",
     voice("PM MARIMBA", 5, [
         op(r=(99, 50, 34, 42), l=(99, 58, 0, 0), ol=99, kvs=2, rs=3),
         op(r=(99, 82, 60, 60), l=(99, 20, 0, 0), ol=72, fc=4, kvs=4, rs=4),
         op(r=(99, 56, 38, 44), l=(99, 44, 0, 0), ol=86, fc=1, kvs=2, rs=3, det=6),
         op(r=(99, 90, 70, 70), l=(99, 0, 0, 0), ol=52, fc=10, kvs=5, rs=5),
         op(r=(99, 44, 32, 40), l=(99, 60, 0, 0), ol=80, fc=0, kvs=1, rs=2),
         op(r=(99, 70, 50, 50), l=(99, 24, 0, 0), ol=40, fc=3, kvs=3)],
         fb=1),
     morph(mlvl=2, meg=-2, len=1)),   # mellow .. hard mallets
    ("TOYPIANO", "a tiny upright with tines, bright and a little tinny",
     voice("PM TOYPNO", 5, [
         op(r=(99, 42, 28, 40), l=(99, 66, 0, 0), ol=99, kvs=2, rs=3),
         op(r=(99, 60, 40, 48), l=(99, 48, 0, 0), ol=74, fc=3, ff=2, kvs=4, rs=3),
         op(r=(99, 46, 30, 42), l=(99, 56, 0, 0), ol=90, fc=1, kvs=2, rs=3, det=9),
         op(r=(99, 70, 50, 54), l=(99, 20, 0, 0), ol=62, fc=6, ff=5, kvs=5, rs=4),
         op(r=(99, 40, 28, 38), l=(99, 64, 0, 0), ol=78, fc=2, kvs=1, rs=2, det=5),
         op(r=(99, 64, 44, 50), l=(99, 30, 0, 0), ol=46, fc=5, kvs=3)],
         fb=3),
     morph(mlvl=2, dtun=3)),   # clean .. honky-tonk
    ("STEELPAN", "a steel pan: a bright ping on a warm hum",
     voice("PM STEEL", 5, [
         op(r=(99, 44, 30, 40), l=(99, 70, 0, 0), ol=99, kvs=2, rs=2),
         op(r=(99, 70, 48, 52), l=(99, 40, 0, 0), ol=68, fc=2, kvs=4, rs=3),
         op(r=(99, 48, 32, 42), l=(99, 60, 0, 0), ol=88, fc=1, kvs=2, rs=2, det=10),
         op(r=(99, 76, 56, 58), l=(99, 24, 0, 0), ol=60, fc=5, ff=3, kvs=5, rs=4),
         op(r=(99, 42, 30, 40), l=(99, 66, 0, 0), ol=82, fc=2, kvs=1, rs=2, det=4),
         op(r=(99, 66, 46, 50), l=(99, 34, 0, 0), ol=50, fc=3, kvs=3)],
         fb=2),
     morph(mlvl=2, mrat=1, len=1)),   # soft rubber .. ringing metal

    # ---- CAT: ANALOG (two band-limited oscillators, drive, low-pass). Values adapted from Felucca's factory
    # presets (eng_analog.c), attacks quickened for small hands. e = {WAVE, DTN, MIX, NOIS, CUT, RES, DRV, KTR},
    # env = {ATK, DEC, SUS, REL}, then ENV->FLT, then TONE's per-detent delta on each e.
    ("MOOG", "a warm saw lead, the filter opening under the finger",
     ENGI_ANALOG, (0, 12, 64, 0, 60, 18, 10, 64), (4, 70, 100, 50), 20, (0, 0, 0, 0, 4, 2, 0, 0)),
    ("MUSETTE", "two detuned saws beating like a small accordion",
     ENGI_ANALOG, (0, 25, 64, 0, 50, 6, 0, 32), (15, 90, 115, 90), 5, (0, 2, 0, 0, 3, 0, 0, 0)),
    ("PLUCK", "a round pluck that opens as it is pressed harder",
     ENGI_ANALOG, (0, 8, 50, 0, 22, 24, 0, 64), (0, 88, 0, 60), 55, (0, 0, 0, 0, 5, 2, 0, 0)),
    ("ORGAN", "a warm tonewheel organ with 2nd harmonic perc and a slow rotary speaker",
     ENGI_WHEEL, (6, 0, 0, 0, 1, 48, 18, 1), (0, 64, 127, 45), 0, (0, 0, 0, 1, 0, 0, 6, 0)),

    # ---- DOG: TRIO (three oscillators, ring and sync, a multimode filter: the early 8-bit chips). Values
    # adapted from Felucca's factory presets (eng_trio.c). e = {WAVE, INT2, INT3, DTN, MODE, CUT, RES, PW}.
    ("CHIPLEAD", "a bright chip lead with a square's bite",
     ENGI_TRIO, (2, 12, 0, 4, 0, 88, 25, 32), (0, 60, 90, 30), 8, (0, 0, 0, 0, 0, 4, 0, 4)),
    ("ARP8BIT", "a retro 8-bit chiptune pulse with a fast sparkling chord arpeggiator",
     ENGI_LOFI, (2, 0, 64, 0, 0, 0, 2, 102), (0, 60, 82, 35), 0, (0, 0, -6, 3, 0, 0, 0, 4)),
    ("TRIFLUTE", "three soft triangles: a warm chip flute, no ring mod's bite",
     ENGI_TRIO, (4, 0, 12, 4, 0, 100, 10, 64), (4, 70, 100, 60), 10, (0, 0, 0, 2, 0, 4, 0, 0)),
    ("CHIPBASS", "a fat chip bass with the fifth under it",
     ENGI_TRIO, (0, 0, -12, 9, 0, 62, 45, 64), (0, 62, 60, 25), 40, (0, 0, 0, 0, 0, 4, 3, 0)),

    # ---- LLAMA: PHYS (physical models: modal bells and bowls, strings, sympathetic drones). Values adapted
    # from Felucca's factory presets (eng_phys.c); SUS stays 127 so the model's own decay is heard. e = {MODEL,
    # then the model's own slots: MODAL/STRNG {STRC, BRIT, DAMP, POS, ACC, BOW, EXC}, SYMP {CHRD, BRIT, DAMP,
    # SYMP, ACC, BUZZ, EXC}}. PHYS sounds at most three notes at once (its poly), which suits bowls and gongs.
    ("BOWL", "a singing bowl that hums on while the key is held",
     ENGI_PHYS, (0, 98, 70, 112, 10, 80, 90, 0), (20, 90, 127, 90), 0, (0, 0, 4, 2, 0, 0, 0, 0)),
    ("GONG", "a big inharmonic gong that rings on and on",
     ENGI_PHYS, (0, 55, 90, 118, 8, 100, 0, 4), (0, 100, 127, 96), 0, (0, 0, 3, 3, 0, 0, 0, 0)),
    ("KOTO", "a plucked string with a little bridge buzz",
     ENGI_PHYS, (1, 56, 72, 84, 40, 96, 0, 0), (0, 100, 127, 58), 0, (0, 2, 4, 0, 0, 0, 0, 0)),
    ("DRONE", "a sympathetic string drone with a slow buzz",
     ENGI_PHYS, (3, 127, 80, 88, 64, 100, 92, 0), (0, 100, 127, 90), 0, (0, 0, 3, 0, 0, 0, 3, 0)),

    # ---- BIRD: chirps and warbles, in the marimba and bell family ----
    ("BLORP", "a warm wooden note with a little chirp at the start",
     voice("PM BLORP", 5, [
         op(r=(99, 48, 32, 40), l=(99, 60, 0, 0), ol=99, kvs=2, rs=3),
         op(r=(99, 88, 99, 99), l=(99, 0, 0, 0), ol=58, fc=2, kvs=4, rs=4),      # the chirp: a fast blip an octave up
         op(r=(99, 54, 36, 42), l=(99, 44, 0, 0), ol=84, fc=1, kvs=2, rs=3, det=6),
         op(r=(99, 84, 62, 62), l=(99, 18, 0, 0), ol=46, fc=4, kvs=4, rs=4),     # the bar's overtone, gone quick
         op(r=(99, 44, 30, 38), l=(99, 62, 0, 0), ol=76, fc=0, kvs=1, rs=2),
         op(r=(99, 66, 46, 50), l=(99, 26, 0, 0), ol=38, fc=1, kvs=3)],
         fb=2),
     morph(mlvl=2, len=1)),   # soft .. bright and ringing
    ("COO", "a soft round coo that holds and gently wobbles",
     voice("PM COO", 5, [
         op(r=(92, 44, 34, 56), l=(99, 92, 88, 0), ol=98, kvs=1, rs=1),
         op(r=(99, 60, 40, 60), l=(99, 26, 20, 0), ol=40, fc=1, kvs=2),
         op(r=(88, 40, 30, 52), l=(99, 90, 86, 0), ol=80, fc=2, kvs=1, det=7),
         op(r=(99, 70, 44, 60), l=(99, 18, 12, 0), ol=44, fc=3, kvs=3),
         op(r=(84, 38, 28, 50), l=(99, 92, 88, 0), ol=66, fc=1, det=5, kvs=1),
         op(r=(99, 80, 50, 64), l=(99, 12, 0, 0), ol=52, fc=2, kvs=3)],
         fb=1, lfs=28, lfd=45, lpmd=9, lfw=0, lpms=2),
     morph(mlvl=2, dtun=2)),   # still .. a wide warm wobble
    ("PEEP", "a small quick chirp, bright but never sharp",
     voice("PM PEEP", 5, [
         op(r=(99, 58, 40, 46), l=(99, 54, 0, 0), ol=97, kvs=2, rs=3),
         op(r=(99, 90, 70, 70), l=(99, 16, 0, 0), ol=50, fc=2, kvs=4, rs=4),
         op(r=(99, 62, 42, 48), l=(99, 40, 0, 0), ol=82, fc=1, kvs=2, rs=3, det=8),
         op(r=(99, 92, 74, 74), l=(99, 10, 0, 0), ol=36, fc=3, kvs=4, rs=4),
         op(r=(99, 56, 38, 44), l=(99, 48, 0, 0), ol=70, fc=0, kvs=1, rs=2),
         op(r=(99, 84, 60, 64), l=(99, 14, 0, 0), ol=30, fc=2, kvs=3)],
         fb=1),
     morph(mlvl=3, mrat=1)),   # round .. bright, and the chirp's ratio
    ("CZCHIME", "a sparkling phase-distortion glass chime with a warm sine body",
     ENGI_PHASE, (6, 0, 74, 52, 7, 0, 16, 0), (0, 92, 0, 82), 0, (0, 0, 5, 3, 1, 0, 4, 0)),

    # ---- STORK: the makams, on D. Each lead carries its scale and its cents map (SCALE_OF / CENTS above);
    # the engine follows the preset as always. Three distinct ANALOG timbres (zurna reed, breathy ney flute,
    # woody oud pluck) plus a sympathetic PHYS drone — makam is a melody over a drone, and the stork's
    # progression is its tonic D (pm_engine.c PM_PROG).
    ("HICAZ", "a nasal zurna-style reed lead in makam Hicaz: D Eb F# G A Bb C",
     ENGI_ANALOG, (0, 8, 64, 0, 52, 28, 16, 64), (6, 60, 100, 55), 36, (0, 0, 0, 0, 4, 2, 0, 0)),
    ("RAST", "a breathy wooden ney flute in makam Rast: D E F# G A B C#",
     ENGI_ANALOG, (2, 4, 48, 14, 62, 18, 0, 56), (14, 72, 105, 65), 14, (0, 0, 0, 2, 4, 1, 0, 0)),
    ("USSAK", "a warm woody oud pluck in makam Ussak: D E F G A Bb C",
     ENGI_ANALOG, (1, 6, 44, 2, 26, 20, 6, 64), (0, 76, 18, 52), 50, (0, 0, 0, 0, 5, 2, 0, 0)),
    ("LEYLEK", "a sympathetic tanbur string drone under the melody: the stork's own hum",
     ENGI_PHYS, (3, 96, 68, 104, 72, 92, 74, 0), (24, 95, 127, 96), 0, (0, 0, 4, 0, 0, 0, 3, 0)),

    # ---- FROG: the LADDER group (the seventh pet's own): the Minimoog-style engine (eng_moog.c, a credited
    # FMini-1 port). e = {CUT, EMPH, CNTR, F.ATK, F.DEC, F.SUS, MOD, KBD} — the filter's dial, emphasis,
    # contour amount, the contour's own ADSR (its release takes F.DEC), the LFO->filter depth, and the
    # keyboard tracking (1 V/oct at 127); env = the loudness ADSR (the host's); the patch bytes (waves,
    # ranges, mixer) are MOOG_PATCHES above. Voiced for small hands: attacks quick enough to answer a press,
    # and MOD kept modest at rest so keypresses hit with consistent punch (TONE opens it).
    ("LADDER", "the classic ladder lead: dual saws and sub triangle into the singing filter",
     ENGI_MOOG, (48, 26, 64, 16, 64, 40, 8, 96), (4, 70, 100, 50), 0, (4, 2, 0, 0, 0, 0, 3, 0)),
    ("BASS", "a deep saw + sub-square ladder bass, the contour opening under the finger",
     ENGI_MOOG, (26, 42, 82, 6, 48, 26, 0, 64), (2, 60, 110, 40), 0, (3, 3, 2, 0, 0, 0, 2, 0)),
    ("SOLO", "a singing shark + saw solo lead with gentle glide, emphasis near the edge",
     ENGI_MOOG, (54, 52, 68, 22, 68, 48, 12, 110), (6, 80, 110, 60), 0, (2, 4, 0, 0, 0, 0, 3, 0)),
    ("ACID", "a punchy squelchy 303-style acid line, the filter snapping and closing",
     ENGI_MOOG, (32, 72, 92, 2, 28, 14, 6, 80), (1, 56, 95, 28), 0, (3, 3, 2, 0, 0, 0, 3, 0)),

    # ---- OWL: the VA group (engine 13): soft night sounds. The owner found the old saw stacks (SUPSAW,
    # SAWORCH, UNIBASS) too annoying, so the group is now four gentle factory presets. The patch and its
    # macros load from eng_va.c's factory rows (VA_K; pm_sound.c reads a VA preset's P_E from the factory
    # row, so the e below is that row's, kept in step); env = the loudness ADSR (the factory ENV 1, the two
    # slow pads' attacks capped at 64 so a press answers — the turtle's drones sit at 55 and are liked);
    # then ENV->FLT (0) and TONE's deltas.
    ("CLOUDPAD", "a soft cloud pad that blooms under the hand",
     ENGI_VA, (74, 10, 6, 0, 64, 0, 96, 104), (64, 100, 116, 104), 0, (2, 1, 0, 0, 0, 2, 0, 0)),
    ("BELLS", "soft bells that ring and fade, a round hoot",
     ENGI_VA, (112, 0, 0, 0, 64, 0, 0, 100), (0, 105, 0, 100), 0, (2, 0, 0, 0, 0, 0, 0, 1)),
    ("SOFTAAH", "a warm breathy choir aah, slow to bloom",
     ENGI_VA, (76, 40, 0, 0, 64, 0, 84, 92), (64, 90, 118, 92), 0, (2, 1, 0, 0, 0, 1, 0, 0)),
    ("HOLLOW", "a hollow hoot of a lead, round and soft",
     ENGI_VA, (90, 10, 0, 0, 64, 0, 10, 80), (10, 85, 100, 80), 0, (3, 1, 0, 0, 0, 2, 0, 0)),

    # ---- TURTLE: the drones (long sustained sounds, mined from GR!MM's factory sounds
    # (GRiMMBIENT/grimm, GPL-3.0-only, firmware/src/store.c SND_FACTORY — MONK DRONE, DEEP WELL, IRON LUNG,
    # BOWED BELL; credit: GR!MM). GR!MM's records carry four engine knobs and an ADSR; the values below are
    # PM-native, voiced for small hands (attacks quick enough to answer a press, sustains that hold while
    # the key is held), with GR!MM's envelopes as the starting point. No code taken.
    ("MONK", "a saw drone that swells and hums on while the key is held",
     ENGI_ANALOG, (0, 14, 64, 0, 32, 5, 0, 40), (55, 85, 127, 95), 12, (0, 2, 0, 0, 3, 1, 0, 0)),
    ("DEEPWELL", "a deep organ drone, slow to swell and long to let go",
     voice("PM DWELL", 5, [
         op(r=(60, 45, 40, 55), l=(99, 95, 90, 0), ol=95, kvs=1, rs=1),
         op(r=(70, 50, 45, 60), l=(99, 60, 55, 0), ol=40, fc=1, kvs=2, rs=2),
         op(r=(60, 45, 40, 55), l=(99, 92, 88, 0), ol=88, fc=2, kvs=1, rs=1, det=4),
         op(r=(75, 55, 50, 65), l=(99, 50, 45, 0), ol=36, fc=3, kvs=2, rs=2),
         op(r=(60, 45, 40, 55), l=(99, 90, 86, 0), ol=80, fc=0, kvs=1, rs=1),
         op(r=(70, 50, 45, 60), l=(99, 55, 50, 0), ol=42, fc=1, kvs=2, rs=2, det=6)],
         fb=1, lfs=28, lfd=45, lpmd=9, lfw=0, lpms=2),
     morph(mlvl=1, len=1)),   # still .. a wide warm wobble, and how long it rings
    ("IRONLUNG", "a bowed inharmonic drone, deep and endless",
     ENGI_PHYS, (0, 100, 60, 120, 10, 80, 60, 0), (30, 100, 127, 90), 0, (0, 0, 3, 0, 0, 0, 0, 0)),
    ("BOWBELL", "a bowed bell that blooms and rings on",
     ENGI_PHYS, (0, 70, 80, 110, 10, 85, 45, 0), (20, 90, 127, 100), 0, (0, 0, 4, 2, 0, 0, 0, 0)),

    # ---- DAD: the hidden easter-egg pet's stash (pm_engine.h PM_DAD, reached only by long-pressing HOME).
    # Thirty-four classic timbres, synthesized homages only — no sample of any record (the Orb's interview
    # voice, Lansky's "Mild und Leise" and the like stay out; a timbre is not copyrightable, a recording is).
    # The names are nods to the tracks that made each sound famous. The dad's own sound is the first: a real
    # piano, and he defaults to 12-TONE (pm_ui.c forces chrom on when he is summoned). Engines follow the
    # preset as always: FM6 for the piano, bells and plucks, ANALOG for the detuned-saw and driven homages
    # (its DRV bakes the grit in, so no world has to change sound), the LADDER for one bouncy bass.
    ("PIANO", "a real grand piano: hammer knock, warm strings, a long ring — the dad's own sound",
     voice("PM PIANO", 5, [
         op(r=(99, 34, 22, 40), l=(99, 78, 34, 0), ol=99, kvs=2, rs=2),
         op(r=(99, 99, 70, 80), l=(99, 18, 0, 0), ol=50, fc=1, kvs=3, rs=4),       # the hammer's knock, gone fast
         op(r=(99, 40, 26, 44), l=(99, 62, 24, 0), ol=72, fc=2, det=5, kvs=2, rs=2),
         op(r=(99, 92, 75, 85), l=(99, 12, 0, 0), ol=36, fc=7, ff=2, kvs=5, rs=5),  # the tine's ping, gone faster
         op(r=(99, 30, 20, 38), l=(99, 70, 30, 0), ol=85, fc=0, det=3, kvs=1, rs=1),
         op(r=(99, 60, 40, 55), l=(99, 20, 0, 0), ol=40, fc=1, kvs=2, rs=3)],
         fb=2),
     morph(mlvl=2, len=2)),   # mellow upright .. bright concert grand, and how long it rings
    ("CHIME", "a bright inharmonic bell for sparkling arps, Orbital-style",
     voice("PM CHIME", 5, [
         op(r=(99, 46, 30, 42), l=(99, 60, 0, 0), ol=99, kvs=2, rs=3),
         op(r=(99, 78, 55, 62), l=(99, 32, 0, 0), ol=58, fc=3, ff=5, kvs=4, rs=4),
         op(r=(99, 42, 28, 40), l=(99, 52, 0, 0), ol=84, fc=2, det=8, kvs=2, rs=3),
         op(r=(99, 88, 65, 70), l=(99, 22, 0, 0), ol=44, fc=7, kvs=5, rs=5),
         op(r=(99, 38, 26, 38), l=(99, 58, 0, 0), ol=78, fc=0, kvs=1, rs=2),
         op(r=(99, 70, 50, 58), l=(99, 26, 0, 0), ol=48, fc=1, kvs=3, rs=3)],
         fb=3),
     morph(mlvl=3, mrat=1, len=1)),   # soft .. bright and ringing, and the ping's ratio
    ("WINDOW", "a soaring glassy lead with a wide chorus spread, the Windowlicker manner",
     voice("PM WINDOW", 5, [
         op(r=(99, 36, 26, 48), l=(99, 90, 86, 0), ol=99, kvs=1, rs=1),
         op(r=(99, 50, 36, 54), l=(99, 42, 38, 0), ol=48, fc=1, kvs=2, rs=2),
         op(r=(99, 40, 28, 50), l=(99, 82, 78, 0), ol=74, fc=2, det=9, kvs=1, rs=1),
         op(r=(99, 58, 42, 56), l=(99, 30, 26, 0), ol=38, fc=3, ff=2, kvs=3, rs=3),
         op(r=(99, 34, 24, 46), l=(99, 86, 82, 0), ol=86, fc=0, det=6, kvs=1, rs=1),
         op(r=(99, 46, 34, 52), l=(99, 36, 32, 0), ol=44, fc=1, kvs=2, rs=2)],
         fb=3, lfs=32, lfd=38, lpmd=5),
     morph(mlvl=2, dtun=3, len=1)),   # narrow .. wide and chorused
    ("KIDS", "two wide-detuned saws like a Juno-106 with its chorus on, the playground anthem",
     ENGI_ANALOG, (0, 45, 64, 0, 58, 8, 4, 64), (5, 70, 105, 55), 22, (0, 3, 0, 0, 4, 1, 0, 0)),
    ("ELECFEEL", "a warm round bass, the filter opening under the finger",
     ENGI_ANALOG, (0, 8, 64, 0, 34, 16, 14, 64), (2, 62, 92, 38), 42, (0, 1, 0, 0, 4, 2, 2, 0)),
    ("ROYGBIV", "a warm worn tape-memory pad with a little hiss; pair it with the JUNGLE world's tape delay",
     ENGI_ANALOG, (0, 18, 56, 8, 42, 6, 3, 40), (16, 80, 100, 75), 14, (0, 2, 0, 1, 3, 1, 0, 0)),
    ("SLIPPERY", "a driven delay-soaked stab with the grit baked in; TONE pushes it further",
     ENGI_ANALOG, (0, 12, 64, 0, 50, 22, 55, 64), (1, 48, 72, 28), 38, (0, 0, 0, 0, 5, 3, 5, 0)),
    ("ONDES", "a reedy ondes-style lead, WOBBLE its ribbon vibrato",
     ENGI_ANALOG, (3, 4, 52, 6, 64, 10, 10, 56), (8, 72, 106, 68), 20, (0, 1, 0, 1, 3, 1, 1, 0)),
    ("PROPHET", "a five-voice poly stab in the Prophet-5 manner, brass with the filter opening",
     ENGI_ANALOG, (0, 14, 64, 0, 54, 14, 10, 64), (3, 66, 96, 44), 32, (0, 2, 0, 0, 5, 2, 1, 0)),
    ("AXEL", "a brassy 80s cop-show lead, the filter blinking on every press",
     ENGI_ANALOG, (0, 10, 64, 0, 46, 12, 8, 64), (2, 56, 92, 34), 58, (0, 0, 0, 0, 5, 2, 0, 0)),
    ("CARS", "a thin nasal saw riff with the resonance high, very 1979",
     ENGI_ANALOG, (0, 6, 64, 0, 40, 34, 12, 64), (1, 46, 82, 26), 48, (0, 0, 0, 0, 4, 4, 1, 0)),
    ("CLOUDS", "a soft wide pad that blooms slowly — the sky does the talking (no voice sample, ever)",
     ENGI_ANALOG, (0, 24, 60, 3, 38, 5, 0, 32), (30, 88, 112, 92), 10, (0, 2, 0, 1, 2, 1, 0, 0)),
    ("BLADER", "a soaring detuned lament lead, slow to bloom and long to let go",
     ENGI_ANALOG, (0, 20, 64, 2, 52, 9, 5, 48), (12, 78, 106, 72), 26, (0, 3, 0, 1, 3, 1, 0, 0)),
    ("RDYFLOOR", "a bouncy modular bass, the ladder filter snapping per note",
     ENGI_MOOG, (34, 44, 80, 3, 42, 22, 5, 64), (1, 52, 64, 24), 0, (3, 3, 2, 0, 0, 0, 2, 0)),
    ("DPIPAMH", "a bright plucky loop, the house-party riff",
     voice("PM DPIPAMH", 5, [
         op(r=(99, 52, 36, 48), l=(99, 44, 0, 0), ol=99, kvs=2, rs=3),
         op(r=(99, 82, 60, 66), l=(99, 26, 0, 0), ol=54, fc=2, kvs=4, rs=4),
         op(r=(99, 48, 34, 44), l=(99, 48, 0, 0), ol=84, fc=1, det=7, kvs=2, rs=3),
         op(r=(99, 90, 68, 72), l=(99, 18, 0, 0), ol=40, fc=5, ff=2, kvs=5, rs=5),
         op(r=(99, 44, 30, 42), l=(99, 52, 0, 0), ol=78, fc=0, kvs=1, rs=2),
         op(r=(99, 74, 54, 60), l=(99, 24, 0, 0), ol=46, fc=3, kvs=3, rs=3)],
         fb=2),
     morph(mlvl=2, len=1)),   # round .. bright and plucky
    ("CAFEMAR", "a dreamy wide-detuned trance lead, pure sunset terrace",
     ENGI_ANALOG, (0, 28, 64, 0, 50, 10, 6, 64), (10, 74, 104, 66), 24, (0, 3, 0, 0, 4, 1, 0, 0)),
    ("TAKONME", "a bright quick 80s riff lead, the filter blinking",
     ENGI_ANALOG, (0, 12, 64, 0, 64, 18, 5, 64), (1, 54, 76, 30), 44, (0, 1, 0, 0, 5, 2, 0, 0)),

    # ---- DAD, part two (0.25): three more packs the owner picked — 80s synthpop, French touch, and the
    # reserves plus two bass classics approximated on the LOFI chip arpeggiator (e = {CHIP, WAVE, DUTY,
    # CRSH, SWP, VIB, ARP, TONE}; ARP: OCT = root-octave-root, the Blue Monday jump; MIN = a minor triad
    # cycle, the Nightcall feel; the arp runs at its own chip rate, not synced to the beat). Same rules:
    # synthesized homages only, no samples; the names are nods to the tracks.
    ("JUSTCANT", "a bright bouncy square lead, the Just Can't Get Enough riff",
     ENGI_ANALOG, (1, 8, 64, 0, 66, 14, 4, 64), (1, 50, 80, 30), 40, (0, 1, 0, 0, 5, 2, 0, 0)),
    ("ITSASIN", "a dramatic minor synth bass with orchestral weight, It's a Sin",
     ENGI_ANALOG, (0, 6, 64, 0, 30, 20, 10, 64), (1, 55, 85, 30), 45, (0, 0, 0, 0, 4, 3, 1, 0)),
    ("RESPECT", "a bright detuned saw riff, A Little Respect",
     ENGI_ANALOG, (0, 10, 64, 0, 70, 12, 3, 64), (1, 48, 78, 28), 42, (0, 1, 0, 0, 5, 2, 0, 0)),
    ("ENOLAGAY", "a soft narrow pulse melody over the drum machine, Enola Gay",
     ENGI_ANALOG, (1, 6, 56, 0, 58, 10, 2, 56), (4, 60, 90, 40), 25, (0, 1, 0, 1, 3, 1, 0, 0)),
    ("WANTME", "a plucky mid lead, the Don't You Want Me hook",
     ENGI_ANALOG, (1, 6, 60, 0, 52, 14, 4, 60), (1, 45, 65, 22), 35, (0, 1, 0, 0, 4, 2, 0, 0)),
    ("EUROEXP", "a tight dry mechanical pulse, Trans-Europe Express",
     ENGI_ANALOG, (1, 0, 64, 0, 54, 8, 0, 64), (0, 40, 75, 20), 30, (0, 0, 0, 0, 3, 1, 0, 0)),
    ("ROBOTS", "a stiff chip pulse playing the Robots melody (no vocoder)",
     ENGI_LOFI, (2, 0, 64, 20, 0, 0, 0, 100), (0, 50, 90, 30), 0, (0, 0, 0, 2, 0, 0, 0, 3)),
    ("ONEMORE", "a euphoric filtered chord stab, One More Time",
     ENGI_ANALOG, (0, 16, 64, 0, 40, 10, 6, 64), (2, 60, 95, 40), 55, (0, 2, 0, 0, 5, 1, 1, 0)),
    ("DANCE", "a bright 25% pulse chip riff, D.A.N.C.E.",
     ENGI_LOFI, (2, 0, 32, 15, 0, 0, 0, 110), (0, 45, 80, 25), 0, (0, 0, 4, 2, 0, 0, 0, 4)),
    ("NITECALL", "a minor chip arpeggio cycling root-minor-fifth, Nightcall",
     ENGI_LOFI, (2, 2, 64, 20, 0, 0, 3, 95), (0, 55, 75, 30), 0, (0, 0, 0, 2, 0, 0, 0, 3)),
    ("REMINDME", "a bright detuned saw lead, the Remind Me riff",
     ENGI_ANALOG, (0, 14, 64, 0, 62, 12, 5, 64), (2, 55, 88, 35), 35, (0, 1, 0, 0, 4, 2, 0, 0)),
    ("FEMME", "a warm detuned saw theme, Le Femme d'Argent",
     ENGI_ANALOG, (0, 22, 60, 2, 44, 8, 3, 48), (10, 75, 105, 70), 18, (0, 2, 0, 1, 3, 1, 0, 0)),
    ("PRETEND", "an anthemic detuned saw riff, Time to Pretend",
     ENGI_ANALOG, (0, 30, 64, 0, 60, 10, 5, 64), (3, 65, 100, 45), 30, (0, 2, 0, 0, 4, 1, 0, 0)),
    ("FRIENDS", "a warm building lead, All My Friends",
     ENGI_ANALOG, (0, 18, 64, 0, 52, 10, 8, 56), (14, 70, 100, 60), 22, (0, 2, 0, 1, 3, 1, 1, 0)),
    ("HALCYON", "a euphoric wide supersaw lead, pure trance",
     ENGI_ANALOG, (0, 60, 64, 0, 66, 8, 4, 64), (6, 70, 105, 55), 28, (0, 3, 0, 0, 4, 1, 0, 0)),
    ("BLUEMON", "a chip bass jumping root-octave-root, the Blue Monday feel",
     ENGI_LOFI, (2, 0, 40, 25, 0, 0, 1, 95), (0, 40, 70, 20), 0, (0, 0, 4, 3, 0, 0, 0, 3)),
    ("FEELLOVE", "a dark saw chip bass on the octave jump, the I Feel Love pulse",
     ENGI_LOFI, (2, 2, 64, 15, 0, 0, 1, 70), (0, 35, 65, 18), 0, (0, 0, 2, 2, 0, 0, 0, 4)),
]


def main(path):
    assert len(BANK) == 70, "the bank is nine groups of four plus the dad's thirty-four (pm_engine.h PM_NPRESET)"
    moog_names = [e[0] for e in BANK if len(e) == 7 and e[2] == ENGI_MOOG]
    assert moog_names == list(MOOG_PATCHES), "the ladder group's order must match MOOG_PATCHES"
    homes = ["KALIMBA", "MOOG", "CHIPLEAD", "BOWL", "BLORP", "HICAZ", "LADDER", "CLOUDPAD", "MONK"]           # each pet's own sound: first in its group
    for i, h in enumerate(homes):
        assert BANK[i * 4][0] == h, f"{PETS[i]}'s own sound must be preset {i * 4}"
    for e in BANK:
        name = e[0]
        assert len(name) <= 8 and name.isupper(), name     # (the gauge shows it)
        if len(e) == 4:                                   # an FM6 preset: (name, desc, voice, morph)
            assert len(e[3]) == len(MORPH_KEYS), name
        else:                                             # another engine's: (name, desc, eng, e[8], env[4], fenv, tone[8])
            assert len(e) == 7 and len(e[3]) == 8 and len(e[4]) == 4 and len(e[6]) == 8, name
            assert all(-128 <= v <= 127 for v in e[3]), name      # (preset_t.e is int8)
    L = ["/* generated by tools/gen_pm_patches.py: PurpleMonkey's sounds (FM6 voices packed, the other engines'",
         " * preset values), PM_NPRESET of them, four a pet (the pet's own first: pm_preset_home) then the dad's",
         " * hidden stash, each with its",
         " * TONE recipe. The engine follows the preset (pm_sound.c): MONKEY and BIRD play FM6, CAT ANALOG,",
         " * DOG TRIO, LLAMA PHYS, FROG the ladder (engine 14), then the VA group (engine 13) and the drones;",
         " * engines.c ENGINES[]: ANALOG 0, TRIO 6, PHYS 9, FM6 12,",
         " * VA 13, MOOG 14; the VA patches load from eng_va.c's factory presets, PM_PRESET_VA below, the",
         " * ladder's from pm_moog.h, PM_PRESET_MOOG below). */",
         "#pragma once",
         f"static const uint8_t PM_PRESET_ENG[{len(BANK)}] = {{" +
         ", ".join(str(e[2] if len(e) == 7 else ENGI_FM6) for e in BANK) + "};",
         f"static const uint8_t PM_FM6[{len(BANK)}][128] = {{"]
    for e in BANK:
        if len(e) == 4:
            L.append("    {" + ", ".join(str(x) for x in pack(e[2])) + f"}},   /* {e[0]} */")
        else:
            L.append("    {0},   /* " + e[0] + ": not FM6 (PM_PRESET_E below) */")
    L.append("};")
    L.append("static const char *const PM_PRESET_NAME[" + str(len(BANK)) + "] = {" +
             ", ".join(f'"{e[0]}"' for e in BANK) + "};")
    L.append("/* TONE per detent, FM6 presets: " + ", ".join(MORPH_KEYS) + " (pm_sound.c pm_sound_apply) */")
    L.append(f"static const int8_t PM_MORPH[{len(BANK)}][{len(MORPH_KEYS)}] = {{")
    for e in BANK:
        row = e[3] if len(e) == 4 else [0] * len(MORPH_KEYS)
        L.append("    {" + ", ".join(str(x) for x in row) + f"}},   /* {e[0]} */")
    L.append("};")
    L.append("/* the other engines' presets: P_E0..P_E7, the ADSR (ATK DEC SUS REL), ENV->FLT, and TONE's")
    L.append(" * per-detent delta on each P_E (pm_sound.c clamps against the engine's edit[] ranges). Zero rows")
    L.append(" * are FM6 presets, which carry a packed voice above instead. */")
    L.append(f"static const int8_t PM_PRESET_E[{len(BANK)}][8] = {{")
    for e in BANK:
        row = e[3] if len(e) == 7 else [0] * 8
        L.append("    {" + ", ".join(str(x) for x in row) + f"}},   /* {e[0]} */")
    L.append("};")
    L.append(f"static const uint8_t PM_PRESET_ENV[{len(BANK)}][4] = {{")
    for e in BANK:
        row = e[4] if len(e) == 7 else [0] * 4
        L.append("    {" + ", ".join(str(x) for x in row) + f"}},   /* {e[0]} */")
    L.append("};")
    L.append(f"static const int8_t PM_PRESET_FENV[{len(BANK)}] = {{" +
             ", ".join(str(e[5] if len(e) == 7 else 0) for e in BANK) + "};")
    L.append(f"static const int8_t PM_PRESET_TONE[{len(BANK)}][8] = {{")
    for e in BANK:
        row = e[6] if len(e) == 7 else [0] * 8
        L.append("    {" + ", ".join(str(x) for x in row) + f"}},   /* {e[0]} */")
    L.append("};")
    L.append("/* the VA group's factory preset in eng_va.c VA_PRESETS (255 = not VA: pm_sound.c loads the")
    L.append(" * patch through the engine vtable's blob_preset), and the track's voice mode per preset")
    L.append(" * (core.h: V_POLY 0 .. V_UNISON 3; pm_sound.c writes P_VOICE on every preset change) */")
    L.append(f"static const uint8_t PM_PRESET_VA[{len(BANK)}] = {{" +
             ", ".join(str(VA_K.get(e[0], 0xFF)) for e in BANK) + "};")
    L.append(f"static const uint8_t PM_PRESET_VOICE[{len(BANK)}] = {{" +
             ", ".join(str(VOICE_OF.get(e[0], 0)) for e in BANK) + "};")
    L.append("/* the scale each preset's white keys play (pm_engine.h PM_SC_*: PENT 0, HICAZ 1, RAST 2, USSAK 3);")
    L.append(" * pm_out.c applies it with the tuning map below when SOUND changes */")
    L.append(f"static const uint8_t PM_PRESET_SCALE[{len(BANK)}] = {{" +
             ", ".join(str(SCALE_ID[SCALE_OF.get(e[0], "PENT")]) for e in BANK) + "};")
    L.append("/* the LADDER group's patch row in pm_moog.h (255 = not the ladder engine: pm_sound.c loads the")
    L.append(" * patch with the preset, moog_load_patch) */")
    L.append(f"static const uint8_t PM_PRESET_MOOG[{len(BANK)}] = {{" +
             ", ".join(str(moog_names.index(e[0]) if e[0] in moog_names else 0xFF) for e in BANK) + "};")
    L.append("/* the tuning map per preset: 12 signed fine units (1 cent ~= 2.367), one per semitone class")
    L.append(" * (0 = C .. 11 = B), applied at note-on by voice.c's voice_fine_map; all-zero rows are equal")
    L.append(" * temperament. The makam rows are Arel-Ezgi-Uzdilek commas on D — see CENTS above; editable. */")
    L.append(f"static const int16_t PM_PRESET_FINE[{len(BANK)}][12] = {{")
    for e in BANK:
        L.append("    {" + ", ".join(str(x) for x in fine_row(e[0])) + f"}},   /* {e[0]} */")
    L.append("};")
    Path(path).write_text("\n".join(L) + "\n")
    print(f"pm patches: {len(BANK)} -> {path}")
    # the ladder engine's own header (eng_moog.c includes it): the patch rows and the factory presets
    M = ["/* generated by tools/gen_pm_patches.py: the LADDER engine's patches and factory presets",
         " * (eng_moog.c, a credited FMini-1 port; the patch bytes are FMini-1's FG_* layout) */",
         "#pragma once",
         f"#define PM_MOOG_N {len(moog_names)}u",
         f"static const uint8_t PM_MOOG_PATCH[PM_MOOG_N][32] = {{"]
    for nm in moog_names:
        M.append("    {" + ", ".join(str(x) for x in MOOG_PATCHES[nm]) + f"}},   /* {nm} */")
    M.append("};")
    M.append("static const preset_t PM_MOOG_PRESETS[PM_MOOG_N] = {")
    for e in BANK:
        if len(e) == 7 and e[2] == ENGI_MOOG:
            M.append(f"    {{\"{e[0]}\", {{" + ", ".join(str(x) for x in e[3]) + "}, {"
                     + ", ".join(str(x) for x in e[4]) + f"}}, {e[5]}, 0, {{0, 0, 0, 0}}, 0}},")
    M.append("};")
    Path(path).parent.joinpath("pm_moog.h").write_text("\n".join(M) + "\n")
    print(f"pm moog: {len(moog_names)} patches -> {Path(path).parent.joinpath('pm_moog.h')}")


if __name__ == "__main__":
    main(sys.argv[1])
