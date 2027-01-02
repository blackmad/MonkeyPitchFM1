/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* PurpleMonkey FM-1: the synth part's sound (main loop). Part 0 plays the preset SOUND (the PRESETS knob)
 * picks from the bank (tools/gen_pm_patches.py: pm_fm6.h, PM_NPRESET sounds, four a pet, the pet's own first),
 * and THE ENGINE FOLLOWS THE PRESET: Monkey and Bird play FM6 (a packed voice), Cat ANALOG, Dog TRIO, Llama
 * PHYS (their presets are the engine's eight P_E values, its ADSR, the ENV->FLT amount and a TONE recipe).
 * Stepping SOUND across pets switches engine through voice.c's fade (eng_req and the new values written
 * together, IRQ off); within one engine a preset change edits live under the sounding notes, as FM6 always
 * has (PM_PET_LOAD 0). Nothing of a patch is edited by the player but four bounded knobs (KNOB 1..4 in SYNTH):
 *   TONE    the preset's own recipe: for FM6, per detent how far each of FM6's macros moves (PM_MORPH: FB,
 *           MLVL the modulators' level, MRAT their ratio, MEG their envelope rate, VMOD, DTUN the carriers'
 *           spread; and LEN); for the other engines, per detent how far each of their P_E values moves
 *           (PM_PRESET_TONE, clamped against the engine's own edit[] ranges)
 *   WOBBLE  0 .. 8: the vibrato deeper and a little faster (FM6: the voice's LFO pitch depth, speed,
 *           sensitivity; the others: the track LFO's pitch depth and rate)
 *   SPACE   the reverb send around the pet's own, and a delay send above the middle
 *   LENGTH  FM6: every operator's decay rates (R2, R3) and, half as far, its release rate (R4); the others:
 *           the ADSR's decay and release (higher is slower: ENV_EXP falls with the value)
 * WORLD (the ALGORITHM knob) is not a patch edit: its send offsets come from pm_fx.c (pm_fx_sends) and are
 * added to the reverb / delay sends here, and its chorus send is wholly its own (0 without a world that wants
 * one). The world's insert and bus parameters are pm_fx.c's, not this file's.
 * WOBBLE and LENGTH (and TONE's LEN) are edits of the patch: the sounding notes follow (fm6_put_patch load 0).
 * A preset change loads its patch under the sounding notes too (PM_PET_LOAD 0), except that an engine change
 * ends them (the fade).
 * Included after engines.c (eng_fm6.c), params.c, pm_out.c and pm_fx.c. */
#include "pm_fm6.h"
#define PM_LENGTH_STEP 2         /* DX7 rate points per LEN step towards longer (16 at the end), half that towards shorter */
#define PM_RELEASE_MIN 34        /* the slowest release rate LEN reaches */
#define PM_ADSR_STEP 4           /* ADSR points per LENGTH detent for the other engines (DEC; REL half as far) */
#ifndef PM_PET_LOAD
#define PM_PET_LOAD 0            /* a preset change: 0 the patch is edited under the sounding notes, 1 they stop (a DX7 program change) */
#endif
#define PM_SYNTH_LEVEL 110       /* P_LEVEL of the part (104 = 0 dB, 0.5 dB steps): a note against a kick */
enum { PMM_FB, PMM_MLVL, PMM_MRAT, PMM_MEG, PMM_VMOD, PMM_DTUN, PMM_LEN };   /* PM_MORPH's columns */

static struct { uint8_t valid, pet, preset, world, eng; int8_t tone, wobble, space, length; } pms;

static void pm_sound_patch(uint32_t preset, int32_t length, int32_t wobble, int load)
{
    uint8_t v[FP_SIZE + 1u];
    uint32_t o, i;
    fm6_unpack(PM_FM6[preset % PM_NPRESET], v);
    if (wobble > 0) {                            /* vibrato: depth up to 99, a little faster, pitch-sensitive */
        v[FP_LPMD] = (uint8_t)clamp((int32_t)v[FP_LPMD] + wobble * 9, 0, 99);
        v[FP_LFS] = (uint8_t)clamp((int32_t)v[FP_LFS] + wobble * 2, 0, 99);
        if (v[FP_LPMS] < 3u)
            v[FP_LPMS] = 3;
    }
    for (o = 0; o < 6u; o++)
        for (i = 1; i < 4u; i++) {               /* R2, R3: the decay; R4: the release, half as far and never slower
                                                  * than PM_RELEASE_MIN (a let-go note is gone in a few seconds) */
            uint8_t *r = &v[o * FP_OP + FP_R1 + i];
            int32_t d = length > 0 ? length * PM_LENGTH_STEP : length * PM_LENGTH_STEP / 2;
            if (i == 3u)
                *r = (uint8_t)clamp((int32_t)*r - d / 2, *r < PM_RELEASE_MIN ? *r : PM_RELEASE_MIN, 99);
            else
                *r = (uint8_t)clamp((int32_t)*r - d, 12, 99);
        }
    fm6_put_patch(PM_PART, v, load);
}

/* a non-FM6 preset into the part: its eight P_E values with TONE's deltas (clamped against the engine's own
 * edit[] ranges, so a recipe can never push a value out of range), its ADSR with LENGTH's stretch, the
 * ENV->FLT amount, and WOBBLE as the track LFO's pitch depth and rate. Written live like the FM6 macros
 * below, except that an engine change needs eng_req and the values together (the caller holds the IRQ off). */
static void pm_sound_e_load(uint32_t preset, int32_t tone, int32_t length, int32_t wobble)
{
    track_t *t = &trk[PM_PART];
    const engine_t *en = ENGINES[eng_idx(PM_PRESET_ENG[preset])];
    const int8_t *e = PM_PRESET_E[preset];
    uint32_t i;
    int32_t len = clamp(length, -16, 16);
    if (PM_PRESET_ENG[preset] == ENGI_VA)
        e = en->presets[PM_PRESET_VA[preset]].e;   /* the VA factory preset's own macros (eng_va.c VA_PRESETS) */
    for (i = 0; i < 8u; i++) {
        int32_t v = (int32_t)e[i] + tone * (int32_t)PM_PRESET_TONE[preset][i];
        t->p[P_E0 + i] = (int16_t)clamp(v, en->edit[i].min, en->edit[i].max);
    }
    t->p[P_ATK] = PM_PRESET_ENV[preset][0];
    t->p[P_DEC] = (int16_t)clamp((int32_t)PM_PRESET_ENV[preset][1] + len * PM_ADSR_STEP, 0, 127);
    t->p[P_SUS] = PM_PRESET_ENV[preset][2];
    t->p[P_REL] = (int16_t)clamp((int32_t)PM_PRESET_ENV[preset][3] + len * PM_ADSR_STEP / 2, 0, 127);
    t->p[P_ED_FLT] = PM_PRESET_FENV[preset];
    t->p[P_LD_PIT] = (int16_t)clamp(wobble * 8, 0, 63);
    t->p[P_LRATE] = (int16_t)clamp((int32_t)TP[P_LRATE].def + wobble * 2, 0, 127);
}

/* the engine's pet and knobs as the snapshot has them -> the part (cheap when nothing changed) */
static uint8_t pm_va_pend;           /* 1: a VA preset change's TONE awaits the engine switch */
static int8_t pm_va_tone;            /* .. the TONE value (-8 .. +8) to apply once ENGI_VA is live */
static void pm_sound_apply(uint32_t pet, int32_t preset, int32_t tone, int32_t wobble, int32_t space, int32_t length,
                           int32_t world)
{
    static const uint8_t REV[PM_NPET] = {[PM_MONKEY] = 26, [PM_CAT] = 30, [PM_DOG] = 44, [PM_LLAMA] = 56, [PM_BIRD] = 34,
        [PM_STORK] = 40, [PM_FROG] = 38, [PM_OWL] = 50, [PM_TURTLE] = 60, [PM_OCTOPUS] = 36, [PM_DAD] = 0};   /* the dad starts dry */
    track_t *t = &trk[PM_PART];
    const int8_t *w;
    int32_t len, morph = tone, rev_off, dly_off, chor_off, dist_off;
    uint32_t eng;
    world %= PM_NWORLD;
    pm_fx_sends((uint32_t)world, &rev_off, &dly_off, &chor_off, &dist_off);
    if (pm_is_drum_pet(pet) && pms.valid) {       /* on the drum pet, SOUND picks a drum kit (0..6), not a synth preset */
        if (pms.pet != pet || pms.space != space || pms.world != world) {
            t->p[P_REV] = (int16_t)clamp(REV[pet % PM_NPET] + space * 7 + rev_off, 0, 127);
            t->p[P_DLY] = (int16_t)clamp((space > 0 ? space * 12 : 0) + dly_off, 0, 127);
            t->p[P_CHOR] = (int16_t)clamp(chor_off, 0, 127);
            t->p[P_DIST] = (int16_t)clamp(dist_off, 0, 127);
            pms.pet = (uint8_t)pet;
            pms.space = (int8_t)space;
            pms.world = (uint8_t)world;
        }
        return;
    }
    preset = clamp(preset, 0, (int32_t)PM_NPRESET - 1);
    eng = PM_PRESET_ENG[preset];                  /* the engine follows the preset, not the pet */
    w = PM_MORPH[preset];
    len = clamp(tone * w[PMM_LEN] + length, -16, 16);   /* (PM_MORPH's LEN column is 0 for the other engines) */
    if (pm_va_pend && pms.preset == (uint8_t)preset && t->engine == ENGI_VA) {
        /* a VA preset change's deferred TONE: the engine switch and its load path have run by now, so P_E
         * moves the patch's macros live (va_block) without failing the load's equality check */
        pm_sound_e_load((uint32_t)preset, pm_va_tone, length, wobble);
        pm_va_pend = 0;
    }
    if (!pms.valid || pms.preset != preset || pms.eng != eng) {
        /* a preset change: the new engine's values and eng_req go together (voice.c's engine_block fades the
         * old engine's sounding notes out, then switches); within one engine the change is live below */
        fm1_irq_off();
        t->eng_req = (uint8_t)eng;
        t->p[P_VOICE] = (int16_t)PM_PRESET_VOICE[preset];
        if (eng == ENGI_FM6) {
            t->p[P_E0] = 0;
            t->p[P_E7] = 0;               /* FM6's slot selector: PTCH stays 0, or fm6_poll would load a
                                           * factory slot over the pet's patch */
            t->p[P_ED_FLT] = 0;           /* the other engines' edits stay out of FM6's way */
            t->p[P_LD_PIT] = 0;
            t->p[P_LRATE] = TP[P_LRATE].def;
            t->preset = 0xFF;
            pm_va_pend = 0;
        } else if (eng == ENGI_VA) {
            /* the patch loads from the factory preset through the vtable, and P_E holds that preset's macros
             * exactly, so the engine switch's load path (va_track_loaded) reloads the same patch by its
             * equality check. TONE's deltas wait (pm_va_pend) until the switch has run: written now they
             * would fail the check and the load would fall back to the init patch. (A VA -> VA change has
             * no switch, so the direct blob_preset above is what loads it.) */
            t->preset = PM_PRESET_VA[preset];
            if (ENGINES[eng_idx(eng)]->deep && ENGINES[eng_idx(eng)]->deep->blob_preset)
                ENGINES[eng_idx(eng)]->deep->blob_preset(t, PM_PRESET_VA[preset]);
            pm_sound_e_load((uint32_t)preset, 0, length, wobble);
            pm_va_tone = (int8_t)tone;
            pm_va_pend = 1;
        } else if (eng == ENGI_MOOG) {
            /* the ladder's patch (waves, ranges, mixer — pm_moog.h) loads with the preset; its P_E (CUT ..
             * MOD, KBD) are the generic load below, live under the sounding notes like the other engines */
            t->preset = 0xFF;
            pm_va_pend = 0;
            moog_load_patch(PM_PART, PM_PRESET_MOOG[preset]);
            pm_sound_e_load((uint32_t)preset, tone, length, wobble);
        } else {
            t->preset = 0xFF;
            pm_va_pend = 0;
            pm_sound_e_load((uint32_t)preset, tone, length, wobble);
        }
        fm1_irq_on();
        if (eng == ENGI_FM6)
            pm_sound_patch((uint32_t)preset, len, wobble, PM_PET_LOAD);
    } else if (eng == ENGI_FM6) {
        if (pms.wobble != wobble || pms.length != length || (pms.tone != tone && w[PMM_LEN])) {
            pm_sound_patch((uint32_t)preset, len, wobble, 0);
        }
    } else if (pms.tone != tone || pms.length != length || pms.wobble != wobble) {
        pm_sound_e_load((uint32_t)preset, tone, length, wobble);   /* live, like the FM6 macros below */
    }
    if (!pms.valid || pms.pet != pet || pms.space != space || pms.world != world) {
        t->p[P_REV] = (int16_t)clamp(REV[pet % PM_NPET] + space * 7 + rev_off, 0, 127);
        t->p[P_DLY] = (int16_t)clamp((space > 0 ? space * 12 : 0) + dly_off, 0, 127);
        t->p[P_CHOR] = (int16_t)clamp(chor_off, 0, 127);   /* the chorus send is the world's own */
        t->p[P_DIST] = (int16_t)clamp(dist_off, 0, 127);   /* .. and so is the drive */
    }
    if (eng == ENGI_FM6) {                        /* FM6's macros; the other engines' P_E are their sound */
        t->p[P_E1] = (int16_t)clamp(morph * w[PMM_FB] / 8, -7, 7);
        t->p[P_E2] = (int16_t)clamp(morph * w[PMM_MLVL], -64, 63);
        t->p[P_E3] = (int16_t)clamp(morph * w[PMM_MRAT] / 8, -16, 16);
        t->p[P_E4] = (int16_t)clamp(morph * w[PMM_MEG], -64, 63);
        t->p[P_E5] = (int16_t)clamp(morph * w[PMM_VMOD] / 8, -7, 7);
        t->p[P_E6] = (int16_t)clamp(morph > 0 ? morph * w[PMM_DTUN] : 0, 0, 127);   /* (DTUN only spreads: 0 at HOME and below) */
    }
    pms.valid = 1;
    pms.pet = (uint8_t)pet;
    pms.preset = (uint8_t)preset;
    pms.world = (uint8_t)world;
    pms.eng = (uint8_t)eng;
    pms.tone = (int8_t)tone;
    pms.wobble = (int8_t)wobble;
    pms.space = (int8_t)space;
    pms.length = (int8_t)length;
}

/* power-on: the song's globals, every part FM6 with the init voice (the first pm_sound_apply loads the
 * power-on pet's own preset and its engine, with nothing sounding yet: the switch is at once), the other
 * parts silent */
static void pm_sound_init(void)
{
    uint32_t i, k;
    fm1_irq_off();
    for (i = 0; i < G_COUNT; i++)
        song.g[i] = GP[i].def;
    for (k = 0; k < NTRK; k++) {
        track_t *t = &trk[k];
        for (i = 0; i < P_E0; i++)
            t->p[i] = TP[i].def;
        for (i = 0; i < 8u; i++)
            t->p[P_E0 + i] = 0;                  /* FM6's macros: neutral */
        t->eng_req = t->engine = ENGI_FM6;
        t->p[P_VOICE] = V_POLY;
        t->p[P_DIST] = t->p[P_CHOR] = t->p[P_DLY] = t->p[P_REV] = 0;
        t->p[P_MUTE] = k != PM_PART;
    }
    trk[PM_PART].p[P_LEVEL] = PM_SYNTH_LEVEL;
    fm6_init();                                  /* every part the init voice, Dexed's function settings */
    fm6_slot[PM_PART] = 0;                       /* (PTCH stays 0: the patch is the pet's, not a slot's) */
    pms.valid = 0;
    pm_va_pend = 0;
    fm1_irq_on();
}
