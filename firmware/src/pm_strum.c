/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* The STRUM style's voicing (pm_engine.h): the white keys are the strings of a chord harp, each press plucking
 * the chord tone nearest the key's own pitch, so a finger running across the keys strums the pet's chord
 * upward. The voicing is ported from FoMni (charlesvestal/fm1-fomni, GPL-3.0-only, firmware/src/dsp/omni.c:
 * fold() and OM_TYPE_TONES verbatim, the window scheme adapted), itself after Chordian (Jan125/pb.chordian,
 * CC0 1.0) and the OM-84/OM-108 strumplate layout — those are facts, not copied expression. FoMni expects a
 * finger holding a chord key while another swipes; a one-year-old cannot, so PurpleMonkey picks a consonant
 * chord per pet instead (PM_STRUM_CHORD). Credited in docs/UPSTREAM.md and LICENSING.md. */
#include "pm_engine.h"

/* the three tones (semitones over the root) of each chord type — FoMni's OM_TYPE_TONES, verbatim */
static const int8_t PM_STRUM_TONES[9][3] = {
    {0, 4, 7}, {0, 3, 7}, {0, 4, 10}, {0, 4, 11}, {0, 3, 10}, {0, 3, 6}, {0, 4, 8}, {0, 5, 7}, {0, 4, 2}};
enum { PM_CH_MAJ, PM_CH_MIN, PM_CH_7, PM_CH_MAJ7, PM_CH_MIN7, PM_CH_DIM, PM_CH_AUG, PM_CH_SUS4, PM_CH_ADD9 };

/* fold() — FoMni, verbatim: the pitch at or above lo whose pitch class is pc */
static int pm_strum_fold(int pc, int lo) { return lo + (((pc - lo) % 12) + 12) % 12; }

/* a pet's chord: {root (semitones above C), type} — distinct consonant colors per pet: sunny triads,
 * warm 7ths, open sus4 / add9 voicings, and the stork's D major inside Hicaz (D minor in Ussak) */
static const uint8_t PM_STRUM_CHORD[PM_NPET][2] = {
    [PM_MONKEY] = {0, PM_CH_MAJ}, [PM_CAT] = {9, PM_CH_MIN7}, [PM_DOG] = {5, PM_CH_MAJ},
    [PM_LLAMA] = {2, PM_CH_ADD9}, [PM_BIRD] = {7, PM_CH_SUS4}, [PM_STORK] = {2, PM_CH_MAJ},
    [PM_FROG] = {0, PM_CH_ADD9}, [PM_OWL] = {5, PM_CH_MAJ7}, [PM_TURTLE] = {0, PM_CH_MAJ7},
    [PM_OCTOPUS] = {0, PM_CH_MAJ}, [PM_DAD] = {0, PM_CH_MAJ}};   /* the dad strums a plain C major, of course */

/* a white key's natural pitch (F3 = 53 .. G5 = 79) */
static uint32_t pm_strum_natural(uint32_t white)
{
    static const uint8_t W[7] = {0, 2, 4, 5, 7, 9, 11};   /* semitones above F, per white key */
    return 53u + 12u * (white / 7u) + W[white % 7u];
}

uint32_t pm_strum_note(const pm_t *pm, uint32_t key)
{
    const uint8_t *ch = PM_STRUM_CHORD[pm->pet % PM_NPET];
    int root = ch[0], ctype = ch[1], p = (int)pm_strum_natural(pm_white_key(key % PM_NKEY));
    int best = p, bestd = 99, i;
    if (pm->pet == PM_STORK && pm->scale == PM_SC_USSAK)
        ctype = PM_CH_MIN;                    /* Ussak has F natural (D minor triad) instead of F# */
    for (i = 0; i < 3; i++) {                 /* the chord tone nearest the key's own pitch (within a tritone) */
        int c = pm_strum_fold(root + PM_STRUM_TONES[ctype % 9u][i], p - 6);
        int d = c - p;
        if (d < 0)
            d = -d;
        if (d < bestd) {
            bestd = d;
            best = c;
        }
    }
    return (uint32_t)best;
}
