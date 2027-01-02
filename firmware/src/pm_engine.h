/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* PurpleMonkey FM-1: the musical engine (docs/PURPLEMONKEY.md). Plain C with no hardware and no Felucca names in it:
 * the 27 keys, the mode, the beat and the knobs go in, notes and drum hits come out through pm_out_t. The firmware
 * runs it in the audio ISR (pm_out.c: pm_tick at the top of every block); tests/pm_engine_test.c runs it on a host.
 *
 *   SYNTH  a key plays its note of a pentatonic scale (white keys rising, a black key the note of the white key left
 *          of it) at once — with the beat on, a press within PM_QUANT_MS before a sixteenth waits for that
 *          sixteenth (a light snap to the grid; every other press sounds at once). Two or more keys held for
 *          PM_PHRASE_MS open a bass an octave under the lowest held note (the bloom: a drone under the fingers,
 *          nothing plays itself over them). When the playing stops for PM_REPEAT_WAIT the pet sings back what it
 *          just heard, softly (the repeat: it yields at once to any new press, and sings once) — with the phrase's
 *          own timing, or, with the beat on, on the grid: a phrase played with the beat on starts on the same beat
 *          of the two-bar pattern it was played on (the next boundary at that position, within two bars) and keeps
 *          its exact grid rhythm, riding the step clock (BOUNCE's swing included); a phrase played with the beat
 *          off starts on the next sixteenth, each note snapped to its nearest.
 *   SONG   with the beat on, a chord a bar goes round (PM_PROG: the pet's own four bars of I, IV, V, vi), and a
 *          bass note plays its root on beats 1 and 3: every key of the scale fits whatever bar it lands in
 *   STYLE  what the keys are in SYNTH (pm_set_style): KEYS as above; TUNE: any key plays the next note of a
 *          nursery tune (PM_TUNE: mash one key and the whole melody comes out; hold a key and it plays on by
 *          itself at SPEED; the high keys an octave up; the song's bass follows the tune's own chords). The pet
 *          and the world pick three tunes (pm_tune_of); TUNE again steps to the next. TALK: a key says its
 *          letter (out->say: pm_speech.c), the last key "yay"; no notes. STRUM: the white keys are the strings
 *          of a chord harp — each press plucks the chord tone nearest the key's own pitch (pm_strum.c: the
 *          pet's own chord, voiced after FoMni), so a finger running across the keys strums it upward
 *   DRUMS  a key hits its sound of a small kit at once (the same light snap to the grid while the beat plays);
 *          held past PM_REPEAT_MS it repeats on the step clock with its lane's own rhythm (kick on the beats,
 *          snare on 2 and 4, hats between ..), so several held keys make a groove, not a roll
 *   BEAT   a backing on the same clock, in either mode; BOUNCE swings the clock, SPEED is its tempo. In SYNTH it
 *          is one of the pet's PM_NGROOVE grooves (the PATTERN knob picks the groove, BUSY how much of it plays);
 *          in DRUMS it is a click track — one voice (CLICK) playing a rhythm (PATTERN: STEADY, ROCK, LATIN, FOLK),
 *          or BREAK / DEEP / EIGHT, the octopus's three grooves at full density
 * Bounds: at most PM_MAX_HELD synth notes sound from the keys (plus the bloom's bass), the repeat sounds at most
 * PM_REP_VOICES notes at once and only while no key is held, a lane hits once a step whatever asks for it, at most
 * PM_STEP_HITS hits a step (the click track's one hit a step sits outside those caps), at most PM_QPEND presses
 * wait for the next sixteenth and at most PM_QOFF_MAX of their short notes sound at once; every counter saturates
 * or wraps safely. */
#ifndef PM_ENGINE_H
#define PM_ENGINE_H
#include <stdint.h>

#define PM_NKEY 27u
#define PM_FS 44100u
#define PM_NSTEP 32u             /* the pattern: two bars of sixteenths */
#define PM_MAX_HELD 5u           /* synth notes sounding from held keys (+ the bloom's bass: 6) */
#define PM_STEP_HITS 5u          /* drum hits a step, the backing pattern's and the repeats' together */
#define PM_PHRASE_MS 500u        /* two or more keys held this long: the bloom's bass opens */
#define PM_REPEAT_MS 280u        /* a drum key held this long: its repeat */
#define PM_NPRESET 70u           /* the sounds (tools/gen_pm_patches.py): nine groups of four — six pets
                                   * (the pet's own first) + the VA group (engine 13, PM_PRESET_VA) + the
                                   * drones + the ladder (engine 14, PM_PRESET_MOOG) — then the dad's hidden
                                   * stash of PM_NDAD_PRESETS classic timbres (PM_DAD_PRESET_HOME..) */
#define PM_NDAD_PRESETS 34u      /* the dad's hidden stash: his piano first, then thirty-three classic timbres */
#define PM_DAD_PRESET_HOME 36u   /* where his stash starts in the bank (after the nine groups of four) */
#define PM_NWORLD 13u            /* the environments (pm_ui.c PM_WORLDS): night, sea, balloons, space, meadow, snow,
                                  * canyon, candy, jungle, storm, spooky, circus, radio */
#define PM_REP_VEL 46u           /* the repeat's velocity (a key's is 104 .. 76) */
#define PM_REPEAT_WAIT 2000u     /* ms of quiet after the last key before the pet sings the phrase back */
#define PM_REP_N 16u             /* the notes the repeat remembers (older ones drop out) */
#define PM_REP_SPAN 8000u        /* ms: the phrase is only the last this long */
#define PM_REP_VOICES 8u         /* the repeat's notes sounding at once (the oldest lets go for a newer) */
#define PM_GSTEP_NONE 0xFFFFFFFFu /* a phrase note recorded with the beat off: no grid position */
#define PM_NGROOVE 3u            /* the grooves each pet has (the PATTERN knob in SYNTH while the beat plays) */
#define PM_QUANT_MS 50u          /* with the beat on, a press this close before a sixteenth waits for it */
#define PM_QPEND 8u              /* presses waiting for the next sixteenth (the rest sound at once) */
#define PM_QOFF_MAX 2u           /* short notes of presses released before their sixteenth, sounding at once */

enum { PM_SYNTH, PM_DRUMS };
enum { PM_MONKEY, PM_CAT, PM_DOG, PM_LLAMA, PM_BIRD, PM_STORK, PM_FROG, PM_OWL, PM_TURTLE, PM_OCTOPUS, PM_DAD, PM_NPET };   /* append only; PM_DAD is the hidden easter-egg pet (long-press HOME), skipped by the PET knob */
#define PM_NKIT 7u                           /* synthesised drum kits (VINTAGE, LATIN, 808, JAZZ, JUNGLE, DARBUKA, TOYBOX) */
/* the DRUMS backing track's click voices (pm_out.c's PM_CLICK_KIT, one fixed sound each, at the lanes of
 * pm_engine.c's PM_CLICK_LANE) and its patterns (pm_engine.c's PM_CLICK_STEPS; BREAK .. EIGHT are no strings:
 * the octopus's own PM_NGROOVE grooves at full density) */
enum { PM_CLICK_METRONOME, PM_CLICK_BEEP, PM_CLICK_CLAVE, PM_CLICK_COWBELL, PM_CLICK_RIM, PM_NCLICK };   /* append only */
enum { PM_PAT_STEADY, PM_PAT_ROCK, PM_PAT_LATIN, PM_PAT_FOLK, PM_PAT_BREAK, PM_PAT_BREAK2, PM_PAT_BREAK3, PM_NPAT };   /* append only */
#define pm_is_drum_pet(pet) (((pet) % PM_NPET) == PM_OCTOPUS)
#define pm_is_dad_pet(pet) (((pet) % PM_NPET) == PM_DAD)   /* the hidden easter-egg pet: his own stash, 12-TONE default */
extern uint8_t pm_startup_pet;               /* the power-on pet (pm_ui.c picks it from ADC noise; pm_init reads it) */
enum { PM_SRC_KEY, PM_SRC_REPEAT, PM_SRC_BEAT, PM_SRC_CLICK };      /* who asked for a drum hit (CLICK: the DRUMS
                                                                     * backing track's click voice) */
/* the kit's sounds (pm_drum_synth.c's lanes, tools/gen_drumkits.py LANES) */
enum { PM_L_KICK, PM_L_SNARE, PM_L_CLAP, PM_L_CHH, PM_L_OHH, PM_L_TOMLO, PM_L_TOMHI, PM_L_CRASH, PM_L_RIDE,
       PM_L_SHAKER, PM_L_CONGA, PM_L_RIM, PM_L_COWBELL, PM_L_CLAVE, PM_L_KICK2, PM_L_SNARE2, PM_NLANE };

/* the knobs: detents within a bounded range, the middle of it the familiar setting (HOME). The four KNOBs are
 * SPEED, CLICK, BOUNCE and SQUISH in DRUMS (PATTERN in SQUISH's place while the beat plays) and TONE .. LENGTH in
 * SYNTH (the UI's map; while the beat plays there: SPEED, the groove's PATTERN, BOUNCE and BUSY); SOUND (PRESETS)
 * picks the preset — each pet wraps within its own four, the dad within his PM_NDAD_PRESETS stash — WORLD
 * (ALGORITHM) the environment, both round and round (wrap): their HOME is the pet's own, not PM_KNOB's def.
 * CLICK, PATTERN and GROOVE wrap too */
enum { PM_K_SPEED, PM_K_BUSY, PM_K_BOUNCE, PM_K_SQUISH, PM_K_SOUND, PM_K_TONE, PM_K_WOBBLE, PM_K_SPACE, PM_K_LENGTH,
       PM_K_WORLD, PM_K_CLICK, PM_K_PATTERN, PM_K_GROOVE, PM_NKNOB };
typedef struct { int8_t min, max, def, wrap; } pm_knob_t;
extern const pm_knob_t PM_KNOB[PM_NKNOB];
#define pm_preset_home(pet) (pm_is_drum_pet(pet) ? 0u : pm_is_dad_pet(pet) ? PM_DAD_PRESET_HOME : ((uint32_t)((pet) % PM_NPET) * 4u))
extern const uint8_t PM_WORLD_HOME[PM_NPET];   /* pm_engine.c: Monkey MEADOW, Cat NIGHT, Dog BALLOONS, Llama SPACE,
                                                 * Bird, Stork and Frog MEADOW (shared) */
#define pm_world_home(pet) (PM_WORLD_HOME[(pet) % PM_NPET])
int32_t pm_knob_def(uint32_t id, uint32_t pet);       /* a knob's HOME setting for this pet */
enum { PM_ST_KEYS, PM_ST_TUNE, PM_ST_TALK, PM_ST_STRUM, PM_NSTYLE };   /* append only: saved settings keep the old values */
/* the scales (pm_engine.c PM_SCALES): the white keys climb them from the root, a black key plays the white
 * key left of it. PM_SC_PENT is today's C pentatonic, note for note; the makams sit on D, and their cents
 * are the sound layer's, per preset (PM_PRESET_FINE in pm_fm6.h, applied at note-on by voice.c). */
enum { PM_SC_PENT, PM_SC_HICAZ, PM_SC_RAST, PM_SC_USSAK, PM_NSCALE };
typedef struct { uint8_t root, n, deg[7]; } pm_scale_t;   /* root: semitones above C; deg: semitones above the root */
extern const pm_scale_t PM_SCALES[PM_NSCALE];
/* a nursery tune: notes (MIDI, in C), each its length in sixteenths and the chord root under it (semitones above C) */
typedef struct { uint8_t note, len, root; } pm_tnote_t;
typedef struct { const char *name; uint8_t n; const pm_tnote_t *note; } pm_tune_t;
#define PM_NTUNE 12u
extern const pm_tune_t PM_TUNE[PM_NTUNE];
#define PM_PET_TUNES 3u          /* a pet in a world has three of them (pm_tune_of): TUNE again steps to the next */
uint32_t pm_tune_of(uint32_t pet, uint32_t world, uint32_t i);   /* which tune: pet, world, 0 .. PM_PET_TUNES - 1 */

typedef struct {
    void (*note_on)(void *ud, uint8_t note, uint8_t vel);
    void (*note_off)(void *ud, uint8_t note);
    void (*drum)(void *ud, uint8_t lane, int8_t semi, uint8_t vel, uint8_t src);
    void (*say)(void *ud, uint8_t word);                 /* TALK: a key's letter (0 .. 25 = A .. Z, 26 = yay); may be 0 */
} pm_out_t;

/* one note of the repeat's phrase: the key it came from (its release closes the entry), the note, its press
 * and release in t_samples (the release clamped to a singable length), and the note's nearest sixteenth on the
 * clock when it was played (PM_GSTEP_NONE: the beat was off — the repeat then snaps from the timings) */
typedef struct { uint8_t key, note; uint32_t on, off, gstep; } pm_rep_note_t;

/* a press waiting for the next sixteenth (the light snap): a synth key's note or a drum hit, fired by pm_step */
typedef struct { uint8_t key, note, vel, lane; int8_t semi; uint8_t drum; } pm_qpend_t;

typedef struct {
    const pm_out_t *out;
    void *ud;
    /* what the player set */
    uint8_t mode, pet, beat, style, scale, chrom;
    int8_t knob[PM_NKNOB];
    /* the keys */
    uint32_t held;               /* bit k: key k is down and plays in this mode (pressed since the mode began) */
    uint32_t age[PM_NKEY];       /* samples since it went down, saturating */
    uint8_t order[PM_NKEY];      /* the held keys, oldest first */
    uint8_t norder;
    /* the synth's notes */
    uint8_t cnt[128];            /* who sounds a note: keys, the bloom's bass and the repeat (off at 0) */
    uint32_t voiced;             /* bit k: key k's note is on */
    uint32_t sounded;            /* bit k: key k's note_on has fired (a press waiting for the grid has not yet) */
    uint8_t knote[PM_NKEY];      /* the note each key pressed (pm_key_note at the press): a release or an
                                  * eviction lets go THAT note, even if the scale changed while held */
    uint8_t snote[PM_NKEY];      /* the note key k actually has sounding (when sounded's bit is set) — knote can
                                  * move on to a newer press while an older queued note still sounds */
    uint32_t multi_age;          /* samples with two or more keys held, saturating */
    uint8_t ph_bass;             /* the bass: the bloom's (the lowest held note an octave down, while the keys stay) or,
                                  * with the beat on, the song's (the bar's chord root on beats 1 and 3); 0 = none */
    uint8_t bass_song;           /* 1: ph_bass is the song's */
    uint8_t bar;                 /* bars since the beat began (the chord: PM_PROG[pet][bar % 4]) */
    /* the repeat: what the keys played lately, sung back after PM_REPEAT_WAIT of quiet — with its own timing,
     * or on the step clock's grid while the beat plays */
    pm_rep_note_t rep[PM_REP_N]; /* the phrase, in played order (the oldest drops out) */
    uint8_t rep_n, rep_i;        /* how many are recorded, the next to sound */
    uint32_t rep_idle;           /* samples since the last press, and while no key is held (saturating) */
    uint8_t rep_playing, rep_nsnd;/* the repeat sounding; how many of its notes are on */
    uint32_t rep_t0, rep_base;   /* t_samples the repeat began; the phrase's first onset */
    uint8_t rep_grid;            /* 1: riding the step clock (the beat was on at the start) */
    uint32_t rep_nstep0;         /* the n_step of the phrase's first grid step */
    uint32_t rep_step;           /* a straight sixteenth in samples at the start's tempo */
    uint16_t rep_q[PM_REP_N];    /* each note's onset in sixteenths from the phrase's first: the recorded grid
                                  * offset, or the nearest sixteenth (a phrase played with the beat off) */
    uint8_t rep_snd[PM_REP_VOICES];       /* the repeat's sounding notes, oldest first */
    uint32_t rep_snd_off[PM_REP_VOICES];  /* .. their note-offs, in samples since the repeat began */
    /* presses waiting for the next sixteenth (the light snap while the beat plays), and the short notes of
     * the ones released before their sixteenth came */
    pm_qpend_t qp[PM_QPEND];
    uint8_t qp_n;
    uint8_t qoff_note[PM_QOFF_MAX];
    uint32_t qoff_at[PM_QOFF_MAX];
    uint8_t qoff_n;
    /* the tune (TUNE style) */
    uint8_t tune_i, tune_pos;    /* which of the pet's tunes, where in it */
    uint8_t song_note;           /* the tune note sounding, 0 = none */
    uint32_t song_left;          /* samples until it ends */
    uint8_t song_root;           /* the chord root under the last tune note (the song's bass follows it) */
    uint32_t t_samples;          /* samples since power-on (wraps) */
    /* the clock */
    uint32_t pos;                /* into the step, in samples x BPM (a step: PM_FS * 15 of them, swung) */
    uint8_t step;                /* 0..PM_NSTEP-1: the step sounding */
    uint8_t busy;                /* BUSY as the pattern plays it (taken at each beat) */
    uint8_t click, pat;          /* the click track's voice and pattern as they play (taken at each beat) */
    uint8_t groove;              /* the pet's groove as it plays (taken at each beat) */
    uint8_t lane_rr[PM_NLANE];   /* a lane with several held keys: which plays next */
    /* what happened, for whoever looks (the UI's snapshot, the tests): counters that wrap */
    uint32_t n_note_on, n_note_off, n_drum, n_step, n_say;
    uint8_t last_note, last_say;
    uint8_t lane_hits[PM_NLANE];
} pm_t;

void pm_init(pm_t *pm, const pm_out_t *out, void *ud);
void pm_key(pm_t *pm, uint32_t key, int down);        /* key 0 (F3) .. 26 (G5) */
void pm_set_mode(pm_t *pm, uint32_t mode);            /* the old mode's notes and repeats end; held keys wait for a new press */
void pm_set_beat(pm_t *pm, int on);                   /* on: the pattern from its first step, now */
void pm_set_pet(pm_t *pm, uint32_t pet);              /* (the sounds are the caller's; mode, beat, clock and WORLD stay; SOUND
                                                       * goes to the pet's own) */
void pm_set_scale(pm_t *pm, uint32_t scale);          /* PM_SC_*: the white keys' scale (the caller follows the preset) */
void pm_set_chrom(pm_t *pm, int on);                  /* 1: 12-tone chromatic (F3 = 53 .. G5 = 79), 0: the pet's scale */
void pm_set_style(pm_t *pm, uint32_t style);          /* PM_ST_*: what the keys do in SYNTH (held keys let go); TUNE
                                                       * while in TUNE: the next of the pet's tunes here */
void pm_set_knob(pm_t *pm, uint32_t id, int32_t v);   /* clamped to its range */
void pm_home(pm_t *pm);                               /* every knob but WORLD to its default; mode, pet, beat and clock stay */
void pm_panic(pm_t *pm);                              /* every note off, every key forgotten */
void pm_tick(pm_t *pm, uint32_t nsamples);            /* the clock: nsamples of audio went by */

uint32_t pm_bpm(const pm_t *pm);
uint32_t pm_key_note(const pm_t *pm, uint32_t key);   /* the synth note of a key */
uint32_t pm_white_key(uint32_t k);                    /* a key's white-key number (F3 = 0 .. G5 = 15); a black key: the white key left of it */
uint32_t pm_strum_note(const pm_t *pm, uint32_t key); /* the STRUM style's note of a key (pm_strum.c: the pet's chord, voiced after FoMni) */
uint32_t pm_key_lane(uint32_t key, int32_t *semi);    /* the drum sound of a key */
uint32_t pm_notes_on(const pm_t *pm);                 /* notes the engine holds on (0 after every release) */
uint32_t pm_chord_root(const pm_t *pm);               /* the bar's chord root, semitones above C (0 C, 5 F, 7 G, 9 A) */
const pm_tune_t *pm_tune(const pm_t *pm);             /* the tune the pet is on (TUNE style) */
#endif
