/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* PurpleMonkey's engine on a host (firmware/src/pm_engine.c alone: no hardware, no Felucca): the keys, the clock,
 * the pattern, the repeats, the phrase, the transitions and the bounds. tests/run_pm_tests.sh builds and runs it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../firmware/src/pm_engine.c"

static int fails, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; printf("  FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

static pm_t pm;                   /* the engine under test (declared here: the callbacks record against it) */

/* what the engine sent */
static int sounding[128];            /* 1: a note-on without its note-off yet */
static uint32_t n_on, n_off, n_hit, hit_src[4], lane_n[PM_NLANE];
static uint32_t off_unsounded;       /* note-offs for a note that was not on */
static uint8_t last_lane, last_vel;
static int8_t last_semi;
static uint32_t step_hits, step_hits_max, step_lane_mask, lane_twice;   /* per step: hits not from a key */
static uint32_t n_click, step_clicks, click_twice;                     /* the click track: one hit a step, outside the caps */
static uint32_t on_step[64], on_note[64], on_vel[64], on_n;             /* every note-on: the step, note, velocity */

static void t_on(void *ud, uint8_t note, uint8_t vel)
{
    (void)ud;
    n_on++;
    sounding[note] = 1;
    last_vel = vel;
    if (on_n < 64u) {
        on_step[on_n] = pm.n_step;
        on_note[on_n] = note;
        on_vel[on_n] = vel;
        on_n++;
    }
}
static void t_off(void *ud, uint8_t note)
{
    (void)ud;
    n_off++;
    if (!sounding[note])
        off_unsounded++;
    sounding[note] = 0;
}
static void t_drum(void *ud, uint8_t lane, int8_t semi, uint8_t vel, uint8_t src)
{
    (void)ud;
    n_hit++;
    hit_src[src % 4u]++;
    lane_n[lane % PM_NLANE]++;
    last_lane = lane;
    last_semi = semi;
    last_vel = vel;
    if (src == PM_SRC_CLICK) {              /* the click track: one hit a step, outside the groove's caps */
        n_click++;
        if (++step_clicks > 1u)
            click_twice++;
    } else if (src != PM_SRC_KEY) {
        if ((step_lane_mask >> lane) & 1u)
            lane_twice++;
        step_lane_mask |= 1u << lane;
        if (++step_hits > step_hits_max)
            step_hits_max = step_hits;
    }
}
static uint32_t n_say; static uint8_t last_said;
static void t_say(void *ud, uint8_t word) { (void)ud; n_say++; last_said = word; }
static const pm_out_t OUT = {t_on, t_off, t_drum, t_say};

static void reset(void)
{
    memset(sounding, 0, sizeof sounding);
    n_on = n_off = n_hit = off_unsounded = step_hits = step_hits_max = step_lane_mask = lane_twice = 0;
    n_click = step_clicks = click_twice = 0;
    on_n = 0;
    memset(hit_src, 0, sizeof hit_src);
    memset(lane_n, 0, sizeof lane_n);
    pm_init(&pm, &OUT, 0);
}
static uint32_t nsounding(void)
{
    uint32_t i, n = 0;
    for (i = 0; i < 128u; i++)
        n += (uint32_t)sounding[i];
    return n;
}
/* ms of audio in 32-sample blocks, as the firmware ticks; the per-step counters follow the engine's steps */
static void run_ms(uint32_t ms)
{
    uint32_t n = ms * PM_FS / 1000u / 32u, i;
    for (i = 0; i < n; i++) {
        uint32_t s0 = pm.n_step;
        step_hits = 0;                           /* (a block holds at most one step at these tempos) */
        step_lane_mask = 0;
        step_clicks = 0;
        pm_tick(&pm, 32);
        CHECK(pm.n_step - s0 <= 1u, "two steps in a block");
    }
}

static void test_synth_keys(void)
{
    uint32_t k, prev = 0;
    printf("synth: every key a note, at once\n");
    reset();
    for (k = 0; k < PM_NKEY; k++) {
        uint32_t note = pm_key_note(&pm, k), pc = note % 12u, a = n_on;
        CHECK(note >= 48u && note <= 84u, "key %u: note %u outside C3..C6", k, note);
        CHECK(pc == 0 || pc == 2 || pc == 4 || pc == 7 || pc == 9, "key %u: note %u not pentatonic", k, note);
        CHECK(note >= prev, "key %u: note %u below the key before", k, note);
        prev = note;
        pm_key(&pm, k, 1);
        CHECK(n_on == a + 1u && sounding[note], "key %u: no note-on on the press", k);
        pm_key(&pm, k, 0);
        CHECK(!sounding[note] && pm_notes_on(&pm) == 0, "key %u: its note still on after the release", k);
    }
    CHECK(pm_key_note(&pm, 1) == pm_key_note(&pm, 0), "F#3 is not F3's note");
    /* two keys of one note: the second press sounds again, the note ends with the last release */
    pm_key(&pm, 0, 1);
    pm_key(&pm, 1, 1);
    CHECK(n_on == PM_NKEY + 2u, "the second key of a note did not sound");
    pm_key(&pm, 0, 0);
    CHECK(sounding[pm_key_note(&pm, 0)], "the note ended with one of its two keys still down");
    pm_key(&pm, 1, 0);
    CHECK(nsounding() == 0, "the note is on with both keys up");
    /* 12-tone chromatic toggle: F3 (53) .. G5 (79), black keys distinct, safe toggle while held */
    pm_set_chrom(&pm, 1);
    for (k = 0; k < PM_NKEY; k++)
        CHECK(pm_key_note(&pm, k) == 53u + k, "chrom key %u: got %u, want %u", k, pm_key_note(&pm, k), 53u + k);
    pm_key(&pm, 1, 1);                           /* F#3 = 54 held across toggle back to pentatonic */
    CHECK(sounding[54], "chrom F#3 did not sound");
    pm_set_chrom(&pm, 0);
    pm_key(&pm, 1, 0);
    CHECK(nsounding() == 0 && pm_notes_on(&pm) == 0, "chrom note stuck after toggle back");
}

static void test_synth_bounds(void)
{
    uint32_t k, vmin = 127;
    printf("synth: many keys held stay bounded\n");
    reset();
    for (k = 0; k < PM_NKEY; k++) {
        pm_key(&pm, k, 1);
        if (last_vel < vmin)
            vmin = last_vel;
        CHECK(nsounding() <= PM_MAX_HELD, "%u notes on with %u keys down", nsounding(), k + 1u);
    }
    CHECK(pm.held == (1u << PM_NKEY) - 1u, "a held key is not known as held (its LED)");
    CHECK(vmin >= 60u && vmin < 104u, "more notes are not softer (lowest velocity %u)", vmin);
    run_ms(3000);
    CHECK(nsounding() <= PM_MAX_HELD + 1u, "%u notes on with every key held and the bloom's bass", nsounding());
    for (k = 0; k < PM_NKEY; k++)
        pm_key(&pm, k, 0);
    run_ms(1000);
    CHECK(nsounding() == 0 && pm_notes_on(&pm) == 0, "%u notes stuck after every release", nsounding());
    CHECK(off_unsounded == 0, "%u note-offs for notes that were not on", off_unsounded);
}

static void test_phrase(void)
{
    uint32_t a;
    printf("synth: held keys open a bass drone, and nothing plays itself over them\n");
    reset();
    pm_key(&pm, 7, 1);                           /* one key: no bloom however long, and no repeat while held */
    run_ms(3000);
    CHECK(n_on == 1u, "a single held key played %u notes (its own only)", n_on);
    pm_key(&pm, 11, 1);
    pm_key(&pm, 14, 1);
    a = n_on;
    run_ms(PM_PHRASE_MS - 60u);
    CHECK(n_on == a, "the bloom's bass opened before %u ms", PM_PHRASE_MS);
    run_ms(4000);
    /* beat off: the bass once, then nothing but the held keys (nothing plays itself over them) */
    CHECK(n_on - a == 1u, "the bloom played %u notes in 4 s (its bass only)", n_on - a);
    CHECK(sounding[pm_key_note(&pm, 7) - 12u], "no bass an octave under the lowest held note");
    CHECK(nsounding() == 4u, "%u notes on: three keys and the bass", nsounding());
    pm_set_beat(&pm, 1);
    a = n_on;
    run_ms(4000);                                /* beat on: only the song's bass, on beats 1 and 3 */
    CHECK(n_on - a >= 2u && n_on - a <= 5u, "the beat played %u notes in 4 s (the song's bass only)", n_on - a);
    CHECK(sounding[36u + pm_chord_root(&pm)] || nsounding() <= 4u, "the song's bass is not the bar's chord root");
    pm_set_beat(&pm, 0);
    pm_key(&pm, 7, 0);
    pm_key(&pm, 11, 0);
    a = n_on;
    run_ms(2000);
    CHECK(n_on == a, "anything played with one key left held");
    CHECK(nsounding() == 1u, "%u notes on with one key left (the bass should be gone)", nsounding());
    pm_key(&pm, 14, 0);
    run_ms(700);
    CHECK(nsounding() == 0, "a note left after the keys went");
}

static void test_song(void)
{
    uint32_t a, roots = 0, i;
    printf("synth: the repeat sings the phrase back after a pause, and yields to a new press; the song's bass under the beat\n");
    reset();
    pm_key(&pm, 3, 1);                           /* two taps 580 ms apart .. */
    run_ms(80);
    pm_key(&pm, 3, 0);
    run_ms(500);
    pm_key(&pm, 9, 1);
    run_ms(80);
    pm_key(&pm, 9, 0);
    a = n_on;
    run_ms(1400);                                /* .. less than the pause: nothing plays itself */
    CHECK(n_on == a, "something played before the pause was over (%u notes)", n_on - a);
    run_ms(700);                                 /* 2.1 s after the last release: the repeat begins */
    CHECK(n_on - a == 1u, "the repeat began with %u notes (the first of two)", n_on - a);
    CHECK(nsounding() == 1u, "%u notes on as the repeat begins", nsounding());
    run_ms(500);                                 /* the second tap follows with the taps' own timing (580 ms) */
    CHECK(n_on - a == 2u, "the repeat played %u notes for two taps", n_on - a);
    run_ms(500);
    CHECK(n_on - a == 2u, "the repeat went on: %u notes (it is sung back once)", n_on - a);
    CHECK(nsounding() == 0, "a repeat note left on");
    run_ms(2000);
    CHECK(n_on - a == 2u, "the repeat played again unasked (%u notes)", n_on - a);
    /* a new press mid-repeat: it yields at once, and the press starts a new phrase */
    reset();
    pm_key(&pm, 5, 1);
    run_ms(100);
    pm_key(&pm, 5, 0);
    run_ms(2100);                                /* the pause over: the repeat sounds its one note */
    CHECK(nsounding() == 1u && pm.rep_playing, "the repeat did not begin");
    a = n_on;
    pm_key(&pm, 7, 1);                           /* a new press while it sings */
    CHECK(!pm.rep_playing && nsounding() == 1u && sounding[pm_key_note(&pm, 7)],
          "the repeat did not yield at once (%u on, playing %u)", nsounding(), pm.rep_playing);
    CHECK(n_on == a + 1u, "the yielding press did not sound");
    pm_key(&pm, 7, 0);
    run_ms(2400);                                /* the new phrase (one note) sings back once and ends */
    CHECK(n_on == a + 2u && nsounding() == 0, "the new phrase did not sing back once (%u notes)", n_on - a);
    pm_set_beat(&pm, 1);                         /* the song: a bass note on beats 1 and 3, the chord going round */
    for (i = 0; i < 8u; i++) {                   /* eight half bars */
        run_ms(100);
        if (sounding[36u + pm_chord_root(&pm)])
            roots++;
        run_ms(1054);
    }
    CHECK(roots >= 7u, "the song's bass was on its root in %u of 8 half bars", roots);
    CHECK(pm.bar >= 3u, "the bars did not go round (%u)", pm.bar);
    pm_set_beat(&pm, 0);
    run_ms(200);
    CHECK(nsounding() == 0, "the song's bass outlived the beat");
    pm_set_knob(&pm, PM_K_WORLD, 3);
    for (i = 0; i < PM_NPET; i++) {
        int8_t w0 = pm.knob[PM_K_WORLD];
        pm_set_pet(&pm, i);
        CHECK(pm.knob[PM_K_SOUND] == (int8_t)pm_preset_home(i), "pet %u: SOUND %d, not its own %u", i, pm.knob[PM_K_SOUND], pm_preset_home(i));
        CHECK(pm.knob[PM_K_WORLD] == w0, "pet %u changed the world to %d", i, pm.knob[PM_K_WORLD]);
        {
            int32_t span = pm_is_drum_pet(i) ? (int32_t)PM_NKIT
                           : pm_is_dad_pet(i) ? (int32_t)PM_NDAD_PRESETS : 4;   /* the dad wraps his whole stash */
            int32_t home = (int32_t)pm_preset_home(i);
            pm_set_knob(&pm, PM_K_SOUND, home + span);     /* wraps within the pet's own group (4 presets or 7 drum kits) */
            CHECK(pm.knob[PM_K_SOUND] == (int8_t)home, "SOUND past the group: %d, not round to own %d", pm.knob[PM_K_SOUND], home);
            pm_set_knob(&pm, PM_K_SOUND, home - 1);
            CHECK(pm.knob[PM_K_SOUND] == (int8_t)(home + span - 1), "SOUND before the group: %d, not round to own last %d", pm.knob[PM_K_SOUND], home + span - 1);
        }
        pm_set_knob(&pm, PM_K_WORLD, PM_NWORLD + 1);
        CHECK(pm.knob[PM_K_WORLD] == 1, "WORLD past the last: %d", pm.knob[PM_K_WORLD]);
        pm_set_knob(&pm, PM_K_WORLD, 3);
        pm_home(&pm);
        CHECK(pm.knob[PM_K_SOUND] == (int8_t)pm_preset_home(i), "pet %u: HOME did not bring its own sound back", i);
        CHECK(pm.knob[PM_K_WORLD] == 3, "HOME changed the world to %d", pm.knob[PM_K_WORLD]);
    }
}

static void test_tune(void)
{
    uint32_t a, i, n0;
    const pm_tune_t *t;
    printf("synth: TUNE plays the pet's nursery tune a note a press; a mash plays only its own notes\n");
    reset();
    pm_set_style(&pm, PM_ST_TUNE);
    t = pm_tune(&pm);
    a = n_on;
    for (i = 0; i < 7u; i++) {                   /* seven presses of one key: the first seven notes of the tune */
        pm_key(&pm, 5, 1);
        run_ms(60);
        pm_key(&pm, 5, 0);
        run_ms(200);
        CHECK(n_on - a == i + 1u, "press %u of one key played %u notes", i + 1u, n_on - a);
        CHECK(nsounding() <= 1u, "%u tune notes on at once", nsounding());
    }
    CHECK(pm.song_note == 0 || pm.song_note == t->note[6].note, "the seventh note is %u, the tune's is %u", pm.song_note, t->note[6].note);
    run_ms(3000);
    CHECK(n_on - a == 7u, "anything played itself in TUNE (%u notes)", n_on - a);
    CHECK(nsounding() == 0, "a tune note left on");
    n0 = n_on;
    pm_key(&pm, 20, 1);                          /* a high key: the next note an octave up */
    run_ms(50);
    CHECK(pm.song_note == t->note[7].note + 12u, "a high key played %u, not the tune's note an octave up", pm.song_note);
    pm_key(&pm, 20, 0);
    for (i = 8; i < (uint32_t)t->n + 2u; i++) {   /* to the end and over: the tune comes round */
        pm_key(&pm, 3, 1);
        run_ms(40);
        pm_key(&pm, 3, 0);
        run_ms(40);
    }
    CHECK(pm.tune_i == 0u && pm.tune_pos == 2u, "after the tune's end: tune %u at %u", pm.tune_i, pm.tune_pos);
    CHECK(n_on - n0 == (uint32_t)t->n - 7u + 2u, "%u notes for the rest of the tune and two round again", n_on - n0);
    pm_set_style(&pm, PM_ST_TUNE);               /* TUNE again: the next of the three tunes here, from its start */
    CHECK(pm.tune_i == 1u && pm.tune_pos == 0u && pm_tune(&pm) != t, "TUNE again: tune %u at %u", pm.tune_i, pm.tune_pos);
    pm_set_style(&pm, PM_ST_TUNE);
    pm_set_style(&pm, PM_ST_TUNE);
    CHECK(pm.tune_i == 0u, "three TUNEs did not come round (%u)", pm.tune_i);
    pm_set_knob(&pm, PM_K_WORLD, 2);              /* another world: other tunes */
    CHECK(pm_tune(&pm) != t && pm_tune_of(PM_CAT, 2, 0) != pm_tune_of(PM_CAT, 0, 0), "the world did not change the tunes");
    {   /* a held key: the tune plays on by itself, at the tempo */
        const pm_tune_t *u = pm_tune(&pm);
        uint32_t m0 = n_on, steps = 0;
        for (i = 0; i < 8u; i++)
            steps += u->note[i].len;
        pm_key(&pm, 4, 1);
        run_ms(steps * 144u + 100u);             /* eight notes' worth at 104 BPM (a sixteenth = 144 ms) */
        CHECK(n_on - m0 >= 8u && n_on - m0 <= 10u, "a held key played %u tune notes in eight notes' time", n_on - m0);
        pm_key(&pm, 4, 0);
        run_ms(1500);
        CHECK(nsounding() == 0, "the tune went on after the key was let go");
    }
    pm_set_knob(&pm, PM_K_WORLD, 0);
    pm_set_style(&pm, PM_ST_KEYS);
    run_ms(500);
    CHECK(nsounding() == 0, "a note left after leaving TUNE");
    a = n_on;                                    /* a mash: three quick presses play only their own notes */
    pm_key(&pm, 2, 1); run_ms(50); pm_key(&pm, 2, 0);
    pm_key(&pm, 5, 1); run_ms(50); pm_key(&pm, 5, 0);
    pm_key(&pm, 9, 1); run_ms(50); pm_key(&pm, 9, 0);
    run_ms(1200);
    CHECK(n_on - a == 3u, "a mash played %u notes (its three, and no run)", n_on - a);
    pm_set_style(&pm, PM_ST_TALK);
    a = n_on;
    pm_key(&pm, 7, 1); run_ms(100); pm_key(&pm, 7, 0);
    CHECK(n_on == a, "TALK played a note");
    CHECK(n_say == 1u && last_said == 7u, "TALK said %u words, the last %u (one, H, expected)", n_say, last_said);
    pm_key(&pm, 26, 1); run_ms(100); pm_key(&pm, 26, 0);
    CHECK(last_said == 26u, "the 27th key said %u, not yay", last_said);
    pm_set_style(&pm, PM_ST_KEYS);
}

static void test_strum(void)
{
    static const uint8_t W2[7] = {0, 2, 4, 5, 7, 9, 11};   /* a white key's semitones above F */
    uint32_t pet, k, i, a;
    printf("synth: STRUM plucks the pet's chord string by string; the bloom and the repeat work there too\n");
    for (pet = 0; pet < PM_NPET; pet++) {
        uint32_t root = PM_STRUM_CHORD[pet][0], type = PM_STRUM_CHORD[pet][1] % 9u;
        reset();
        pm_set_pet(&pm, pet);
        pm_set_style(&pm, PM_ST_STRUM);
        for (k = 0; k < PM_NKEY; k++) {         /* every key's string: a tone of the pet's chord, near its pitch */
            uint32_t note = pm_strum_note(&pm, k), w = pm_white_key(k), nat = 53u + 12u * (w / 7u) + W2[w % 7u];
            int d = (int)note - (int)nat, istone = 0;
            if (d < 0)
                d = -d;
            for (i = 0; i < 3u; i++)
                if (note % 12u == (root + (uint32_t)PM_STRUM_TONES[type][i]) % 12u)
                    istone = 1;
            CHECK(istone, "pet %u key %u: note %u is not a chord tone", pet, k, note);
            CHECK(d <= 6, "pet %u key %u: note %u is %d semitones from the key's own pitch %u", pet, k, note, d, nat);
            if (k == 1u)
                CHECK(note == pm_strum_note(&pm, 0), "pet %u: F#3 is not F3's string", pet);
        }
    }
    reset();                                    /* a press plucks its string at once, the release ends it */
    pm_set_style(&pm, PM_ST_STRUM);
    a = n_on;
    pm_key(&pm, 5, 1);
    CHECK(n_on == a + 1u && sounding[pm_strum_note(&pm, 5)], "no note-on on the press");
    pm_key(&pm, 5, 0);
    CHECK(!sounding[pm_strum_note(&pm, 5)] && pm_notes_on(&pm) == 0, "the string still on after the release");
    for (k = 0; k < PM_NKEY; k++)               /* every key held: bounded, as in KEYS */
        pm_key(&pm, k, 1);
    CHECK(nsounding() <= PM_MAX_HELD, "%u notes on with every key down", nsounding());
    run_ms(PM_PHRASE_MS + 200u);                /* the bloom opens under two or more held strings */
    CHECK(nsounding() <= PM_MAX_HELD + 1u && pm.ph_bass, "the bloom did not open in STRUM (%u on)", nsounding());
    for (k = 0; k < PM_NKEY; k++)
        pm_key(&pm, k, 0);
    run_ms(700);
    CHECK(nsounding() == 0, "%u notes stuck after every release", nsounding());
    reset();                                    /* a fresh phrase for the repeat (the bound test filled it) */
    pm_set_style(&pm, PM_ST_STRUM);
    a = n_on;                                   /* the repeat sings the strum back after the pause, once */
    pm_key(&pm, 3, 1); run_ms(80); pm_key(&pm, 3, 0);
    pm_key(&pm, 9, 1); run_ms(80); pm_key(&pm, 9, 0);
    run_ms(PM_REPEAT_WAIT + 400u);
    CHECK(n_on - a == 4u, "the repeat played %u notes for two taps (2 + 2 sung back)", n_on - a);
    run_ms(3000);
    CHECK(n_on - a == 4u && nsounding() == 0, "the repeat went on unasked (%u notes)", n_on - a);
    pm_set_style(&pm, PM_ST_KEYS);               /* leaving STRUM lets every string go */
    pm_key(&pm, 7, 1); run_ms(50);
    pm_set_style(&pm, PM_ST_TALK);
    CHECK(nsounding() == 0, "a string left on after leaving STRUM");
    pm_set_style(&pm, PM_ST_KEYS);
}

static void test_drum_keys(void)
{
    uint32_t k;
    printf("drums: every key a hit, at once; a held key repeats on its own rhythm\n");
    reset();
    pm_set_mode(&pm, PM_DRUMS);
    for (k = 0; k < PM_NKEY; k++) {
        uint32_t a = n_hit;
        int32_t semi;
        uint32_t lane = pm_key_lane(k, &semi);
        pm_key(&pm, k, 1);
        CHECK(n_hit == a + 1u && last_lane == lane && last_semi == semi, "key %u: no hit of its sound on the press", k);
        CHECK(lane != PM_L_CRASH, "key %u plays the crash", k);
        pm_key(&pm, k, 0);
    }
    CHECK(n_on == 0, "a drum key played a synth note");
    /* the kick held for 8 bars from a bar line: it repeats on the beats only */
    reset();
    pm_set_mode(&pm, PM_DRUMS);
    pm_key(&pm, 0, 1);
    run_ms(PM_REPEAT_MS + 10u);
    {
        uint32_t a = hit_src[PM_SRC_REPEAT], s0 = pm.n_step;
        run_ms(8u * 2308u);                      /* 8 bars at 104 BPM */
        CHECK(hit_src[PM_SRC_REPEAT] - a >= 31u && hit_src[PM_SRC_REPEAT] - a <= 33u,
              "the held kick hit %u times in 8 bars (%u steps)", hit_src[PM_SRC_REPEAT] - a, pm.n_step - s0);
    }
    pm_key(&pm, 0, 0);
    {
        uint32_t a = n_hit;
        run_ms(3000);
        CHECK(n_hit == a, "a repeat went on after the release");
    }
    /* many keys held: a groove, bounded */
    for (k = 0; k < PM_NKEY; k++)
        pm_key(&pm, k, 1);
    step_hits_max = 0;
    run_ms(6000);
    CHECK(step_hits_max >= 2u && step_hits_max <= PM_STEP_HITS, "every key held: up to %u hits a step", step_hits_max);
    CHECK(lane_twice == 0, "a sound hit twice in a step (%u times)", lane_twice);
    for (k = 0; k < PM_NKEY; k++)
        pm_key(&pm, k, 0);
}

static void test_beat(void)
{
    uint32_t pet, b, a, g;
    printf("beat: starts at once, keeps its phase, BUSY adds to the anchors\n");
    reset();
    pm_set_beat(&pm, 1);
    CHECK(n_hit >= 1u && lane_n[PM_L_KICK] == 1u, "BEAT did not start with its first kick");
    CHECK(pm.step == 0, "BEAT did not start at the first step");
    /* the clock runs through mode and pet changes: one step after another, none skipped or repeated */
    {
        uint32_t i, last = pm.step, steps = pm.n_step;
        for (i = 0; i < 40000u; i++) {
            if (i % 997u == 0u)
                pm_set_mode(&pm, i / 997u % 2u ? PM_DRUMS : PM_SYNTH);
            if (i % 1291u == 0u)
                pm_set_pet(&pm, i / 1291u);
            pm_tick(&pm, 32);
            if (pm.n_step != steps) {
                CHECK(pm.step == (last + 1u) % PM_NSTEP, "step %u after step %u", (unsigned)pm.step, last);
                last = pm.step;
                steps = pm.n_step;
            }
        }
        /* 40000 blocks = 29.02 s at 104 BPM: 201.2 sixteenths */
        CHECK(steps >= 200u && steps <= 203u, "%u steps in 29 s at 104 BPM", steps);
    }
    pm_set_beat(&pm, 0);
    a = hit_src[PM_SRC_BEAT];
    run_ms(3000);
    CHECK(hit_src[PM_SRC_BEAT] == a, "the pattern played on after BEAT stopped");
    pm_key(&pm, 3, 1);
    pm_key(&pm, 3, 0);
    CHECK(n_on + n_hit > 0, "the keys do not play with the beat stopped");
    /* per pet, per groove: the rows are two bars long; each BUSY level plays what the one below it does, and more */
    for (pet = 0; pet < PM_NPET; pet++)
        for (g = 0; g < PM_NGROOVE; g++) {
            uint32_t prev = 0, r;
            for (r = 0; r < PM_ROWS; r++)
                CHECK(strlen(PM_PATTERN[pet][g][r].steps) == PM_NSTEP, "pet %u groove %u row %u is not %u steps", pet, g, r, PM_NSTEP);
            for (b = 0; b <= (uint32_t)PM_KNOB[PM_K_BUSY].max; b++) {
                uint32_t n = 0, s;
                for (s = 0; s < PM_NSTEP; s++)
                    for (r = 0; r < PM_ROWS; r++) {
                        char c = PM_PATTERN[pet][g][r].steps[s];
                        n += c >= '1' && c <= '9' && (uint32_t)(c - '0') <= b + 1u;
                    }
                CHECK(n > prev, "pet %u groove %u: BUSY %u plays %u hits, the level below %u", pet, g, b, n, prev);
                if (b == 0)
                    CHECK(n >= 6u, "pet %u groove %u: the quietest groove has %u hits", pet, g, n);
                prev = n;
            }
            {   /* the anchors: a kick on each bar's first beat at every level */
                CHECK(PM_PATTERN[pet][g][0].lane == PM_L_KICK && PM_PATTERN[pet][g][0].steps[0] == '1' &&
                      PM_PATTERN[pet][g][0].steps[16] == '1', "pet %u groove %u: no kick on the bar at level 1", pet, g);
            }
        }
    /* BUSY waits for the beat */
    reset();
    pm_set_beat(&pm, 1);
    run_ms(160);                                 /* inside the first beat (a sixteenth: 144 ms) */
    pm_set_knob(&pm, PM_K_BUSY, 6);
    CHECK(pm.busy == PM_KNOB[PM_K_BUSY].def, "BUSY changed the pattern inside a beat");
    run_ms(600);
    CHECK(pm.busy == 6, "BUSY was not taken at the beat");
}

/* the hits a groove plays over one 32-step pass at full density (BUSY 6 / BREAK), with the engine's per-step
 * caps: a lane hits once a step, at most PM_STEP_HITS hits a step */
static uint32_t groove_hits(uint32_t pet, uint32_t g)
{
    uint32_t want = 0, s, r;
    for (s = 0; s < PM_NSTEP; s++) {
        uint32_t fired = 0, nh = 0;
        for (r = 0; r < PM_ROWS; r++) {
            char c = PM_PATTERN[pet][g][r].steps[s];
            uint32_t lane = PM_PATTERN[pet][g][r].lane;
            if (c < '1' || c > '9' || (uint32_t)(c - '0') > 7u)
                continue;
            if (((fired >> lane) & 1u) || nh >= PM_STEP_HITS)
                continue;
            fired |= 1u << lane;
            nh++;
            want++;
        }
    }
    return want;
}

static void test_click(void)
{
    uint32_t a, s, g;
    printf("drums: the beat is a click track — one voice playing the pattern's rhythm; BREAK is the old groove\n");
    for (s = 0; s < PM_NPAT; s++)               /* the pattern strings are two bars long */
        CHECK(strlen(PM_CLICK_STEPS[s]) == PM_NSTEP, "pattern %u is not %u steps", s, PM_NSTEP);
    reset();
    pm_set_pet(&pm, PM_OCTOPUS);               /* DRUMS */
    CHECK(pm.mode == PM_DRUMS, "Octopus did not enter DRUMS");
    pm_set_beat(&pm, 1);
    /* STEADY at HOME: the first step clicks at once, accented (an octave up), on the METRONOME voice's lane */
    CHECK(hit_src[PM_SRC_CLICK] == 1u && last_semi == 12 && last_lane == PM_CLICK_LANE[PM_CLICK_METRONOME],
          "BEAT did not start with the accented click (clicks %u, semi %d, lane %u)",
          hit_src[PM_SRC_CLICK], last_semi, last_lane);
    {   /* over the next 32 steps: 8 quarter clicks, the two bar starts accented, and no groove */
        uint32_t s0 = pm.n_step, acc = 0, plain = 0;
        a = n_click;
        while (pm.n_step - s0 < 32u) {
            uint32_t c0 = n_click;
            run_ms(20);
            if (n_click > c0) {
                if (last_semi == 12)
                    acc++;
                else
                    plain++;
            }
        }
        CHECK(n_click - a == 8u, "STEADY played %u clicks in 32 steps (8 quarters)", n_click - a);
        CHECK(acc == 2u && plain == 6u, "STEADY: %u accented and %u plain clicks (2 bar starts, 6 quarters)", acc, plain);
        CHECK(hit_src[PM_SRC_BEAT] == 0u, "the click track also played the groove");
    }
    CHECK(click_twice == 0, "two clicks in one step");
    {   /* each pattern its own rhythm over 32 steps (clicks, then accented) */
        static const uint8_t pats[3] = {PM_PAT_ROCK, PM_PAT_LATIN, PM_PAT_FOLK};
        static const uint8_t want[3][2] = {{16, 4}, {10, 0}, {8, 4}};
        uint32_t i;
        for (i = 0; i < 3u; i++) {
            uint32_t s0, acc = 0;
            pm_set_knob(&pm, PM_K_PATTERN, pats[i]);
            run_ms(600);                            /* taken at the next beat */
            CHECK(pm.pat == pats[i], "pattern %u was not taken at the beat", pats[i]);
            s0 = pm.n_step;
            a = n_click;
            while (pm.n_step - s0 < 32u) {
                uint32_t c0 = n_click;
                run_ms(20);
                if (n_click > c0 && last_semi == 12)
                    acc++;
            }
            CHECK(n_click - a == want[i][0], "pattern %u played %u clicks in 32 steps (want %u)",
                  pats[i], n_click - a, want[i][0]);
            CHECK(acc == want[i][1], "pattern %u: %u accented clicks (want %u)", pats[i], acc, want[i][1]);
        }
    }
    /* BREAK .. EIGHT: the octopus's three grooves at full density, as beat hits — and no clicks */
    for (g = 0; g < PM_NGROOVE; g++) {
        uint32_t s0, c0, want = groove_hits(PM_OCTOPUS, g);
        pm_set_knob(&pm, PM_K_PATTERN, (int32_t)(PM_PAT_BREAK + g));
        run_ms(600);
        CHECK(pm.pat == PM_PAT_BREAK + g, "pattern BREAK+%u was not taken at the beat", g);
        s0 = pm.n_step;
        c0 = n_click;
        a = hit_src[PM_SRC_BEAT];
        step_hits = 0; step_lane_mask = 0; step_clicks = 0;
        while (pm.n_step - s0 < 32u)
            pm_tick(&pm, 32);
        CHECK(n_click == c0, "BREAK+%u also clicked %u times", g, n_click - c0);
        CHECK(hit_src[PM_SRC_BEAT] - a == want, "BREAK+%u played %u hits in 32 steps (the groove: %u)",
              g, hit_src[PM_SRC_BEAT] - a, want);
    }
    /* the voice knob: each voice its own lane, and it wraps round */
    pm_set_knob(&pm, PM_K_PATTERN, PM_PAT_STEADY);
    pm_set_knob(&pm, PM_K_CLICK, PM_CLICK_BEEP);
    run_ms(600);
    CHECK(pm.click == PM_CLICK_BEEP && pm.pat == PM_PAT_STEADY, "CLICK/PATTERN were not taken at the beat");
    a = n_click;
    for (s = 0; s < 100u && n_click == a; s++)
        run_ms(20);
    CHECK(n_click > a && last_lane == PM_CLICK_LANE[PM_CLICK_BEEP], "BEEP did not click on its lane (%u)", last_lane);
    pm_set_knob(&pm, PM_K_CLICK, PM_NCLICK);
    CHECK(pm.knob[PM_K_CLICK] == 0, "CLICK did not wrap from %u to 0: %d", PM_NCLICK, pm.knob[PM_K_CLICK]);
    /* beat off: no clicks; SYNTH keeps its own groove */
    pm_set_beat(&pm, 0);
    a = n_click;
    run_ms(3000);
    CHECK(n_click == a, "clicks played on with the beat off");
    pm_set_pet(&pm, PM_CAT);
    pm_set_beat(&pm, 1);
    a = hit_src[PM_SRC_BEAT];
    {
        uint32_t c0 = n_click;
        run_ms(2000);
        CHECK(hit_src[PM_SRC_BEAT] > a, "SYNTH's groove did not play");
        CHECK(n_click == c0, "SYNTH played the click track");
    }
    /* a PATTERN change waits for the beat, as BUSY does */
    reset();
    pm_set_pet(&pm, PM_OCTOPUS);
    pm_set_beat(&pm, 1);
    run_ms(160);                                /* inside the first beat (a sixteenth: 144 ms) */
    pm_set_knob(&pm, PM_K_PATTERN, PM_PAT_ROCK);
    CHECK(pm.pat == PM_PAT_STEADY, "PATTERN changed inside a beat");
    run_ms(600);
    CHECK(pm.pat == PM_PAT_ROCK, "PATTERN was not taken at the beat");
}

static void test_grooves(void)
{
    uint32_t pet, g, a;
    printf("beat: each pet has three grooves; SYNTH's PATTERN knob picks one, taken at the beat, and wraps\n");
    reset();
    pm_set_beat(&pm, 1);
    CHECK(pm.groove == 0u, "the first groove at HOME");
    pm_set_knob(&pm, PM_K_GROOVE, PM_NGROOVE);
    CHECK(pm.knob[PM_K_GROOVE] == 0, "GROOVE did not wrap from %u to 0: %d", PM_NGROOVE, pm.knob[PM_K_GROOVE]);
    pm_set_knob(&pm, PM_K_GROOVE, -1);
    CHECK(pm.knob[PM_K_GROOVE] == (int32_t)PM_NGROOVE - 1, "GROOVE did not wrap below 0: %d", pm.knob[PM_K_GROOVE]);
    pm_set_knob(&pm, PM_K_GROOVE, 0);
    run_ms(160);                                 /* inside the first beat */
    pm_set_knob(&pm, PM_K_GROOVE, 1);
    CHECK(pm.groove == 0u, "GROOVE changed inside a beat");
    run_ms(600);
    CHECK(pm.groove == 1u, "GROOVE was not taken at the beat");
    /* every synth pet, every groove: the hits over 32 steps are the table's (at full density) */
    for (pet = 0; pet < PM_NPET; pet++) {
        if (pm_is_drum_pet(pet))
            continue;                            /* the octopus's grooves are its BREAK .. EIGHT (test_click) */
        pm_set_pet(&pm, pet);
        pm_set_knob(&pm, PM_K_BUSY, 6);
        for (g = 0; g < PM_NGROOVE; g++) {
            uint32_t s0, want = groove_hits(pet, g);
            pm_set_knob(&pm, PM_K_GROOVE, (int32_t)g);
            run_ms(600);
            CHECK(pm.groove == g, "pet %u groove %u not taken at the beat", pet, g);
            s0 = pm.n_step;
            a = hit_src[PM_SRC_BEAT];
            step_hits = 0; step_lane_mask = 0; step_clicks = 0;
            while (pm.n_step - s0 < 32u)
                pm_tick(&pm, 32);
            CHECK(hit_src[PM_SRC_BEAT] - a == want, "pet %u groove %u played %u hits in 32 steps (the table: %u)",
                  pet, g, hit_src[PM_SRC_BEAT] - a, want);
        }
    }
    pm_set_beat(&pm, 0);
}

static void test_quant(void)
{
    uint32_t a, len;
    printf("beat on: a press within 50 ms before a sixteenth waits for it; the rest sound at once\n");
    reset();
    pm_set_knob(&pm, PM_K_SPEED, -8);           /* 72 BPM: a sixteenth = 208 ms */
    pm_set_beat(&pm, 1);
    len = pm_step_len(&pm, pm.step);
    pm.pos = 0;                                 /* just after a boundary: far from the next */
    a = n_on;
    pm_key(&pm, 3, 1);
    CHECK(n_on == a + 1u && pm.qp_n == 0u, "a press far from the sixteenth did not sound at once");
    pm_key(&pm, 3, 0);
    pm.pos = len - PM_MS(30u) * pm_bpm(&pm);     /* 30 ms before the boundary: within the window */
    a = n_on;
    pm_key(&pm, 5, 1);
    CHECK(n_on == a && pm.qp_n == 1u, "a press 30 ms before the sixteenth did not wait (%u on, %u queued)",
          n_on - a, pm.qp_n);
    a = n_on;
    run_ms(40);                                 /* the boundary comes: the note sounds on it */
    CHECK(n_on == a + 1u && pm.qp_n == 0u, "the waiting press did not sound on the sixteenth");
    CHECK((pm.sounded >> 5u) & 1u, "the fired note is not marked sounded");
    pm_key(&pm, 5, 0);
    /* a tap released before its sixteenth still sounds on the grid, briefly */
    len = pm_step_len(&pm, pm.step);
    pm.pos = len - PM_MS(30u) * pm_bpm(&pm);
    a = n_on;
    pm_key(&pm, 7, 1);
    CHECK(pm.qp_n == 1u, "the tap was not queued");
    pm_key(&pm, 7, 0);                           /* released before the grid */
    CHECK(n_on == a, "the released tap sounded before the grid");
    a = n_on;
    run_ms(40);
    CHECK(n_on == a + 1u, "the released tap did not sound on the grid");
    CHECK(pm.qoff_n == 1u, "the short note's off was not scheduled (%u)", pm.qoff_n);
    run_ms(200);                                 /* PM_REP_MIN (120 ms) later: off */
    CHECK(pm.qoff_n == 0u, "the short note did not end");
    /* beat off: nothing waits */
    pm_set_beat(&pm, 0);
    a = n_on;
    pm_key(&pm, 9, 1);
    CHECK(n_on == a + 1u && pm.qp_n == 0u, "a press with the beat off waited");
    pm_key(&pm, 9, 0);
    /* DRUMS: a hit near the sixteenth waits too */
    pm_set_pet(&pm, PM_OCTOPUS);
    pm_set_beat(&pm, 1);
    len = pm_step_len(&pm, pm.step);
    pm.pos = len - PM_MS(30u) * pm_bpm(&pm);
    a = n_hit;
    pm_key(&pm, 0, 1);
    CHECK(n_hit == a && pm.qp_n == 1u, "a drum hit near the sixteenth did not wait");
    a = n_hit;
    run_ms(40);
    CHECK(n_hit == a + 1u, "the waiting drum hit did not fire on the sixteenth");
    pm_key(&pm, 0, 0);
    pm_set_beat(&pm, 0);
    run_ms(300);
    CHECK(nsounding() == 0 && pm.qp_n == 0u && pm.qoff_n == 0u, "something left sounding or waiting");
}

static void test_gridrep(void)
{
    uint32_t i, n0, reps = 0, first = 0, second = 0, k;
    printf("beat on: the repeat sings back on the grid — the phrase starts on a sixteenth, notes snapped to sixteenths\n");
    reset();
    pm_set_knob(&pm, PM_K_SPEED, -8);           /* 72 BPM: a sixteenth = 208 ms */
    pm_key(&pm, 3, 1); run_ms(60); pm_key(&pm, 3, 0);   /* two taps 300 ms apart, recorded free (beat off) */
    run_ms(240);
    pm_key(&pm, 9, 1); run_ms(60); pm_key(&pm, 9, 0);
    pm_set_beat(&pm, 1);
    n0 = on_n;
    for (i = 0; i < 300u && !pm.rep_playing; i++)
        run_ms(10);
    CHECK(pm.rep_playing && pm.rep_grid, "the repeat did not start on the grid (playing %u grid %u)",
          pm.rep_playing, pm.rep_grid);
    run_ms(1500);                               /* the phrase sings (the song's bass plays too: filter by velocity) */
    for (k = n0; k < on_n; k++)
        if (on_vel[k] == PM_REP_VEL) {
            if (reps == 0u) {
                first = on_step[k];
                CHECK(on_note[k] == pm_key_note(&pm, 3), "the first repeated note is %u, not key 3's %u",
                      on_note[k], pm_key_note(&pm, 3));
            } else if (reps == 1u) {
                second = on_step[k];
                CHECK(on_note[k] == pm_key_note(&pm, 9), "the second repeated note is %u, not key 9's %u",
                      on_note[k], pm_key_note(&pm, 9));
            }
            reps++;
        }
    CHECK(reps == 2u, "the grid repeat played %u notes (two taps)", reps);
    if (reps == 2u)
        CHECK(second - first == 1u, "the taps 300 ms apart sang %u sixteenths apart (snapped to one)", second - first);
    if (reps >= 1u)
        CHECK(first == pm.rep_nstep0, "the phrase did not start on its first sixteenth (%u vs %u)", first, pm.rep_nstep0);
    run_ms(2000);
    CHECK(!pm.rep_playing && pm.rep_n == 0u, "the grid repeat did not finish");
    CHECK(!sounding[pm_key_note(&pm, 3)] && !sounding[pm_key_note(&pm, 9)], "a repeat note left on");
    pm_set_beat(&pm, 0);
}

static void test_gridphase(void)
{
    uint32_t i, k, n0, g0, g1, reps = 0, first = 0, second = 0;
    printf("beat on: the repeat starts on the same beat of the pattern the phrase was played on, keeping its grid rhythm\n");
    reset();
    pm_set_knob(&pm, PM_K_SPEED, -8);           /* 72 BPM: a sixteenth = 208 ms */
    pm_set_beat(&pm, 1);
    while (pm.step != 5u)                       /* the first tap on step 5 of the pattern, just after its boundary */
        pm_tick(&pm, 32);
    g0 = pm.n_step;
    pm_key(&pm, 3, 1); run_ms(60); pm_key(&pm, 3, 0);
    while (pm.n_step < g0 + 3u)                 /* the second tap three sixteenths later */
        pm_tick(&pm, 32);
    g1 = pm.n_step;
    pm_key(&pm, 9, 1); run_ms(60); pm_key(&pm, 9, 0);
    CHECK(pm.rep[0].gstep == g0 && pm.rep[1].gstep == g1, "the taps recorded grid steps %u/%u, not %u/%u",
          pm.rep[0].gstep, pm.rep[1].gstep, g0, g1);
    n0 = on_n;
    for (i = 0; i < 400u && !pm.rep_playing; i++)
        run_ms(10);
    CHECK(pm.rep_playing && pm.rep_grid, "the repeat did not start on the grid");
    for (i = 0; i < 1600u && reps < 2u; i++) {  /* the aligned start can wait up to two bars; then the phrase */
        run_ms(10);
        for (k = n0; k < on_n; k++)
            if (on_vel[k] == PM_REP_VEL) {
                if (reps == 0u)
                    first = on_step[k];
                else if (reps == 1u)
                    second = on_step[k];
                reps++;
            }
        n0 = on_n;
    }
    CHECK(reps == 2u, "the repeat played %u notes (two taps)", reps);
    if (reps >= 1u)
        CHECK(first % PM_NSTEP == g0 % PM_NSTEP,
              "the repeat started on step %u of the pattern, not the phrase's step %u",
              first % PM_NSTEP, g0 % PM_NSTEP);
    if (reps == 2u)
        CHECK(second - first == g1 - g0, "the phrase's grid rhythm changed: played %u sixteenths apart, sang %u",
              g1 - g0, second - first);
    run_ms(2000);
    CHECK(!pm.rep_playing && !sounding[pm_key_note(&pm, 3)] && !sounding[pm_key_note(&pm, 9)],
          "the repeat did not finish cleanly");
    pm_set_beat(&pm, 0);
}

static void test_knobs(void)
{
    uint32_t i;
    printf("knobs: bounded, usable at the ends; HOME\n");
    reset();
    for (i = 0; i < PM_NKNOB; i++) {
        pm_set_knob(&pm, i, 1000);
        CHECK(PM_KNOB[i].wrap ? pm.knob[i] >= PM_KNOB[i].min && pm.knob[i] <= PM_KNOB[i].max : pm.knob[i] == PM_KNOB[i].max, "knob %u: %d above its range", i, pm.knob[i]);
        pm_set_knob(&pm, i, -1000);
        CHECK(PM_KNOB[i].wrap ? pm.knob[i] >= PM_KNOB[i].min && pm.knob[i] <= PM_KNOB[i].max : pm.knob[i] == PM_KNOB[i].min, "knob %u: %d below its range", i, pm.knob[i]);
        CHECK(PM_KNOB[i].def >= PM_KNOB[i].min && PM_KNOB[i].def <= PM_KNOB[i].max, "knob %u: default outside", i);
    }
    CHECK(pm_bpm(&pm) == 72u, "the slowest tempo is %u", pm_bpm(&pm));
    pm_set_knob(&pm, PM_K_SPEED, 100);
    CHECK(pm_bpm(&pm) == 136u, "the fastest tempo is %u", pm_bpm(&pm));
    pm_set_knob(&pm, PM_K_BOUNCE, 100);          /* full BOUNCE: a pair of steps is still two sixteenths, 2 : 1 */
    CHECK(pm_step_len(&pm, 0) + pm_step_len(&pm, 1) == 2u * PM_STEP_UNITS, "BOUNCE changes the beat's length");
    CHECK(pm_step_len(&pm, 1) * 2u >= pm_step_len(&pm, 0) - 8u, "BOUNCE is past a 2 : 1 shuffle");
    {   /* every knob at an end, the beat on, every key down: still bounded, still a clock */
        uint32_t k, s0;
        pm_set_mode(&pm, PM_DRUMS);
        pm_set_beat(&pm, 1);
        for (k = 0; k < PM_NKEY; k++)
            pm_key(&pm, k, 1);
        s0 = pm.n_step;
        step_hits_max = 0;
        run_ms(4000);
        CHECK(pm.n_step - s0 >= 35u && pm.n_step - s0 <= 37u, "%u steps in 4 s at 136 BPM", pm.n_step - s0);
        CHECK(step_hits_max <= PM_STEP_HITS, "%u hits in a step at the knobs' ends", step_hits_max);
        for (k = 0; k < PM_NKEY; k++)
            pm_key(&pm, k, 0);
    }
    pm_home(&pm);
    for (i = 0; i < PM_NKNOB; i++)
        CHECK(i == PM_K_WORLD || pm.knob[i] == pm_knob_def(i, pm.pet), "HOME left knob %u at %d", i, pm.knob[i]);
    CHECK(pm.beat == 1 && pm.mode == PM_DRUMS, "HOME changed the beat or the mode");
}

static void test_transitions(void)
{
    uint32_t a, step;
    printf("transitions: mode, pet, stop / start leave nothing sounding or repeating\n");
    reset();
    pm_key(&pm, 4, 1);
    pm_key(&pm, 9, 1);
    pm_key(&pm, 12, 1);
    run_ms(1500);                                /* the phrase runs */
    pm_set_mode(&pm, PM_DRUMS);
    CHECK(nsounding() == 0, "%u synth notes on after the change to DRUMS", nsounding());
    a = n_hit;
    run_ms(3000);                                /* the keys are still down: they are the old mode's */
    CHECK(n_hit == a && n_on + 0u == n_off, "keys held over the mode change play in the new mode");
    CHECK(pm.held == 0, "keys held over the mode change count as held");
    pm_key(&pm, 4, 0);                           /* letting them go does nothing */
    pm_key(&pm, 9, 0);
    pm_key(&pm, 12, 0);
    CHECK(n_hit == a && off_unsounded == 0, "a stale key's release did something");
    pm_key(&pm, 4, 1);                           /* pressed again: the new mode */
    CHECK(n_hit == a + 1u, "a key pressed again after the change does not play");
    run_ms(1000);                                /* its repeat runs */
    pm_set_mode(&pm, PM_SYNTH);
    a = n_hit;
    run_ms(2000);
    CHECK(n_hit == a, "a drum repeat went on in SYNTH");
    pm_key(&pm, 4, 0);
    /* a synth-to-synth pet change touches neither the mode nor the beat nor the clock */
    pm_set_beat(&pm, 1);
    run_ms(500);
    step = pm.n_step;
    pm_set_pet(&pm, PM_LLAMA);
    CHECK(pm.mode == PM_SYNTH && pm.beat == 1 && pm.n_step == step, "a pet change moved the mode, the beat or the clock");
    /* turning PET to Octopus enters DRUMS and cycles all 7 drum kits on SOUND; leaving returns to SYNTH */
    pm_set_pet(&pm, PM_OCTOPUS);
    CHECK(pm.mode == PM_DRUMS && pm.knob[PM_K_SOUND] == 0, "Octopus did not enter DRUMS at kit 0");
    pm_set_knob(&pm, PM_K_SOUND, 6);
    CHECK(pm.knob[PM_K_SOUND] == 6, "Octopus kit 6 clamped wrongly: %d", pm.knob[PM_K_SOUND]);
    pm_set_knob(&pm, PM_K_SOUND, 7);
    CHECK(pm.knob[PM_K_SOUND] == 0, "Octopus kit did not wrap from 7 to 0: %d", pm.knob[PM_K_SOUND]);
    pm_set_pet(&pm, PM_CAT);
    CHECK(pm.mode == PM_SYNTH && pm.knob[PM_K_SOUND] == 4, "leaving Octopus did not return to SYNTH");
    /* the scales: the pentatonic unchanged, the makams on D with their degrees (key 0 = white 0, key 2 =
     * white 1, key 4 = white 2, key 12 = white 7) */
    pm_set_beat(&pm, 0);
    pm_set_scale(&pm, PM_SC_PENT);
    CHECK(pm_key_note(&pm, 0) == 48u && pm_key_note(&pm, 2) == 50u && pm_key_note(&pm, 4) == 52u
          && pm_key_note(&pm, 12) == 64u, "the pentatonic moved under the scales");
    pm_set_scale(&pm, PM_SC_HICAZ);
    CHECK(pm_key_note(&pm, 0) == 50u && pm_key_note(&pm, 2) == 51u && pm_key_note(&pm, 4) == 54u
          && pm_key_note(&pm, 12) == 62u, "Hicaz degrees wrong: %u %u %u %u", pm_key_note(&pm, 0),
          pm_key_note(&pm, 2), pm_key_note(&pm, 4), pm_key_note(&pm, 12));
    pm_set_scale(&pm, PM_SC_RAST);
    CHECK(pm_key_note(&pm, 0) == 50u && pm_key_note(&pm, 2) == 52u && pm_key_note(&pm, 4) == 54u
          && pm_key_note(&pm, 12) == 62u, "Rast degrees wrong");
    pm_set_scale(&pm, PM_SC_USSAK);
    CHECK(pm_key_note(&pm, 0) == 50u && pm_key_note(&pm, 2) == 52u && pm_key_note(&pm, 4) == 53u
          && pm_key_note(&pm, 12) == 62u, "Ussak degrees wrong");
    /* a scale change while a key is held must not strand its note: the release lets go the PRESSED note */
    pm_set_scale(&pm, PM_SC_PENT);
    pm_key(&pm, 0, 1);                             /* white 0: C3 (48) in the pentatonic */
    CHECK(pm_notes_on(&pm) == 1u && pm.cnt[48] == 1u, "the press did not sound C3");
    pm_set_scale(&pm, PM_SC_HICAZ);                /* the same key is D3 (50) now */
    pm_key(&pm, 0, 0);
    CHECK(pm_notes_on(&pm) == 0u && pm.cnt[48] == 0u && pm.cnt[50] == 0u,
          "a scale change while held stranded a note (on %u, cnt48 %u cnt50 %u)", pm_notes_on(&pm),
          pm.cnt[48], pm.cnt[50]);
    pm_set_scale(&pm, PM_SC_PENT);
    /* stop and start, quickly and often */
    for (a = 0; a < 50u; a++) {
        pm_set_beat(&pm, 0);
        run_ms(7);
        pm_set_beat(&pm, 1);
        CHECK(pm.step == 0, "a restart did not begin the groove");
        run_ms(13);
    }
    pm_set_beat(&pm, 0);
    pm_panic(&pm);
    CHECK(nsounding() == 0 && pm_notes_on(&pm) == 0, "notes on after a panic");
}

/* a small child at the panel: random keys, buttons and knobs for a long time, then hands off */
static void test_mash(void)
{
    uint32_t i, seed = 0x504D4631u, worst = 0;
    printf("random playing: 400000 actions, then hands off\n");
    reset();
    for (i = 0; i < 400000u; i++) {
        uint32_t r, op;
        seed = seed * 1664525u + 1013904223u;
        r = seed >> 8;
        op = r % 100u;
        if (op < 60u)
            pm_key(&pm, (r >> 8) % PM_NKEY, (r >> 16) & 1u);
        else if (op < 64u)
            pm_set_mode(&pm, (r >> 8) & 1u);
        else if (op < 67u) {
            step_hits = 0;                       /* (BEAT on is a step of its own: the groove's first, now) */
            step_lane_mask = 0;
            step_clicks = 0;
            pm_set_beat(&pm, (r >> 8) & 1u);
        }
        else if (op < 70u)
            pm_set_pet(&pm, (r >> 8) % PM_NPET);
        else if (op < 74u)
            pm_set_knob(&pm, (r >> 8) % PM_NKNOB, (int32_t)((r >> 12) % 40u) - 20);
        else if (op < 78u)
            pm_set_style(&pm, (r >> 8) % PM_NSTYLE);
        else if (op == 78u)
            pm_home(&pm);
        else {
            uint32_t s0 = pm.n_step;
            step_hits = 0;
            step_lane_mask = 0;
            step_clicks = 0;
            pm_tick(&pm, 32u * (1u + (r >> 8) % 6u));
            CHECK(pm.n_step - s0 <= 1u, "two steps in a tick");
        }
        if (nsounding() > worst)
            worst = nsounding();
        if (pm.mode == PM_DRUMS)
            CHECK(nsounding() == 0, "a synth note on in DRUMS at action %u", i);
    }
    /* the repeat sounds only while no key is held (a press yields it at once), so the worst is the keys'
     * bound or a repeat chord; the repeat caps itself at PM_REP_VOICES */
    CHECK(worst <= PM_MAX_HELD + 1u || worst <= PM_REP_VOICES, "%u notes on at once", worst);
    CHECK(step_hits_max <= PM_STEP_HITS, "%u pattern and repeat hits in a step", step_hits_max);
    CHECK(lane_twice == 0, "a sound hit twice in a step");
    CHECK(click_twice == 0, "two clicks in one step");
    CHECK(off_unsounded == 0, "%u note-offs for notes that were not on", off_unsounded);
    for (i = 0; i < PM_NKEY; i++)
        pm_key(&pm, i, 0);
    pm_set_beat(&pm, 0);
    {
        uint32_t a = n_hit;
        run_ms(3000);
        /* hands off: the repeat may fire after the pause and sing the last phrase back; wait it out */
        run_ms(PM_REP_SPAN + 3000u);
        CHECK(nsounding() == 0 && pm_notes_on(&pm) == 0, "%u notes stuck after random playing", nsounding());
        CHECK(n_hit == a, "%u hits with nothing held and the beat off", n_hit - a);
        CHECK(pm.held == 0 && pm.voiced == 0 && pm.sounded == 0 && pm.norder == 0, "a key still held with every key up");
        CHECK(pm.qp_n == 0 && pm.qoff_n == 0, "presses still waiting for the grid");
        CHECK(!pm.rep_playing && pm.rep_n == 0, "the repeat still running or holding a phrase");
    }
    printf("  (most notes on at once %u, most pattern + repeat hits in a step %u, %u note-ons, %u hits)\n", worst,
           step_hits_max, n_on, n_hit);
}

/* long sessions: the saturating and wrapping counters */
static void test_long(void)
{
    uint32_t i, a;
    printf("a key held past its age counter's limit (6.8 hours), the clock running\n");
    reset();
    pm_set_mode(&pm, PM_DRUMS);
    pm_key(&pm, 0, 1);
    pm.age[0] = PM_AGE_MAX - 100u;
    pm.n_step = 0xFFFFFFF0u;
    for (i = 0; i < PM_NLANE; i++)
        pm.lane_hits[i] = 250;
    a = hit_src[PM_SRC_REPEAT];
    run_ms(5000);
    CHECK(pm.age[0] >= PM_AGE_MAX - 100u && pm.age[0] <= PM_AGE_MAX + 64u, "a held key's age ran away");
    CHECK(hit_src[PM_SRC_REPEAT] - a >= 8u, "the repeat stopped after a long hold");
    pm_key(&pm, 0, 0);
    pm_set_mode(&pm, PM_SYNTH);
    pm_key(&pm, 2, 1);
    pm_key(&pm, 5, 1);
    pm.multi_age = PM_AGE_MAX - 10u;
    run_ms(3000);
    CHECK(pm.multi_age <= PM_AGE_MAX + 64u, "the bloom's hold time ran away");
    pm_key(&pm, 2, 0);
    pm_key(&pm, 5, 0);
    run_ms(1000);
    CHECK(nsounding() == 0, "a note stuck after a long hold");
}

int main(void)
{
    test_synth_keys();
    test_synth_bounds();
    test_phrase();
    test_song();
    test_tune();
    test_strum();
    test_drum_keys();
    test_beat();
    test_click();
    test_grooves();
    test_quant();
    test_gridrep();
    test_gridphase();
    test_knobs();
    test_transitions();
    test_mash();
    test_long();
    printf("%s: %d checks, %d failed\n", fails ? "FAIL" : "PASS", checks, fails);
    return fails != 0;
}
