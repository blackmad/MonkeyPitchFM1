/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* PurpleMonkey FM-1: the WORLD knob's audio chain (the environments of pm_ui.c PM_WORLDS). The world changes
 * three things, together:
 *
 *   sends    offsets on the synth part's reverb / delay / chorus sends (pm_sound.c pm_sound_apply adds them;
 *            the drums keep their own fixed send into the shared buses)
 *   globals  the shared buses' own parameters (song.g: delay time / feedback / colour, reverb size / damp,
 *            chorus rate / depth), written when the new world takes over
 *   insert   a master insert on the full mix (synth, drums and the voice together), between fx.c's dry+wet sum
 *            and master_out: a noise bed (rain, rumble, and JUNGLE's critters — bird chirps, water drops,
 *            insect shimmer, panned and only while the toy is played), a bitcrusher, a state-variable filter,
 *            a 4-stage phaser, RADIO's 1947 output color, and JUNGLE's tape delay and glue compressor (after
 *            X0X), each world picking its own chain and parameters
 *
 * The insert's DSP is adapted from Skiff (illuminus5/Skiff, GPL-3.0-only, same Felucca fx.c lineage): the
 * phaser is its cho_mode PHASER branch (four first-order allpasses (a + z^-1) / (1 + a z^-1) swept by the LFO,
 * run at an eighth of the input for headroom), the crusher its ins_shape IT_CRUSH (bit reduction, rounded)
 * with a sample-hold and a two-pole post low-pass, the filter the trapezoidal SVF of dsp.c as its ins_filter
 * runs it (LP / BP / HP from the two integrators, BP level-matched by the damping k). RADIO's output color is
 * ported from the Clavioline (MammothCheese/clavioline, GPL-3.0-only): its valve() amplifier and speaker()
 * cabinet, verbatim with their coefficients, adapted to the mix's scale (pmfx_radio below). JUNGLE's tape
 * delay and glue compressor are fixed-point ports of X0X's fxbus.c TAPE and master.c compressor
 * (charlesvestal/fm1-x0x, GPL-3.0-only): wow and flutter on the delay read, a saturated feedback loop, and a
 * feed-forward peak follower (pmfx_tape / pmfx_pump below).
 *
 * Changing the world is click-free: the UI thread only posts the new world (pmfx.pending); the audio ISR
 * fades the insert's wet share to 0 over ~3 ms (PMFX_SLOPE), swaps the configuration and clears the states at
 * silence, then fades back to the new world's wet share. A world whose wet share is 0 (NIGHT) leaves the
 * insert inactive and fx.c's own mix loop runs, bit-identical. Included after pm_out.c (fx.c's mix_l / wet /
 * master_out and dsp.c's helpers are above; pm_engine.h's PM_NWORLD too). */

/* ------------------------------------------------------------------ config --- */
enum { PMFX_Crush = 1, PMFX_SVF = 2, PMFX_Phaser = 4, PMFX_Noise = 8, PMFX_Radio = 16,
       PMFX_Tape = 32, PMFX_Pump = 64 };   /* insert stages, in chain order */
enum { PMFX_LP, PMFX_HP };                                 /* the SVF's output */
enum { PMFX_NZ_RAIN = 1, PMFX_NZ_RUMBLE = 2, PMFX_NZ_CRITTER = 4, PMFX_NZ_THUNDER = 8 };   /* the noise bed's shapes (combinable) */
#define PMFX_GDEF 0xff                                     /* a global field: keep the captured power-on default */
#define PMFX_SLOPE 256                                     /* the wet share's glide per sample: 32768 / 256 = 128
                                                            * samples, ~2.9 ms (the project's SL_RAMP rate) */
#define PMFX_RAIN_LP_K 16000                               /* the rain bed's two one-pole LPs after the averages,
                                                            * ~4.7 kHz each (Q15) */
#define PMFX_RAIN_HP_K 3700                                /* .. its HP, ~800 Hz */
#define PMFX_RUM_K 560                                     /* the rumble bed's cascaded LPs, ~120 Hz */
#define PMFX_MS(ms) ((ms) * (FS / 100u) / 10u)             /* ms -> samples */
#define PMFX_HZ (0xFFFFFFFFu / FS + 1u)                    /* a Hz as a phase increment (2^32 / FS, rounded up) */
#define PMFX_CR_RETRY PMFX_MS(250u)                        /* not playing: check again for critters soon */
#define PMFX_BED_HOLD (2u * FS)                            /* the bed plays on for 2 s after the last sound:
                                                            * the toy falls silent when nobody plays (the pet
                                                            * sleeps, the rain stops) */
#define PMFX_BED_PEAK 400                                  /* a block this loud counts as "being played" */
/* the tape delay (PMFX_Tape, after X0X's fxbus.c TAPE — charlesvestal/fm1-x0x, GPL-3.0-only): a mono line
 * (the mix summed, the echo added back to both sides — old tape delays were mono), wow (0.5 Hz) and flutter
 * (6.1 Hz) on the read, a darker loop (one-pole LP), softclip saturation and a 30 Hz DC block inside it,
 * feedback past unity for the runaway dub tail. Fixed parameters: 280 ms, feedback ~0.85, medium wear. */
#define PMFX_TAPE_LEN 12348u                               /* 280 ms at 44.1 kHz */
#define PMFX_TAPE_FDBK 27852                               /* ~0.85 Q15 (x1.15/0.85 headroom for wear) */
#define PMFX_TAPE_TONE 20000                               /* the loop LP coefficient, Q15 (~3 kHz) */
#define PMFX_TAPE_WOW PMFX_HZ / 2u                         /* 0.5 Hz */
#define PMFX_TAPE_FLUT (PMFX_HZ * 61u / 10u)               /* 6.1 Hz */
#define PMFX_TAPE_WOW_A (FS / 200u)                        /* wow depth: ~5 ms at full (we use /4 below) */
#define PMFX_TAPE_FLUT_A (FS / 2000u)                      /* flutter depth: ~0.5 ms */
#define PMFX_TAPE_HP_K 188                                 /* the 30 Hz DC block, Q15 (~0.0043) */
enum { PMFX_G_DTIME, PMFX_G_DFDBK, PMFX_G_DCOLOR, PMFX_G_RSIZE, PMFX_G_RDAMP, PMFX_G_CRATE, PMFX_G_CDEPTH,
       PMFX_NG };                                           /* the song.g globals a world owns, in row order */

typedef struct {
    int8_t rev_off, dly_off, chor_off, dist_off; /* the part's send offsets (pm_sound_apply adds them to its own base) */
    uint8_t g[PMFX_NG];                    /* absolute song.g values; PMFX_GDEF = the captured default */
    uint8_t insert;                        /* PMFX_* stages that run, in chain order noise -> crush -> svf -> phaser */
    uint8_t svf_mode, svf_cut, svf_reso;   /* the filter: PMFX_LP / PMFX_HP, cutoff index (30 Hz..16 kHz log),
                                           * resonance 0..127 */
    int8_t svf_wob;                        /* the cutoff's LFO wobble, index steps (+-), 0 = steady */
    uint8_t lfo_rate;                      /* the wobble's / the phaser's LFO (LFO_INC index, 0.05..40 Hz log) */
    uint8_t ph_depth, ph_fb;               /* the phaser: sweep depth 0..127, feedback 0..127 (x240 Q15) */
    uint8_t crush_sh, crush_hold, crush_lp; /* the crusher: bits taken, sample-hold (1/2/4/8), post-LP 0..127 */
    uint8_t noise_mode, noise_level;       /* the noise bed: PMFX_NZ_* shapes, level 0..127 (x258 Q15) */
    uint8_t wet;                           /* the wet share 0..127 (x258 Q15); 0 = the world bypasses the insert */
} pm_fx_cfg_t;

/* the worlds, in pm_ui.c PM_WORLDS order: NIGHT, SEA, BALLOONS, SPACE, MEADOW, SNOW, CANYON, CANDY, JUNGLE,
 * STORM, SPOOKY, CIRCUS, RADIO.
 * Cutoff indices: 32 ~ 150 Hz, 47 ~ 300 Hz, 57 ~ 500 Hz, 79 ~ 1.5 kHz, 93 ~ 3 kHz (30 Hz..16 kHz log over 0..127).
 * LFO rates: 21 ~ 0.15 Hz, 34 ~ 0.3 Hz, 44 ~ 0.5 Hz, 60 ~ 1.2 Hz (0.05..40 Hz log over 0..127). */
static const pm_fx_cfg_t PM_FX_CFG[PM_NWORLD] = {
    /* NIGHT: clean. No insert, no offsets, every global at its power-on default. */
    {0, 0, 0, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     0, PMFX_LP, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
    /* SEA: underwater. A resonant low-pass ~500 Hz whose cutoff wobbles +-12 steps at 0.3 Hz (the burble),
     * fully wet; a huge reverb (size 127, send +40); the delay send killed even with SPACE turned up. */
    {40, -50, 0, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, 127, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_SVF, PMFX_LP, 57, 100, 12, 34, 0, 0, 0, 0, 0, 0, 0, 127},
    /* BALLOONS: floating. A gentle 300 Hz high-pass (thin, light), fully wet; a slow deep chorus (rate 30
     * ~ 0.24 Hz, depth 90, send +50); a short sixteenth delay (time 2, feedback 40) and a little reverb. */
    {10, 20, 50, 0, {2, 40, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, 30, 90},
     PMFX_SVF, PMFX_HP, 47, 30, 0, 30, 0, 0, 0, 0, 0, 0, 0, 127},
    /* SPACE: cosmic. The 4-stage phaser at 0.5 Hz, deep, a third fed back, half wet (the notches need the dry
     * beside it); a quarter-note delay with long feedback (time 0, fdbk 90, send +30); a huge reverb (+30). */
    {30, 30, 0, 0, {0, 90, PMFX_GDEF, 127, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_Phaser, PMFX_LP, 0, 0, 0, 44, 100, 40, 0, 0, 0, 0, 0, 64},
    /* MEADOW: open, airy. A gentle 150 Hz high-pass (no rumble), fully wet; a very short bright 32nd slap
     * (time 3, feedback 30, colour 100, send +10); less reverb than the pet's own (-20); a little chorus. */
    {-20, 10, 15, 0, {3, 30, 100, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_SVF, PMFX_HP, 32, 20, 0, 40, 0, 0, 0, 0, 0, 0, 0, 127},
    /* SNOW: cold, digital. The crusher (10 bits taken = 6 left, each sample held 4) into a 3 kHz low-pass,
     * fully wet; a big reverb (size 100, send +35); the delay send pulled back. */
    {35, -20, 0, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, 100, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_Crush | PMFX_SVF, PMFX_LP, 93, 40, 0, 40, 0, 0, 10, 4, 60, 0, 0, 127},
    /* CANYON: big and dry. A gentle 150 Hz high-pass (thin desert air), fully wet; a long dark quarter-note
     * slap-back (time 0, feedback 65, colour 20 = dark tail, send +55 — echoes that walk back to you);
     * little reverb (-10). */
    {-10, 55, 0, 0, {0, 65, 20, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_SVF, PMFX_HP, 32, 20, 0, 40, 0, 0, 0, 0, 0, 0, 0, 127},
    /* CANDY: sweet and bright. A 300 Hz high-pass (thin sparkle), fully wet; a fast light chorus (rate 60
     * ~ 1.2 Hz, depth 40, send +40); a short bright sixteenth delay (colour 110, send +25); a little reverb. */
    {15, 25, 40, 0, {2, 30, 110, 80, PMFX_GDEF, 60, 40},
     PMFX_SVF, PMFX_HP, 47, 20, 0, 60, 0, 0, 0, 0, 0, 0, 0, 127},
    /* JUNGLE: wet and green, and now with the jungle FEEL — a tape delay (PMFX_Tape: wow, flutter, saturated
     * feedback — the dub echo) and a glue compressor (PMFX_Pump) on the whole mix, after X0X (charlesvestal/
     * fm1-x0x, GPL-3.0-only); under them the critters — pentatonic bird chirps, water drops, insect tremolo
     * (PMFX_NZ_CRITTER, panned, only while played); a short canopy slap (32nd, feedback 35, send +20) and a
     * little reverb (+10). No rain bed: the owner found the noise beds hissy, so the critters carry it. */
    {10, 20, 0, 0, {3, 35, 80, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_Noise | PMFX_Tape | PMFX_Pump, PMFX_LP, 0, 0, 0, 40, 0, 0, 0, 0, 0, PMFX_NZ_CRITTER, 10, 127},
    /* STORM: musical thunder. No rain/rumble noise beds (hissy); instead a low sine-sweep thunder
     * (PMFX_NZ_THUNDER, ~160→70 Hz over ~2.5 s, slow attack/decay) under a 1.5 kHz low-pass (the whole
     * mix, thunder included, muffled), fully wet; a wide reverb (size 110, send +30); the delay pulled back. */
    {30, -20, 0, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, 110, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_Noise | PMFX_SVF, PMFX_LP, 79, 30, 0, 40, 0, 0, 0, 0, 0, PMFX_NZ_THUNDER, 20, 127},
    /* SPOOKY: eerie. A slow shallow phaser (0.15 Hz, depth 60, feedback 30, ~3/4 wet); a slow deep chorus
     * (rate 25 ~ 0.19 Hz, depth 70, send +30); a long dark reverb (size 127, damp 100, send +40). */
    {40, -30, 30, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, 127, 100, 25, 70},
     PMFX_Phaser, PMFX_LP, 0, 0, 0, 21, 60, 30, 0, 0, 0, 0, 0, 96},
    /* CIRCUS: bright and bouncy. No insert: a fast light chorus (rate 50, depth 50, send +35), a sixteenth
     * oom-pah delay (feedback 45, colour 100, send +30), a medium bright reverb (size 70, send +15), and a
     * slight drive on the part (dist +25). */
    {15, 30, 35, 25, {2, 45, 100, 70, PMFX_GDEF, 50, 50},
     0, PMFX_LP, 0, 0, 0, 50, 0, 0, 0, 0, 0, 0, 0, 0},
    /* RADIO: 1947, the parlor. The Clavioline's output color on the whole mix (PMFX_Radio: the valve
     * amplifier's 2nd harmonic into the loudspeaker and cabinet — a ~100 Hz high-pass, +4 dB at 2.2 kHz, a
     * ~5.5 kHz low-pass), fully wet; a small warm room (send +15); no delay, no chorus. */
    {15, 0, 0, 0, {PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF, PMFX_GDEF},
     PMFX_Radio, PMFX_LP, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 127},
};

/* ------------------------------------------------------------------- state --- */
static struct {
    uint8_t world, pending;              /* the world running; the posted one + 1 (0 = none): the UI thread's
                                          * only write, read by the ISR at a block's start */
    int32_t w, w_target;                 /* the wet share now / its target, Q15 (glides at PMFX_SLOPE) */
    uint32_t lfo, lfo_inc;               /* the wobble's / phaser's LFO phase and per-sample increment */
    tsvf_t svfc;                         /* the filter's coefficients this block */
    int32_t svf_k;                       /* its damping, Q12 (the BP's level match too) */
    int32_t ph_a, ph_fb;                 /* the phaser's coefficient this block (Q15), its feedback (Q15) */
    int32_t crush_k;                     /* the crusher's post-LP coefficient, Q15 */
    uint32_t crush_sh, crush_hm;         /* .. bits taken, the hold mask (hold - 1) */
    uint8_t noise_mode;                  /* the noise bed's shapes (PMFX_NZ_*) */
    int32_t noise_q15;                   /* .. its level, Q15 */
    uint32_t bed_idle;                   /* samples since the mix was last above PMFX_BED_PEAK (capped) */
    int32_t bed_g;                       /* the bed's gain now, Q15 (glides at PMFX_SLOPE) */
    /* per-channel state, L then R */
    int32_t z[2][2];                     /* the SVF's two integrators */
    int32_t phs[2][4], phy[2];           /* the phaser's four allpass states and its last output (the feedback) */
    int32_t clp[2][2], chold[2];         /* the crusher's post-LP poles and held sample */
    uint32_t ccnt[2];                    /* .. samples left of the held one */
    int32_t rx1[2][3], rx2[2][3], ry1[2][3], ry2[2][3];   /* the radio's three biquads, per channel */
    uint32_t nz[2];                      /* the noise bed's xorshift states (never 0: seeded at apply) */
    int32_t nlp[2][5], nrum[2][2];       /* .. the rain's 2 average states + 2 LPs + HP tracker, the rumble's 2 LPs */
    /* the tape delay (PMFX_Tape): a mono line, the mix summed in, the echo back to both sides */
    uint32_t tape_w;                     /* the write position */
    int32_t tape_lp;                     /* the feedback loop's low-pass state */
    int32_t tape_hp;                     /* the DC block's state */
    uint32_t tape_wow_ph, tape_flut_ph;  /* the wow / flutter LFO phases */
    /* the compressor (PMFX_Pump): a feed-forward glue compressor on the stereo mix */
    int32_t pump_env;                    /* the envelope follower (peak, Q15) */
    int32_t pump_gain;                   /* the gain now, Q15 (glides toward the target per sample) */
    int32_t pump_target;                 /* the gain's target this block, Q15 (pmfx_pump sets it) */
    /* the critters (PMFX_NZ_CRITTER / PMFX_NZ_THUNDER): pentatonic bird chirps, water drops, insect
     * tremolo, or a low thunder sweep, only while the toy is played */
    uint32_t cr_rnd;                     /* their own xorshift (never 0: seeded at apply) */
    uint32_t cr_wait;                    /* samples until the next event */
    uint32_t cr_ph, cr_len;              /* the event's phase and length, samples */
    uint32_t cr_f0, cr_phase;            /* the sweep's start increment, the oscillator's phase */
    int32_t cr_dinc;                     /* the sweep's per-sample increment step (signed) */
    uint32_t cr_pan, cr_inv, cr_inv2;    /* pan (0 left .. 32768 right), the envelope's ramps */
    uint32_t cr_a, cr_b;                 /* chirp: sweep length, gap; drop: attack; insect: tremolo increment */
    int32_t cr_amp;                    /* the event's level (Q15) */
    uint32_t cr_lp;                    /* the insect's tremolo phase */
    uint8_t cr_type;                     /* 0 none, 1 chirp, 2 drop, 3 insect, 4 thunder */
    int16_t gdef[PMFX_NG];               /* the globals' power-on defaults (pm_fx_init captures them) */
} pmfx;

static int16_t pmfx_tape_buf[PMFX_TAPE_LEN] __attribute__((section(".pool")));   /* the tape delay's line */

static const uint8_t PMFX_GID[PMFX_NG] = {G_DTIME, G_DFDBK, G_DCOLOR, G_RSIZE, G_RDAMP, G_CRATE, G_CDEPTH};

/* ------------------------------------------------------------- the stages --- */
/* one filter sample (Skiff's ins_filter, per channel): the input at half scale (its states stay within
 * +-150000 whatever the mix's peaks), LP = v2, HP = in - BP - LP with the BP level-matched by the damping
 * (k v1: at the cutoff as loud as the LP's flat part). Back to full scale at the output. */
static int32_t pmfx_svf(int32_t x, int32_t *z, uint32_t mode)
{
    int32_t in = clamp(x, -262143, 262143) >> 1, v3 = in - z[1], v1, v2;
    v1 = (pmfx.svfc.a1 * z[0] + pmfx.svfc.a2 * v3 + 4096) >> 13;
    v2 = z[1] + ((pmfx.svfc.a2 * z[0] + pmfx.svfc.a3 * v3 + 4096) >> 13);
    z[0] = clamp(2 * v1 - z[0], -150000, 150000);
    z[1] = clamp(2 * v2 - z[1], -150000, 150000);
    if (mode == PMFX_LP)
        return v2 << 1;
    return (in - ((pmfx.svf_k * v1) >> 12) - v2) << 1;
}

/* one phaser sample (Skiff's cho_mode PHASER branch): four first-order allpasses, w = x - a w1, y = a w + w1,
 * swept together by the LFO; the input at an eighth and the output back x8 (its headroom: the states within
 * +-65535 and |a| <= 31130 keep every product under 2^31). The feedback is its own last output. */
static int32_t pmfx_phaser(int32_t x, int32_t *s, int32_t *y)
{
    int32_t in = (x >> 3) + mulq15(*y, pmfx.ph_fb), k, w;
    for (k = 0; k < 4u; k++) {
        w = clamp(in - mulq15(s[k], pmfx.ph_a), -65535, 65535);
        in = mulq15(w, pmfx.ph_a) + s[k];
        s[k] = w;
    }
    *y = clamp(in, -16384, 16384);
    return *y << 3;
}

/* one crusher sample (Skiff's ins_shape IT_CRUSH + dist_crush): the bit reduction rounded to the nearest
 * step, the sample held for crush_hold samples (the old samplers' rate reduction), then two one-pole
 * low-passes to tame the aliasing. */
static int32_t pmfx_crush(int32_t x, int32_t *lp, int32_t *hold, uint32_t *cnt)
{
    x = clamp(x, -262143, 262143);
    if (!*cnt) {
        *hold = ((x + ((1 << pmfx.crush_sh) >> 1)) >> pmfx.crush_sh) << pmfx.crush_sh;
        *cnt = pmfx.crush_hm;                  /* hold - 1: the next capture is hold samples later */
    } else
        (*cnt)--;
    lp[0] += mulq15(*hold - lp[0], pmfx.crush_k);
    lp[1] += mulq15(lp[0] - lp[1], pmfx.crush_k);
    return lp[1];
}

/* one radio sample (MammothCheese/clavioline, GPL-3.0-only, firmware/src/clavioline.c: valve() and speaker()
 * verbatim with their coefficients, adapted to the mix's scale): the valve amplifier — mostly 2nd harmonic,
 * then a soft ceiling — into the loudspeaker and cabinet (three biquads: a ~100 Hz high-pass, +4 dB at
 * 2.2 kHz, a ~5.5 kHz low-pass). The mix runs near 18 bits and the valve at Q15, so the input is scaled down
 * and the output back up; the valve runs at a third of the level, as the Clavioline does (AMP_IN_Q15), with
 * its makeup after the speaker (AMP_OUT_Q8, 2.5x). */
static const int32_t PMFX_SPEAKER[3][5] = {
    {266694730, -533389460, 266694730, -533362391, 264981074},
    {285564932, -454993516, 192732974, -454993516, 209862450},
    {26109261, 52218523, 26109261, -253671680, 89673269},
};
static int32_t pmfx_radio(int32_t x, uint32_t ch)
{
    int32_t y = mulq15(clamp(x, -262143, 262143) >> 3, 10923);   /* the mix -> Q15, into the amplifier at a third */
    uint32_t k;
    y = y > 46000 ? 46000 : y < -46000 ? -46000 : y;             /* (32-bit products below) */
    y += (((y * y) >> 15) * 52000) >> 15;                        /* VALVE_D_Q15 */
    {
        int32_t u = y > 32767 ? 32767 : y < -32767 ? -32767 : y;
        y = u + (u >> 1) - ((((u * u) >> 15) * u) >> 16);       /* the soft ceiling: 1.5u - 0.5u^3 */
    }
    y = clamp(y, -32768, 32767) * 256;                           /* Q15 -> Q23, as speaker() */
    for (k = 0; k < 3u; k++) {
        const int32_t *cf = PMFX_SPEAKER[k];
        int64_t acc = (int64_t)cf[0] * y + (int64_t)cf[1] * pmfx.rx1[ch][k] + (int64_t)cf[2] * pmfx.rx2[ch][k]
                    - (int64_t)cf[3] * pmfx.ry1[ch][k] - (int64_t)cf[4] * pmfx.ry2[ch][k];
        int64_t v = (acc + (1LL << 27)) >> 28;
        int32_t yo = v > 2147483647 ? 2147483647 : v < -2147483647 ? -2147483647 : (int32_t)v;
        pmfx.rx2[ch][k] = pmfx.rx1[ch][k]; pmfx.rx1[ch][k] = y;
        pmfx.ry2[ch][k] = pmfx.ry1[ch][k]; pmfx.ry1[ch][k] = yo;
        y = yo;
    }
    return clamp(((y >> 8) * 640 >> 8) << 3, -262143, 262143);   /* Q15, x2.5 (AMP_OUT_Q8), back to the mix's scale */
}

/* the tape delay (PMFX_Tape), after X0X's fxbus.c TAPE (charlesvestal/fm1-x0x, GPL-3.0-only), fixed-point:
 * the stereo mix summed to mono into the line, the echo added back to both sides. The read position walks
 * with wow (0.5 Hz) and flutter (6.1 Hz), linearly interpolated between the line's samples; the feedback
 * loop runs through a one-pole LP (darker each pass), softclip saturation (the tape compresses the peaks)
 * and a 30 Hz DC block (no latch-up past unity). The feedback follows the bed's activity gate (bed_g): when
 * the toy falls silent, the echoes fade out with it (the toy sleeps). Takes the mono sum at the mix's scale
 * (Q18), returns the echo at the mix's scale. The line holds Q15 (int16); the loop's states are Q15. */
static int32_t pmfx_tape(int32_t mono)
{
    int32_t in_q15 = clamp(mono, -262143, 262143) >> 3;   /* the mix (Q18) -> Q15 */
    int32_t dcur = PMFX_TAPE_LEN - 2048;               /* the nominal delay, samples */
    uint32_t wp = pmfx.tape_wow_ph + PMFX_TAPE_WOW;
    uint32_t fp = pmfx.tape_flut_ph + PMFX_TAPE_FLUT;
    /* the modulated delay in Q16 samples (the LFOs are Q15, the depths in samples; Q15 * samples << 1 = Q16) */
    int32_t dmod16 = ((int32_t)dcur << 16)
                   + ((osc_sine(wp) * (PMFX_TAPE_WOW_A / 4)) << 1)
                   + ((osc_sine(fp) * (PMFX_TAPE_FLUT_A / 4)) << 1);
    int32_t rp16 = ((int32_t)pmfx.tape_w << 16) - dmod16;
    int32_t i0, i1, fr, y, s, fb;
    int32_t fdbk = mulq15(PMFX_TAPE_FDBK, pmfx.bed_g > 0 ? pmfx.bed_g : 0);   /* the echoes fade with the bed */
    pmfx.tape_wow_ph = wp;
    pmfx.tape_flut_ph = fp;
    while (rp16 < 0) rp16 += (int32_t)PMFX_TAPE_LEN << 16;
    while (rp16 >= ((int32_t)PMFX_TAPE_LEN << 16)) rp16 -= (int32_t)PMFX_TAPE_LEN << 16;
    i0 = rp16 >> 16;
    fr = rp16 & 0xFFFF;
    i1 = i0 + 1 >= (int32_t)PMFX_TAPE_LEN ? 0 : i0 + 1;
    y = (int32_t)pmfx_tape_buf[i0] + (((int32_t)pmfx_tape_buf[i1] - (int32_t)pmfx_tape_buf[i0]) * fr >> 16);
    /* the feedback: LP -> saturation -> DC block -> write (all Q15) */
    pmfx.tape_lp += ((mulq15(y, fdbk) - pmfx.tape_lp) * PMFX_TAPE_TONE) >> 15;
    s = softclip(pmfx.tape_lp);                          /* Q15 -> Q15 */
    pmfx.tape_hp += ((s - pmfx.tape_hp) * PMFX_TAPE_HP_K) >> 15;
    s -= pmfx.tape_hp;
    fb = clamp(in_q15 + s, -32768, 32767);              /* the input + the fed-back echo (both Q15) */
    pmfx_tape_buf[pmfx.tape_w] = (int16_t)fb;
    if (++pmfx.tape_w >= PMFX_TAPE_LEN) pmfx.tape_w = 0;
    return mulq15(y, pmfx.bed_g > 0 ? pmfx.bed_g : 0) << 3;   /* the echo also fades with the bed; Q15 -> Q18 */
}

/* the glue compressor (PMFX_Pump), after X0X's master.c compressor (charlesvestal/fm1-x0x, GPL-3.0-only),
 * fixed-point: a feed-forward peak follower on the stereo mix, gain reduction above the threshold, fast
 * attack (~5 ms) and a slower release (~120 ms). Called once per block with the block's peak (Q15); the
 * per-sample gain glide happens in the insert loop. Fixed: threshold -12 dBFS, ratio ~4:1. */
#define PMFX_PUMP_THRESH 8192                            /* -12 dBFS Q15 */
#define PMFX_PUMP_ATK 147                                 /* attack: ~5 ms (Q15 coefficient) */
#define PMFX_PUMP_REL 6                                   /* release: ~120 ms (Q15 coefficient) */
static void pmfx_pump(int32_t peak)
{
    int32_t target = 32767;
    pmfx.pump_env += ((peak - pmfx.pump_env) * (peak > pmfx.pump_env ? PMFX_PUMP_ATK : PMFX_PUMP_REL)) >> 15;
    if (pmfx.pump_env > PMFX_PUMP_THRESH) {
        int32_t over = pmfx.pump_env - PMFX_PUMP_THRESH;
        target = 32767 - ((over * 3) >> 2);             /* ~4:1 above the threshold */
        if (target < 8192) target = 8192;                /* max ~12 dB reduction */
    }
    pmfx.pump_target = target;
}

/* one noise-bed sample, per channel: xorshift32 white noise through the world's shape — RAIN: two moving
 * averages (each (x + x')/2, a zero at Nyquist — a one-pole LP alone only *shelves* up there, which left the
 * noise hissing over everything) into two one-pole LPs (~4.7 kHz) and an HP tracker (~800 Hz): a patter
 * sitting in 1..6 kHz, lifted x1.5 (the averages and poles cost amplitude); RUMBLE: two cascaded LPs
 * (~120 Hz), lifted x2 (the second pole barely attenuates the first one's already-low output, so the rumble
 * needs no big lift — just enough to feel the thunder). Returned at the world's level; the caller adds it to the
 * signal before the filtering stages, so a world's filter shapes the bed too (STORM's low-pass muffles its
 * own rain). */
static int32_t pmfx_noise(uint32_t ch)
{
    uint32_t s = pmfx.nz[ch];
    int32_t n, out = 0;
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    pmfx.nz[ch] = s;
    n = (int32_t)(s >> 16) - 32768;                     /* white, Q15-ish */
    if (pmfx.noise_mode & PMFX_NZ_RAIN) {
        int32_t m1, m, v;
        m1 = (n + pmfx.nlp[ch][0]) >> 1;                /* the first moving average */
        pmfx.nlp[ch][0] = n;
        m = (m1 + pmfx.nlp[ch][1]) >> 1;                /* the second, on the first one's output */
        pmfx.nlp[ch][1] = m1;
        pmfx.nlp[ch][2] += mulq15(m - pmfx.nlp[ch][2], PMFX_RAIN_LP_K);
        pmfx.nlp[ch][3] += mulq15(pmfx.nlp[ch][2] - pmfx.nlp[ch][3], PMFX_RAIN_LP_K);
        pmfx.nlp[ch][4] += mulq15(pmfx.nlp[ch][3] - pmfx.nlp[ch][4], PMFX_RAIN_HP_K);
        v = pmfx.nlp[ch][3] - pmfx.nlp[ch][4];
        out += v + (v >> 1);                            /* x1.5: the patter's level back */
    }
    if (pmfx.noise_mode & PMFX_NZ_RUMBLE) {
        pmfx.nrum[ch][0] += mulq15(n - pmfx.nrum[ch][0], PMFX_RUM_K);
        pmfx.nrum[ch][1] += mulq15(pmfx.nrum[ch][0] - pmfx.nrum[ch][1], PMFX_RUM_K);
        out += pmfx.nrum[ch][1] * 2;                /* x2: the second pole barely attenuates the first
                                                            * one's already-low output, so the rumble needs
                                                            * no big lift — just enough to feel the thunder */
    }
    return mulq15(out, pmfx.noise_q15);
}

/* the critters' random: xorshift32 on their own state */
static uint32_t pmfx_cr_rnd(void)
{
    uint32_t s = pmfx.cr_rnd;
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    pmfx.cr_rnd = s;
    return s;
}

/* the critters' notes: C major pentatonic, C4 .. A6 — every chirp, drop and insect lands on a note of the
 * same scale, so the background is music, not noise (the owner's call: the noise beds hissed) */
static const uint16_t PMFX_PENT[15] = {262, 294, 330, 392, 440, 523, 587, 659, 784, 880,
                                       1047, 1175, 1319, 1568, 1760};

/* start a critter event: a bird's two-sweep chirp, a water drop's plink, an insect's tremolo, or (in
 * PMFX_NZ_THUNDER worlds) a low sine-sweep thunder */
static void pmfx_critter_start(void)
{
    uint32_t r = pmfx_cr_rnd(), kind = r % 100u;
    int thunder = (pmfx.noise_mode & PMFX_NZ_THUNDER) != 0,
        critter = (pmfx.noise_mode & PMFX_NZ_CRITTER) != 0;
    pmfx.cr_ph = 0;
    pmfx.cr_phase = 0;
    pmfx.cr_pan = (r >> 9) & 32767u;
    if (thunder && (!critter || kind >= 75u)) {             /* thunder: a low sine sweeping 160 -> 70 Hz */
        uint32_t L = PMFX_MS(2000u + (r >> 16) % 1500u);   /* over 2 .. 3.5 s (high enough for the */
        pmfx.cr_type = 4;                                   /* pocket speaker to reproduce it) */
        pmfx.cr_len = L;
        pmfx.cr_b = PMFX_MS(300u + (r >> 8) % 400u);        /* the slow attack */
        pmfx.cr_f0 = 160u * PMFX_HZ;
        pmfx.cr_dinc = ((int32_t)(70u * PMFX_HZ) - (int32_t)pmfx.cr_f0) / (int32_t)L;
        pmfx.cr_inv = 32768u / pmfx.cr_b;                   /* the attack's ramp */
        pmfx.cr_inv2 = 32768u / (L - pmfx.cr_b);            /* the long decay's ramp */
        pmfx.cr_amp = 16000 + (int32_t)((r >> 4) % 8000u);  /* low frequencies need the level to be felt */
        pmfx.cr_pan = 12000u + (r >> 9) % 8000u;           /* near centre: thunder is all around */
    } else if (kind < 50u) {                                /* a bird: two sweeps with a gap between */
        uint32_t i0 = 5u + (r >> 16) % 8u,                  /* a pentatonic note, 523 .. 1319 Hz */
                 up = (r >> 24) & 1u,
                 i1 = up ? i0 + 1u + (r >> 20) % 3u : i0 - 1u - (r >> 20) % 3u,
                 L = PMFX_MS(50u + (r >> 8) % 31u);
        uint32_t f0 = PMFX_PENT[i0], f1 = PMFX_PENT[i1 > 14u ? 14u : i1];
        pmfx.cr_type = 1;
        pmfx.cr_a = L;                                      /* a sweep's length */
        pmfx.cr_b = PMFX_MS(30u + (r >> 20) % 31u);         /* the gap */
        pmfx.cr_len = 2u * L + pmfx.cr_b;
        pmfx.cr_f0 = f0 * PMFX_HZ;                          /* the sweep glides to the next scale note */
        pmfx.cr_dinc = ((int32_t)(f1 * PMFX_HZ) - (int32_t)pmfx.cr_f0) / (int32_t)L;
        pmfx.cr_inv = 32768u / (L / 2u);                    /* the triangle envelope's ramp */
        pmfx.cr_amp = 900 + (int32_t)((r >> 4) % 700u);
    } else if (kind < 75u) {                                /* a water drop: a fast down-sweep plink */
        uint32_t i0 = 2u + (r >> 16) % 8u,                  /* a pentatonic note, 330 .. 880 Hz */
                 L = PMFX_MS(40u + (r >> 8) % 31u);
        uint32_t f0 = PMFX_PENT[i0], f1 = PMFX_PENT[i0 > 3u ? i0 - 3u : 0u];   /* three scale steps down */
        pmfx.cr_type = 2;
        pmfx.cr_len = L;
        pmfx.cr_b = PMFX_MS(2u);                            /* the attack */
        pmfx.cr_f0 = f0 * PMFX_HZ;
        pmfx.cr_dinc = ((int32_t)(f1 * PMFX_HZ) - (int32_t)pmfx.cr_f0) / (int32_t)L;
        pmfx.cr_inv = 32768u / pmfx.cr_b;                   /* the attack's ramp */
        pmfx.cr_inv2 = 32768u / (L - pmfx.cr_b);            /* the decay's ramp */
        pmfx.cr_amp = 1200 + (int32_t)((r >> 4) % 800u);
    } else {                                                /* an insect: a soft pentatonic sine with a */
        uint32_t L = PMFX_MS(400u + (r >> 16) % 800u);      /* gentle tremolo, not a noise shimmer */
        pmfx.cr_type = 3;
        pmfx.cr_len = L;
        pmfx.cr_f0 = PMFX_PENT[5u + (r >> 8) % 4u] * PMFX_HZ;   /* 523 .. 784 Hz */
        pmfx.cr_a = (5u + (r >> 20) % 5u) * PMFX_HZ;        /* the tremolo, 5 .. 9 Hz */
        pmfx.cr_inv = 32768u / (L / 2u);                    /* the swell's ramp */
        pmfx.cr_amp = 1500 + (int32_t)((r >> 4) % 1000u);
    }
}

/* one critter sample (mono): advances the event; 0 when none is in flight */
static int32_t pmfx_critter(void)
{
    uint32_t pos = pmfx.cr_ph;
    int32_t env, inc, v = 0;
    if (!pmfx.cr_type)
        return 0;
    if (++pmfx.cr_ph > pmfx.cr_len) {                       /* the event ends; the next in 0.7 .. 3.5 s */
        uint32_t ended = pmfx.cr_type;
        pmfx.cr_type = 0;
        pmfx.cr_wait = ended == 4u ? PMFX_MS(4000u + pmfx_cr_rnd() % 6000u)   /* thunder is rarer */
                                   : PMFX_MS(1500u + pmfx_cr_rnd() % 3500u);  /* the next in 1.5 .. 5 s */
        return 0;
    }
    switch (pmfx.cr_type) {
    case 1: {                                               /* the bird: two sweeps with a gap */
        uint32_t L = pmfx.cr_a, sp;
        if (pos < L)
            sp = pos;                                       /* the first sweep */
        else if (pos < L + pmfx.cr_b)
            return 0;                                       /* the gap */
        else
            sp = pos - L - pmfx.cr_b;                       /* the answer sweep */
        env = sp < L / 2u ? (int32_t)(sp * pmfx.cr_inv) : (int32_t)((L - sp) * pmfx.cr_inv);
        inc = (int32_t)pmfx.cr_f0 + pmfx.cr_dinc * (int32_t)sp;
        if (pos >= L + pmfx.cr_b)                           /* the answer sweeps back */
            inc = (int32_t)pmfx.cr_f0 + pmfx.cr_dinc * (int32_t)L - pmfx.cr_dinc * (int32_t)sp;
        pmfx.cr_phase += (uint32_t)inc;
        v = mulq15(osc_sine(pmfx.cr_phase), mulq15(env, pmfx.cr_amp));
        break; }
    case 2:                                                 /* the drop */
        env = pos < pmfx.cr_b ? (int32_t)(pos * pmfx.cr_inv)
                              : (int32_t)((pmfx.cr_len - pos) * pmfx.cr_inv2);
        inc = (int32_t)pmfx.cr_f0 + pmfx.cr_dinc * (int32_t)pos;
        pmfx.cr_phase += (uint32_t)inc;
        v = mulq15(osc_sine(pmfx.cr_phase), mulq15(env, pmfx.cr_amp));
        break;
    case 3: {                                               /* the insect: a pentatonic sine, tremolo'd */
        int32_t gate;
        pmfx.cr_phase += pmfx.cr_f0;
        pmfx.cr_lp += pmfx.cr_a;                            /* the tremolo's phase */
        gate = (pmfx.cr_lp & 0x80000000u) ? 32768 : 20000;  /* a gentle gate, not a hard chop */
        env = pos < pmfx.cr_len / 2u ? (int32_t)(pos * pmfx.cr_inv)
                                     : (int32_t)((pmfx.cr_len - pos) * pmfx.cr_inv);
        v = mulq15(mulq15(osc_sine(pmfx.cr_phase), gate), mulq15(env, pmfx.cr_amp));
        break; }
    default: {                                              /* the thunder: a low sine sweeping down */
        env = pos < pmfx.cr_b ? (int32_t)(pos * pmfx.cr_inv)
                              : (int32_t)((pmfx.cr_len - pos) * pmfx.cr_inv2);
        inc = (int32_t)pmfx.cr_f0 + pmfx.cr_dinc * (int32_t)pos;
        pmfx.cr_phase += (uint32_t)inc;
        v = mulq15(osc_sine(pmfx.cr_phase), mulq15(env, pmfx.cr_amp));
        break; }
    }
    return v;
}

/* ---------------------------------------------------- the world's takeover --- */
/* the new world's row -> the coefficients and the globals, at silence (the ISR) or at power-on (pm_fx_init) */
static void pm_fx_apply(void)
{
    const pm_fx_cfg_t *c = &PM_FX_CFG[pmfx.world % PM_NWORLD];
    uint32_t i;
    pmfx.svf_k = 8192 - c->svf_reso * 7600 / 127;                 /* the damping, Q12 (tsvf_coef's law) */
    pmfx.ph_fb = c->ph_fb * 240;                                  /* Q15, as Skiff's G_CFDBK * 240 */
    pmfx.crush_sh = c->crush_sh;
    pmfx.crush_hm = c->crush_hold ? c->crush_hold - 1u : 0u;   /* (unused without the crush stage) */
    pmfx.crush_k = 2000 + c->crush_lp * 240;                      /* Q15: 0 ~ 430 Hz .. 127 ~ open */
    pmfx.lfo_inc = LFO_INC[c->lfo_rate & 127] / CTL;              /* per sample, as fx.c's chorus */
    pmfx.noise_mode = c->noise_mode;
    pmfx.noise_q15 = c->noise_level * 258;
    pmfx.nz[0] = 0x12345678u;                                     /* xorshift must not start at 0 */
    pmfx.nz[1] = 0x9ABCDEF0u;
    for (i = 0; i < PMFX_NG; i++)                                 /* the buses' own parameters */
        song.g[PMFX_GID[i]] = c->g[i] == PMFX_GDEF ? pmfx.gdef[i] : (int16_t)c->g[i];
    memset(pmfx.z, 0, sizeof pmfx.z);
    memset(pmfx.phs, 0, sizeof pmfx.phs);
    memset(pmfx.phy, 0, sizeof pmfx.phy);
    memset(pmfx.clp, 0, sizeof pmfx.clp);
    memset(pmfx.chold, 0, sizeof pmfx.chold);
    memset(pmfx.ccnt, 0, sizeof pmfx.ccnt);
    memset(pmfx.rx1, 0, sizeof pmfx.rx1);
    memset(pmfx.rx2, 0, sizeof pmfx.rx2);
    memset(pmfx.ry1, 0, sizeof pmfx.ry1);
    memset(pmfx.ry2, 0, sizeof pmfx.ry2);
    memset(pmfx.nlp, 0, sizeof pmfx.nlp);
    memset(pmfx.nrum, 0, sizeof pmfx.nrum);
    pmfx.bed_idle = PMFX_BED_HOLD;               /* a new world's bed starts off (the swap happens at w = 0,
                                                  * so this is click-free); playing sound restarts the hold
                                                  * within one block, and the gain glides back in ~3 ms */
    pmfx.bed_g = 0;
    pmfx.cr_type = 0;                            /* the critters start fresh, the first soon after playing */
    pmfx.cr_wait = PMFX_MS(400u);
    pmfx.cr_rnd = 0x2545F491u;                   /* xorshift must not start at 0 */
    pmfx.tape_w = 0;                             /* the tape delay starts fresh */
    pmfx.tape_lp = 0;
    pmfx.tape_hp = 0;
    pmfx.tape_wow_ph = 0;
    pmfx.tape_flut_ph = 0;
    memset(pmfx_tape_buf, 0, sizeof pmfx_tape_buf);
    pmfx.pump_env = 0;                           /* the compressor starts at unity */
    pmfx.pump_gain = 32767;
    pmfx.pump_target = 32767;
}

/* at rest (GR!MM's "off costs nothing" — hall.c's hall_idle / tape.c's tape_idle pattern, adapted to a master
 * insert): a silent block, no critter in flight, the bed and the wet share settled, no world posted, and
 * every stage's state zero. All four stages output their input unchanged then (the input is digital silence,
 * so each output is zero), and the mix passes through bit-identical — the per-sample loop is skipped. */
static int pmfx_at_rest(int32_t pk)
{
    uint32_t ch, k;
    if (pk || pmfx.cr_type || pmfx.bed_g || pmfx.w != pmfx.w_target || pmfx.pending)
        return 0;
    for (ch = 0; ch < 2u; ch++) {
        if (pmfx.z[ch][0] || pmfx.z[ch][1] || pmfx.phy[ch] || pmfx.chold[ch] || pmfx.ccnt[ch])
            return 0;
        for (k = 0; k < 4u; k++)
            if (pmfx.phs[ch][k])
                return 0;
        for (k = 0; k < 2u; k++)
            if (pmfx.clp[ch][k])
                return 0;
        for (k = 0; k < 3u; k++)
            if (pmfx.rx1[ch][k] || pmfx.rx2[ch][k] || pmfx.ry1[ch][k] || pmfx.ry2[ch][k])
                return 0;
    }
    if (pmfx.tape_lp || pmfx.tape_hp || pmfx.pump_env > 16 || pmfx.pump_gain != 32767 || pmfx.pump_target != 32767)
        return 0;
    return 1;
}

/* the insert on the summed block, in place (mix_l / mix_r hold dry+wet at the master level, as fx.c's own
 * loop and perf_master put them). The wet share glides; a posted world swaps at silence. */
static void pm_fx_process(uint32_t n)
{
    const pm_fx_cfg_t *c = &PM_FX_CFG[pmfx.world % PM_NWORLD];
    uint32_t i;
    int32_t ch;
    if (pmfx.pending) {
        if (pmfx.w > 0)
            pmfx.w_target = 0;                    /* fade the old world out first */
        else {                                    /* silent: the new world takes over */
            pmfx.world = pmfx.pending - 1u;
            pmfx.pending = 0;
            pm_fx_apply();
            c = &PM_FX_CFG[pmfx.world % PM_NWORLD];
            pmfx.w_target = c->wet * 258;
        }
    }
    if (c->insert & PMFX_SVF) {                   /* the coefficients once a block (control rate) */
        int32_t cut = (int32_t)c->svf_cut << 8;
        if (c->svf_wob)
            cut += (osc_sine(pmfx.lfo) * ((int32_t)c->svf_wob << 8)) >> 15;
        tsvf_coef_k(&pmfx.svfc, cut, pmfx.svf_k);
    }
    if (c->insert & PMFX_Phaser) {
        int32_t lfo = (osc_sine(pmfx.lfo) + 32768) >> 1;      /* 0 .. 32767 */
        pmfx.ph_a = -31130 + mulq15(lfo, 3000 + c->ph_depth * 205);   /* -0.95 .. up (Q15), as Skiff */
    }
    /* the noise bed only while the toy is being played: this block's peak (mix_l / mix_r hold the sum at the
     * master level) restarts the hold; silence for PMFX_BED_HOLD samples fades the bed out */
    {
        int32_t pk = 0, a;
        for (i = 0; i < n; i++) {
            a = mix_l[i] < 0 ? -mix_l[i] : mix_l[i];
            if (a > pk) pk = a;
            a = mix_r[i] < 0 ? -mix_r[i] : mix_r[i];
            if (a > pk) pk = a;
        }
        if (pk > PMFX_BED_PEAK)
            pmfx.bed_idle = 0;
        else if (pmfx.bed_idle < PMFX_BED_HOLD + n)
            pmfx.bed_idle += n;
        if (pmfx_at_rest(pk))
            return;                              /* silent and settled: the mix passes through untouched */
    }
    /* the critters: an event every few seconds, but only while the toy is being played */
    if ((c->insert & PMFX_Noise) && (pmfx.noise_mode & (PMFX_NZ_CRITTER | PMFX_NZ_THUNDER)) && !pmfx.cr_type) {
        if (pmfx.cr_wait > n)
            pmfx.cr_wait -= n;
        else if (pmfx.bed_g > 16384)
            pmfx_critter_start();
        else
            pmfx.cr_wait = PMFX_CR_RETRY;
    }
    /* the compressor's block-level envelope (once per block, before the per-sample loop) */
    if (c->insert & PMFX_Pump) {
        int32_t pk = 0, a;
        for (i = 0; i < n; i++) {
            a = mix_l[i] < 0 ? -mix_l[i] : mix_l[i];
            if (a > pk) pk = a;
            a = mix_r[i] < 0 ? -mix_r[i] : mix_r[i];
            if (a > pk) pk = a;
        }
        pmfx_pump(pk >> 3);                           /* the mix (Q18) -> Q15 */
    }
    for (i = 0; i < n; i++) {
        int32_t bt, cm = 0, cl = 0, cr = 0, tape_echo = 0;
        pmfx.w += clamp(pmfx.w_target - pmfx.w, -PMFX_SLOPE, PMFX_SLOPE);
        if (c->insert & PMFX_Pump)
            pmfx.pump_gain += clamp(pmfx.pump_target - pmfx.pump_gain, -PMFX_SLOPE, PMFX_SLOPE);
        bt = pmfx.bed_idle < PMFX_BED_HOLD ? 32768 : 0;  /* the bed follows the playing, not the world's fade */
        pmfx.bed_g += clamp(bt - pmfx.bed_g, -PMFX_SLOPE, PMFX_SLOPE);
        pmfx.lfo += pmfx.lfo_inc;
        if (pmfx.cr_type) {                           /* the critters fade with the activity gate, panned;
                                                          * thunder, once started, rolls on to its own end
                                                          * (real thunder does not stop when you stop) */
            int32_t cg = pmfx.cr_type == 4u ? 32768 : pmfx.bed_g;
            cm = mulq15(pmfx_critter(), cg);
            if (cm) {
                cl = mulq15(cm, 32768 - (int32_t)pmfx.cr_pan);
                cr = mulq15(cm, (int32_t)pmfx.cr_pan);
            }
        }
        if (c->insert & PMFX_Tape) {                  /* the tape: the mono sum in, the echo to both sides */
            tape_echo = pmfx_tape((mix_l[i] + mix_r[i]) >> 1);
        }
        for (ch = 0; ch < 2; ch++) {
            int32_t *b = ch ? mix_r : mix_l;
            int32_t dry = b[i], x = dry;
            if ((c->insert & PMFX_Noise) && (pmfx.bed_g || bt))
                x += mulq15(pmfx_noise((uint32_t)ch), pmfx.bed_g);   /* the bed joins before the filters */
            x += ch ? cr : cl;
            if (c->insert & PMFX_Crush)
                x = pmfx_crush(x, pmfx.clp[ch], &pmfx.chold[ch], &pmfx.ccnt[ch]);
            if (c->insert & PMFX_SVF)
                x = pmfx_svf(x, pmfx.z[ch], c->svf_mode);
            if (c->insert & PMFX_Phaser)
                x = pmfx_phaser(x, pmfx.phs[ch], &pmfx.phy[ch]);
            if (c->insert & PMFX_Radio)
                x = pmfx_radio(x, (uint32_t)ch);
            if (c->insert & PMFX_Tape)
                x += tape_echo;
            if (c->insert & PMFX_Pump)
                x = (mulq15(clamp(x, -262143, 262143) >> 3, pmfx.pump_gain)) << 3;
            b[i] = dry + mulq15(x - dry, pmfx.w);
        }
    }
}

/* ------------------------------------------------- the fx.c hook (mix_block) --- */
/* 1: the insert runs (or is fading / about to): fx.c calls pm_fx_master instead of its own final loop.
 * 0: nothing to do (NIGHT, faded out): fx.c's own loop runs, bit-identical. */
static int pm_fx_active(void)
{
    return pmfx.w != 0 || pmfx.w_target != 0 || pmfx.pending != 0;
}

/* fx.c's final loop with the insert between the sum and master_out (perf_master's pattern: the sum into
 * mix_l / mix_r at the master level, the effect in place, then master_out per sample) */
static void pm_fx_master(int32_t *out, uint32_t n, int32_t mg)
{
    uint32_t i;
    for (i = 0; i < n; i++) {
        mix_l[i] = (((mix_l[i] + wet[i]) >> 2) * mg) >> 10;
        mix_r[i] = (((mix_r[i] + wet[i]) >> 2) * mg) >> 10;
    }
    pm_fx_process(n);
    for (i = 0; i < n; i++) {
        int32_t l = mix_l[i], r = mix_r[i];
        master_out(&l, &r);
        out[2u * i] = l;
        out[2u * i + 1u] = r;
    }
}

/* ------------------------------------------------------------ the UI side --- */
/* power-on, after pm_sound_init (song.g holds the defaults): capture them, start in the first world with no
 * fade. IRQ off, as pm_sound_init / pm_out_init do. */
static void pm_fx_init(uint32_t world)
{
    uint32_t i;
    fm1_irq_off();
    memset(&pmfx, 0, sizeof pmfx);
    for (i = 0; i < PMFX_NG; i++)
        pmfx.gdef[i] = song.g[PMFX_GID[i]];   /* the defaults pm_sound_init just loaded */
    pmfx.world = world % PM_NWORLD;
    pm_fx_apply();
    pmfx.w = pmfx.w_target = PM_FX_CFG[pmfx.world].wet * 258;
    fm1_irq_on();
}

/* a new world (pm_ui_frame, main loop): post it; the ISR fades, swaps and applies at the next silence.
 * The sends follow through pm_sound_apply (it takes the world too). */
static void pm_fx_set_world(uint32_t world)
{
    world %= PM_NWORLD;
    if (world == pmfx.world && !pmfx.pending)
        return;
    pmfx.pending = (uint8_t)world + 1u;
}

/* the part's send offsets for a world (pm_sound_apply adds them to its own pet / SPACE base) */
static void pm_fx_sends(uint32_t world, int32_t *rev, int32_t *dly, int32_t *chor, int32_t *dist)
{
    const pm_fx_cfg_t *c = &PM_FX_CFG[world % PM_NWORLD];
    *rev = c->rev_off;
    *dly = c->dly_off;
    *chor = c->chor_off;
    *dist = c->dist_off;
}
