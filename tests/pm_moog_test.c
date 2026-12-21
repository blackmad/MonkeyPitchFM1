/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* The LADDER engine on a host (firmware/src/eng_moog.c, a credited FMini-1 port): the ladder stays
 * bounded at every knob extreme, is exactly silent with a silent mixer and no emphasis, sings a sine
 * with the mixer silent and the emphasis full (FMini-1's own host test's core claim), and its singing
 * pitch tracks the keyboard 1 V/oct. tests/run_pm_tests.sh builds and runs it. */
#include <stdio.h>
#include <string.h>
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wunused-variable"
#pragma GCC diagnostic ignored "-Wunused-const-variable"
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wpedantic"
#define __attribute__(x)              /* core.h's .noinit section: the JieLi target's, not the host's (cr_va_test.c) */
#include "felucca_tables.h"          /* build/gen: CTL, ENV_EXP, ENV_LIN, pitch_inc, the oscillator tables */
#include "../firmware/src/core.h"
#include "../firmware/src/dsp.c"
#include "../firmware/src/eng_moog.c"

static int fails, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; printf("  FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static track_t *T = &trk[0];
static voice_t *V = &trk[0].v[0];

/* one CTL-sample block: the engine's per-part work, then the voice's render (as voice.c's track_render
 * drives them); out accumulates. m is the vmod the host would build (amp full, no LFO, no bend) */
static int32_t render_block(int32_t *out, uint32_t note16)
{
    vmod_t m;
    uint32_t i;
    int32_t peak = 0;
    moog_block(T);
    memset(&m, 0, sizeof m);
    m.pitch16 = (int32_t)note16;
    m.amp0 = m.amp1 = 32767;
    V->pitch_cur = V->pitch16 = (int32_t)note16;
    moog_render(T, V, out, CTL, &m);
    for (i = 0; i < CTL; i++) {
        int32_t a = out[i] < 0 ? -out[i] : out[i];
        if (a > peak)
            peak = a;
    }
    return peak;
}

/* render nb blocks from silence (a fresh voice, gate down after hold blocks); returns the peak and
 * fills crossings with the zero-crossing count of the last window samples */
static int32_t run(int nb, int hold, uint32_t note16, int32_t *peak, uint32_t *crossings, uint32_t window)
{
    int32_t out[CTL], pk = 0, prev = 0;
    uint32_t b, i, cross = 0, total = 0;
    memset(V, 0, sizeof *V);
    V->active = V->gate = 1;
    moog_note_on(T, V);
    for (b = 0; b < (uint32_t)nb; b++) {
        if (b == (uint32_t)hold)
            V->gate = 0;
        memset(out, 0, sizeof out);
        pk = render_block(out, note16);
        if (pk > *peak)
            *peak = pk;
        if (b >= (uint32_t)nb - window / CTL) {          /* the last window: count zero crossings */
            for (i = 0; i < CTL; i++) {
                if ((out[i] < 0) != (prev < 0) && out[i] != 0)
                    cross++;
                prev = out[i];
                total++;
            }
        }
    }
    if (crossings)
        *crossings = cross;
    (void)total;
    V->active = 0;
    return pk;
}

static void preset_pe(int k, int32_t cut, int32_t emph)
{
    uint32_t i;
    moog_load_patch(0, (uint32_t)k);
    for (i = 0; i < 8u; i++)
        T->p[P_E0 + i] = PM_MOOG_PRESETS[k].e[i];
    T->p[P_E0] = (int16_t)cut;
    T->p[P_E1] = (int16_t)emph;
    T->lfo_val = T->lfo_fade = T->mw = 0;
    /* the knobs snap: one block with no voice sounding */
    V->active = 0;
    moog_block(T);
}

int main(void)
{
    int32_t peak;
    uint32_t cross;
    int k;
    printf("ladder: bounded at every extreme, silent when silent, sings, tracks 1 V/oct\n");
    memset(trk, 0, sizeof trk);
    /* every preset at both knob extremes: bounded output, and the silent mixer is exactly silent */
    for (k = 0; k < (int)PM_MOOG_N; k++) {
        int e;
        for (e = 0; e < 2; e++) {
            uint32_t i;
            preset_pe(k, e ? 127 : 0, e ? 127 : 0);
            for (i = 0; i < 8u; i++)
                T->p[P_E0 + i] = e ? 127 : 0;
            T->p[P_E7] = e ? 127 : 0;
            peak = 0;
            run(120, 100, 60u * 16u, &peak, 0, 0);
            CHECK(peak < (1 << 22), "preset %d extreme %d: peak %d unbounded", k, e, peak);
        }
    }
    /* a silent mixer (every level 0, no oscillator switch) with no emphasis: exactly silent */
    {
        uint8_t silent[FG_SIZE];
        uint32_t i;
        int32_t out[CTL];
        memset(silent, 0, sizeof silent);
        silent[FG_TUNE] = 64;
        memcpy(moog_patch[0], silent, FG_SIZE);
        preset_pe(0, 64, 0);
        memcpy(moog_patch[0], silent, FG_SIZE);          /* preset_pe reloaded the row: re-apply */
        T->p[P_E1] = 0;
        V->active = 0;
        moog_block(T);
        memset(V, 0, sizeof *V);
        V->active = V->gate = 1;
        moog_note_on(T, V);
        peak = 0;
        for (i = 0; i < 60u; i++) {
            int32_t b[CTL], j;
            memset(b, 0, sizeof b);
            moog_block(T);
            {
                vmod_t m;
                memset(&m, 0, sizeof m);
                m.pitch16 = 60 * 16;
                m.amp0 = m.amp1 = 32767;
                V->pitch_cur = V->pitch16 = 60 * 16;
                moog_render(T, V, b, CTL, &m);
            }
            for (j = 0; j < CTL; j++) {
                int32_t a = b[j] < 0 ? -b[j] : b[j];
                if (a > peak)
                    peak = a;
            }
            (void)out;
        }
        CHECK(peak == 0, "silent mixer, no emphasis: peak %d, not 0", peak);
        V->active = 0;
    }
    /* the mixer silent and the emphasis full: the ladder sings (FMini-1's host test's core claim) */
    preset_pe(0, 64, 127);
    memset(moog_patch[0], 0, FG_SIZE);                    /* every level 0, every switch off */
    moog_patch[0][FG_TUNE] = 64;
    T->p[P_E1] = 127;
    V->active = 0;
    moog_block(T);
    peak = 0;
    run(240, 240, 60u * 16u, &peak, &cross, 2048);
    CHECK(peak > 1000, "silent mixer, emphasis 127: peak %d, the ladder did not sing", peak);
    CHECK(peak < (1 << 22), "singing: peak %d unbounded", peak);
    CHECK(cross > 20u, "singing: %u zero crossings in the last 2048 samples, no sine", cross);
    /* the singing pitch tracks the keyboard 1 V/oct: an octave up doubles the zero-crossing rate */
    {
        uint32_t c1, c2;
        preset_pe(0, 64, 127);
        memset(moog_patch[0], 0, FG_SIZE);
        moog_patch[0][FG_TUNE] = 64;
        T->p[P_E1] = 127;
        T->p[P_E7] = 127;                                 /* full keyboard tracking */
        V->active = 0;
        moog_block(T);
        peak = 0;
        run(240, 240, 60u * 16u, &peak, &c1, 2048);
        peak = 0;
        run(240, 240, 72u * 16u, &peak, &c2, 2048);
        CHECK(c1 > 20u && c2 > 20u, "tracking: %u and %u crossings, no song", c1, c2);
        if (c1 > 20u && c2 > 20u) {
            uint32_t num = c2 * 100u / c1;
            CHECK(num >= 190u && num <= 210u, "tracking: octave up gives %u%% of the crossings, not ~200%%", num);
        }
    }
    printf("%s: %d checks, %d failed\n", fails ? "FAIL" : "PASS", checks, fails);
    return fails != 0;
}
