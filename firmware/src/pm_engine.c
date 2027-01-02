/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 PurpleMonkey FM-1 contributors */
/* PurpleMonkey FM-1: the musical engine (pm_engine.h has the rules). */
#include "pm_engine.h"
#include "pm_strum.c"                           /* the STRUM style's voicing (a credited FoMni port; unity build) */

#define PM_STEP_UNITS (PM_FS * 15u)                    /* a straight sixteenth, in samples x BPM */
#define PM_MS(ms) ((ms) * (PM_FS / 100u) / 10u)        /* ms -> samples */
#define PM_AGE_MAX 0x40000000u
#define PM_REP_MIN PM_MS(120u)                         /* a repeated note sounds at least this long */
#define PM_REP_MAX PM_MS(600u)                         /* .. at most this long */
static uint32_t pm_step_len(const pm_t *pm, uint32_t step);

/* SPEED: 72 .. 136 BPM around 104. BUSY: the SYNTH groove's level 1 .. 7. BOUNCE: straight .. a 2 : 1 shuffle.
 * CLICK, PATTERN: the DRUMS backing track's voice and rhythm (the click track; BREAK .. EIGHT are the octopus's
 * own grooves). GROOVE: the pet's groove in SYNTH while the beat plays. SQUISH, SOUND, TONE, WOBBLE, SPACE,
 * LENGTH: the sounds' (pm_out.c, pm_drum_synth.c, pm_sound.c); WORLD the screen's (pm_ui.c); kept here so HOME
 * and the UI have one place. SOUND's and WORLD's def are stand-ins: their HOME is the pet's own (pm_knob_def),
 * and they wrap round */
const pm_knob_t PM_KNOB[PM_NKNOB] = {{-8, 8, 0, 0}, {0, 6, 2, 0}, {0, 8, 0, 0}, {-8, 8, 0, 0}, {0, PM_NPRESET - 1, 4, 1},
                                     {-8, 8, 0, 0}, {0, 8, 0, 0}, {-8, 8, 0, 0}, {-8, 8, 0, 0}, {0, PM_NWORLD - 1, 0, 1},
                                     {0, PM_NCLICK - 1, 0, 1}, {0, PM_NPAT - 1, 0, 1}, {0, PM_NGROOVE - 1, 0, 1}};
const uint8_t PM_WORLD_HOME[PM_NPET] = {[PM_MONKEY] = 4, [PM_CAT] = 0, [PM_DOG] = 2, [PM_LLAMA] = 3, [PM_BIRD] = 4,
    [PM_STORK] = 4, [PM_FROG] = 8, [PM_OWL] = 3, [PM_TURTLE] = 4, [PM_OCTOPUS] = 1, [PM_DAD] = 0};   /* octopus in SEA, the dad in dry NIGHT */
uint8_t pm_startup_pet = PM_CAT;       /* the power-on pet; pm_ui_init picks it from ADC noise before pm_out_init */

/* the scales: the white keys climb them from the root (pm_key_note). The makams sit on D so one tonic drone
 * (PM_PROG's root 2) serves all three; their cents are per preset in the sound layer (PM_PRESET_FINE), not
 * here — the engine only chooses which note, the map retunes it by semitone class at note-on. */
const pm_scale_t PM_SCALES[PM_NSCALE] = {
    [PM_SC_PENT]  = {0, 5, {0, 2, 4, 7, 9}},            /* C pentatonic: today's mapping, note for note */
    [PM_SC_HICAZ] = {2, 7, {0, 1, 4, 5, 7, 8, 10}},     /* D Eb F# G A Bb C */
    [PM_SC_RAST]  = {2, 7, {0, 2, 4, 5, 7, 9, 11}},     /* D E F# G A B C# */
    [PM_SC_USSAK] = {2, 7, {0, 2, 3, 5, 7, 8, 10}},     /* D E F G A Bb C */
};

void pm_set_scale(pm_t *pm, uint32_t scale)
{
    pm->scale = (uint8_t)(scale % PM_NSCALE);
}

void pm_set_chrom(pm_t *pm, int on)
{
    pm->chrom = (uint8_t)(on != 0);
}

int32_t pm_knob_def(uint32_t id, uint32_t pet)
{
    return id == PM_K_SOUND ? (int32_t)pm_preset_home(pet) : id == PM_K_WORLD ? (int32_t)pm_world_home(pet) : id < PM_NKNOB ? PM_KNOB[id].def : 0;
}

/* the nursery tunes (TUNE style), in C: public-domain melodies. C4 = 60; q = 4 sixteenths */
#define Q 4
#define E 2
#define H 8
#define C4 60
#define D4 62
#define E4 64
#define F4 65
#define G4 67
#define A4 69
#define B4 71
#define C5 72
#define G3 55
static const pm_tnote_t T_TWINKLE[] = {
    {C4, Q, 0}, {C4, Q, 0}, {G4, Q, 0}, {G4, Q, 0}, {A4, Q, 5}, {A4, Q, 5}, {G4, H, 0},
    {F4, Q, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {D4, Q, 7}, {D4, Q, 7}, {C4, H, 0},
    {G4, Q, 0}, {G4, Q, 0}, {F4, Q, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {D4, H, 7},
    {G4, Q, 0}, {G4, Q, 0}, {F4, Q, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {D4, H, 7},
    {C4, Q, 0}, {C4, Q, 0}, {G4, Q, 0}, {G4, Q, 0}, {A4, Q, 5}, {A4, Q, 5}, {G4, H, 0},
    {F4, Q, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {D4, Q, 7}, {D4, Q, 7}, {C4, H, 0}};
static const pm_tnote_t T_MARY[] = {
    {E4, Q, 0}, {D4, Q, 0}, {C4, Q, 0}, {D4, Q, 0}, {E4, Q, 0}, {E4, Q, 0}, {E4, H, 0},
    {D4, Q, 7}, {D4, Q, 7}, {D4, H, 7}, {E4, Q, 0}, {G4, Q, 0}, {G4, H, 0},
    {E4, Q, 0}, {D4, Q, 0}, {C4, Q, 0}, {D4, Q, 0}, {E4, Q, 0}, {E4, Q, 0}, {E4, Q, 0}, {E4, Q, 0},
    {D4, Q, 7}, {D4, Q, 7}, {E4, Q, 7}, {D4, Q, 7}, {C4, H, 0}};
static const pm_tnote_t T_ROW[] = {
    {C4, Q + E, 0}, {C4, Q + E, 0}, {C4, Q, 0}, {D4, E, 0}, {E4, Q + E, 0},
    {E4, Q, 0}, {D4, E, 0}, {E4, Q, 0}, {F4, E, 0}, {G4, H, 0},
    {C5, E, 0}, {C5, E, 0}, {C5, E, 0}, {G4, E, 0}, {G4, E, 0}, {G4, E, 0}, {E4, E, 0}, {E4, E, 0}, {E4, E, 0}, {C4, E, 0}, {C4, E, 0}, {C4, E, 0},
    {G4, Q, 7}, {F4, E, 7}, {E4, Q, 0}, {D4, E, 7}, {C4, H, 0}};
static const pm_tnote_t T_FRERE[] = {
    {C4, Q, 0}, {D4, Q, 0}, {E4, Q, 0}, {C4, Q, 0}, {C4, Q, 0}, {D4, Q, 0}, {E4, Q, 0}, {C4, Q, 0},
    {E4, Q, 0}, {F4, Q, 5}, {G4, H, 7}, {E4, Q, 0}, {F4, Q, 5}, {G4, H, 7},
    {G4, E, 0}, {A4, E, 0}, {G4, E, 0}, {F4, E, 5}, {E4, Q, 0}, {C4, Q, 0},
    {G4, E, 0}, {A4, E, 0}, {G4, E, 0}, {F4, E, 5}, {E4, Q, 0}, {C4, Q, 0},
    {C4, Q, 0}, {G3, Q, 7}, {C4, H, 0}, {C4, Q, 0}, {G3, Q, 7}, {C4, H, 0}};
static const pm_tnote_t T_MACDONALD[] = {
    {C4, Q, 0}, {C4, Q, 0}, {C4, Q, 0}, {G3, Q, 7}, {A4, Q, 5}, {A4, Q, 5}, {G4, H, 0},
    {E4, Q, 0}, {E4, Q, 0}, {D4, Q, 7}, {D4, Q, 7}, {C4, H, 0},
    {G3, Q, 7}, {C4, Q, 0}, {C4, Q, 0}, {C4, Q, 0}, {G3, Q, 7}, {A4, Q, 5}, {A4, Q, 5}, {G4, H, 0},
    {E4, Q, 0}, {E4, Q, 0}, {D4, Q, 7}, {D4, Q, 7}, {C4, H, 0}};
#define B3 59
#define A3 57
static const pm_tnote_t T_LONDON[] = {
    {G4, Q + E, 0}, {A4, E, 0}, {G4, Q, 0}, {F4, Q, 5}, {E4, Q, 0}, {F4, Q, 5}, {G4, H, 0},
    {D4, Q, 7}, {E4, Q, 7}, {F4, H, 5}, {E4, Q, 0}, {F4, Q, 5}, {G4, H, 0},
    {G4, Q + E, 0}, {A4, E, 0}, {G4, Q, 0}, {F4, Q, 5}, {E4, Q, 0}, {F4, Q, 5}, {G4, H, 0},
    {D4, H, 7}, {G4, Q, 7}, {E4, Q, 0}, {C4, H, 0}};
static const pm_tnote_t T_HOTCROSS[] = {
    {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0}, {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0},
    {C4, E, 0}, {C4, E, 0}, {C4, E, 0}, {C4, E, 0}, {D4, E, 7}, {D4, E, 7}, {D4, E, 7}, {D4, E, 7},
    {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0}};
static const pm_tnote_t T_ITSY[] = {
    {G3, E, 0}, {C4, Q, 0}, {C4, E, 0}, {C4, Q, 0}, {D4, E, 7}, {E4, Q + E, 0}, {E4, Q + E, 0},
    {E4, Q, 0}, {D4, E, 7}, {C4, Q, 0}, {D4, E, 7}, {E4, Q, 0}, {C4, Q + E + E, 0},
    {E4, Q + E, 0}, {E4, Q, 0}, {F4, E, 5}, {G4, Q + E + E, 0}, {G4, Q, 0}, {F4, E, 5}, {E4, Q, 0}, {F4, E, 5}, {G4, Q + E + E, 0},
    {C4, Q + E, 0}, {C4, Q, 0}, {D4, E, 7}, {E4, Q + E + E, 0}, {E4, Q, 0}, {D4, E, 7}, {C4, Q, 0}, {D4, E, 7}, {E4, Q, 0}, {C4, H, 0}};
static const pm_tnote_t T_MICE[] = {
    {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0}, {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0},
    {G4, Q, 7}, {F4, E, 5}, {F4, E, 5}, {E4, H, 0}, {G4, Q, 7}, {F4, E, 5}, {F4, E, 5}, {E4, H, 0},
    {G4, E, 0}, {C5, E, 0}, {C5, E, 0}, {B4, E, 7}, {A4, E, 5}, {B4, E, 7}, {C5, E, 0}, {G4, E, 0}, {G4, E, 0},
    {E4, Q, 0}, {D4, Q, 7}, {C4, H, 0}};
static const pm_tnote_t T_ODE[] = {
    {E4, Q, 0}, {E4, Q, 0}, {F4, Q, 5}, {G4, Q, 0}, {G4, Q, 0}, {F4, Q, 5}, {E4, Q, 0}, {D4, Q, 7},
    {C4, Q, 0}, {C4, Q, 0}, {D4, Q, 7}, {E4, Q, 0}, {E4, Q + E, 0}, {D4, E, 7}, {D4, H, 7},
    {E4, Q, 0}, {E4, Q, 0}, {F4, Q, 5}, {G4, Q, 0}, {G4, Q, 0}, {F4, Q, 5}, {E4, Q, 0}, {D4, Q, 7},
    {C4, Q, 0}, {C4, Q, 0}, {D4, Q, 7}, {E4, Q, 0}, {D4, Q + E, 7}, {C4, E, 0}, {C4, H, 0}};
static const pm_tnote_t T_JINGLE[] = {
    {E4, Q, 0}, {E4, Q, 0}, {E4, H, 0}, {E4, Q, 0}, {E4, Q, 0}, {E4, H, 0},
    {E4, Q, 0}, {G4, Q, 0}, {C4, Q + E, 0}, {D4, E, 0}, {E4, H + H, 0},
    {F4, Q, 5}, {F4, Q, 5}, {F4, Q + E, 5}, {F4, E, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {E4, E, 0}, {E4, E, 0},
    {E4, Q, 0}, {D4, Q, 7}, {D4, Q, 7}, {E4, Q, 0}, {D4, H, 7}, {G4, H, 7},
    {E4, Q, 0}, {E4, Q, 0}, {E4, H, 0}, {E4, Q, 0}, {E4, Q, 0}, {E4, H, 0},
    {E4, Q, 0}, {G4, Q, 0}, {C4, Q + E, 0}, {D4, E, 0}, {E4, H + H, 0},
    {F4, Q, 5}, {F4, Q, 5}, {F4, Q + E, 5}, {F4, E, 5}, {F4, Q, 5}, {E4, Q, 0}, {E4, Q, 0}, {E4, E, 0}, {E4, E, 0},
    {G4, Q, 7}, {G4, Q, 7}, {F4, Q, 5}, {D4, Q, 7}, {C4, H + H, 0}};
static const pm_tnote_t T_SKIP[] = {
    {E4, Q, 0}, {E4, Q, 0}, {C4, Q, 0}, {C4, Q, 0}, {E4, Q, 0}, {E4, Q, 0}, {G4, H, 0},
    {D4, Q, 7}, {D4, Q, 7}, {B3, Q, 7}, {B3, Q, 7}, {D4, Q, 7}, {D4, Q, 7}, {G4, H, 7},
    {E4, Q, 0}, {E4, Q, 0}, {C4, Q, 0}, {C4, Q, 0}, {E4, Q, 0}, {E4, Q, 0}, {G4, H, 0},
    {D4, Q, 7}, {E4, Q, 7}, {F4, Q, 5}, {E4, Q, 7}, {D4, Q, 7}, {D4, Q, 7}, {C4, H, 0}};
#define TUNE(nm, t) {nm, (uint8_t)(sizeof t / sizeof t[0]), t}
const pm_tune_t PM_TUNE[PM_NTUNE] = {TUNE("TWINKLE", T_TWINKLE), TUNE("MARY", T_MARY), TUNE("ROW BOAT", T_ROW),
                                     TUNE("FRERE", T_FRERE), TUNE("MACDONALD", T_MACDONALD), TUNE("LONDON", T_LONDON),
                                     TUNE("HOT CROSS", T_HOTCROSS), TUNE("ITSY SPIDER", T_ITSY), TUNE("3 MICE", T_MICE),
                                     TUNE("ODE TO JOY", T_ODE), TUNE("JINGLE", T_JINGLE), TUNE("SKIP TO LOU", T_SKIP)};
/* a pet in a world: three tunes, four apart in the library, so neighbouring pets and worlds share few */
uint32_t pm_tune_of(uint32_t pet, uint32_t world, uint32_t i)
{
    return ((pet % PM_NPET) * 3u + (world % PM_NWORLD) * 5u + (i % PM_PET_TUNES) * 4u) % PM_NTUNE;
}
const pm_tune_t *pm_tune(const pm_t *pm) { return &PM_TUNE[pm_tune_of(pm->pet, (uint32_t)pm->knob[PM_K_WORLD], pm->tune_i)]; }

/* the song: a chord a bar, four bars round, the pet's own: the chords' roots as semitones above C (I 0, IV 5, V 7,
 * vi 9: every note of C major pentatonic fits each of them), and the bass note under each (C2 .. A2) */
static const uint8_t PM_PROG[PM_NPET][4] = {[PM_MONKEY] = {0, 5, 0, 7}, [PM_CAT] = {0, 9, 5, 7}, [PM_DOG] = {0, 7, 9, 5}, [PM_LLAMA] = {0, 5, 9, 5},
    [PM_BIRD] = {0, 7, 5, 7},                   /* the bird hops an airy, uplifting I..V..IV..V */
    [PM_STORK] = {2, 2, 2, 2},                 /* the stork drones its tonic D: makam is a melody over a drone */
    [PM_FROG] = {0, 5, 9, 7},                  /* the frog bounces I..IV..vi..V */
    [PM_OWL] = {9, 5, 0, 7},                   /* the owl opens on vi: a moody nocturnal progression */
    [PM_TURTLE] = {0, 0, 5, 5},                /* the turtle plods I..I..IV..IV, slow and steady */
    [PM_OCTOPUS] = {0, 5, 7, 0},              /* (octopus plays drums; unused in DRUMS mode) */
    [PM_DAD] = {0, 7, 9, 5}};                 /* the dad's anthem: I..V..vi..IV, the four-chord dad progression */
uint32_t pm_chord_root(const pm_t *pm)
{
    if (pm->style == PM_ST_TUNE)
        return pm->song_root;                         /* the tune's own chord */
    return PM_PROG[pm->pet % PM_NPET][pm->bar % 4u];
}

/* ------------------------------------------------------------ the keys --- */
/* a key's white-key number (F3 = 0 .. G5 = 15); a black key: the white key left of it */
uint32_t pm_white_key(uint32_t k)
{
    static const int8_t W[12] = {0, -1, 1, -1, 2, -1, 3, 4, -1, 5, -1, 6};   /* from F */
    int32_t i = W[k % 12u];
    if (i < 0)
        i = W[(k - 1u) % 12u];
    return (k / 12u) * 7u + (uint32_t)i;
}
/* SYNTH: the white keys climb the scale from its root (C3 pentatonic, D3 for the makams), or
 * 12-tone chromatic F3 (53) .. G5 (79) matching the printed keys when chrom is on */
uint32_t pm_key_note(const pm_t *pm, uint32_t key)
{
    const pm_scale_t *sc = &PM_SCALES[pm->scale % PM_NSCALE];
    uint32_t d;
    key %= PM_NKEY;
    if (pm->chrom)
        return 53u + key;
    d = pm_white_key(key);
    return (uint32_t)(48 + sc->root) + 12u * (d / sc->n) + sc->deg[d % sc->n];
}
/* DRUMS: nine sounds, three times over; the tuned ones a little higher each time */
static const struct { uint8_t lane; int8_t semi; } PM_DRUM_KEY[PM_NKEY] = {
    {PM_L_KICK, 0}, {PM_L_CHH, 0}, {PM_L_SNARE, 0}, {PM_L_TOMLO, 0}, {PM_L_RIM, 0}, {PM_L_TOMHI, 0},
    {PM_L_CONGA, 0}, {PM_L_SHAKER, 0}, {PM_L_COWBELL, 0},
    {PM_L_KICK2, 0}, {PM_L_CHH, 0}, {PM_L_SNARE2, 0}, {PM_L_TOMLO, 4}, {PM_L_CLAVE, 0}, {PM_L_TOMHI, 4},
    {PM_L_CONGA, 5}, {PM_L_OHH, 0}, {PM_L_COWBELL, 5},
    {PM_L_KICK, 0}, {PM_L_CHH, 0}, {PM_L_CLAP, 0}, {PM_L_TOMLO, 7}, {PM_L_RIM, 0}, {PM_L_TOMHI, 7},
    {PM_L_CONGA, 9}, {PM_L_SHAKER, 0}, {PM_L_RIDE, 0},
};
uint32_t pm_key_lane(uint32_t key, int32_t *semi)
{
    key %= PM_NKEY;
    if (semi)
        *semi = PM_DRUM_KEY[key].semi;
    return PM_DRUM_KEY[key].lane;
}
/* a held drum key repeats on these steps of the bar (bit s: sixteenth s) and at this velocity */
static const struct { uint16_t steps; uint8_t vel; } PM_REPEAT[PM_NLANE] = {
    [PM_L_KICK] = {0x1111, 96}, [PM_L_KICK2] = {0x1111, 96},          /* the beats */
    [PM_L_SNARE] = {0x1010, 88}, [PM_L_SNARE2] = {0x1010, 84}, [PM_L_CLAP] = {0x1010, 84},   /* 2 and 4 */
    [PM_L_CHH] = {0x4444, 70}, [PM_L_OHH] = {0x0404, 62},             /* the off-beats */
    [PM_L_TOMLO] = {0x4848, 84}, [PM_L_TOMHI] = {0x8480, 80},
    [PM_L_CONGA] = {0x2488, 78}, [PM_L_SHAKER] = {0xFFFF, 52},
    [PM_L_RIM] = {0x1449, 76}, [PM_L_CLAVE] = {0x1449, 76},           /* son clave */
    [PM_L_COWBELL] = {0x4141, 70}, [PM_L_RIDE] = {0x5151, 62}, [PM_L_CRASH] = {0x0001, 60},
};

/* ------------------------------------------------------- the patterns --- */
/* a pet's PM_NGROOVE backing grooves: two bars of sixteenths per sound; a digit is the BUSY level (1 .. 7) from
 * which that hit plays, '.' never. Level 1 is the anchor every level keeps (a kick on each bar's first beat);
 * an open hat comes after the closed one. Every groove carries each level 1 .. 7 at least once, so BUSY always
 * adds. The PATTERN knob in SYNTH (while the beat plays) picks the groove; in DRUMS, BREAK .. EIGHT play the
 * octopus's three grooves at full density */
typedef struct { uint8_t lane, vel; const char *steps; } pm_row_t;
#define PM_ROWS 6u
static const pm_row_t PM_PATTERN[PM_NPET][PM_NGROOVE][PM_ROWS] = {
    [PM_MONKEY] = {
        {   /* CLAVE: the original playful groove */
            {PM_L_KICK,    100, "1.....4.1.....4.1.....4.1...6.4."},
            {PM_L_SNARE,    88, "....1.......1.......1.......1..7"},
            {PM_L_CLAVE,    70, "2..2..2...2.2...2..2..2...2.2..."},
            {PM_L_CHH,      60, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    74, "...5.5...5.5..5....5.5...5.5.6.6"},
            {PM_L_COWBELL,  56, "7.......7.......7.......7...7..."},
        },
        {   /* BOUNCE: a skipping toy groove */
            {PM_L_KICK,    100, "1.....2.1.....2.1.....2.1...3.2."},
            {PM_L_SNARE,    88, "....1.......1.......1.......1..4"},
            {PM_L_CHH,      60, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    74, "...2.2...2.2..2....2.2...2.2.5.6"},
            {PM_L_SHAKER,   44, ".4.4.4.4.4.4.4.4.4.4.4.4.4.4.4.4"},
            {PM_L_COWBELL,  56, "7.......7.......7.......7...7..."},
        },
        {   /* CALL: jungle call and response */
            {PM_L_KICK,     96, "1.......1..2....1.......1..2.3.."},
            {PM_L_RIM,      78, "....1.......1.......1.......1..."},
            {PM_L_TOMHI,    68, "..4...4...4...4...4...4...4...4."},
            {PM_L_TOMLO,    72, "............5...............6..."},
            {PM_L_SHAKER,   50, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_CONGA,    70, ".....3.....3........3.....3.7..."},
        },
    },
    [PM_CAT] = {
        {   /* NIGHT: the original gentle groove */
            {PM_L_KICK,    100, "1.......1.4.....1.......1.4...6."},
            {PM_L_SNARE,    90, "....1.......1.......1.......1..7"},
            {PM_L_CHH,      62, "3.2.3.2.3.2.3.2.3.2.3.2.3.2.3.2."},
            {PM_L_SHAKER,   44, ".5.5.5.5.5.5.5.5.5.5.5.5.5.5.5.5"},
            {PM_L_CONGA,    72, "......6..6........6...6..6.6...."},
            {PM_L_OHH,      58, "..............7...............7."},
        },
        {   /* PURR: barely there, soft brushes and a heartbeat */
            {PM_L_KICK,     84, "1...............1..............."},
            {PM_L_SNARE,    40, "........1...............1......."},
            {PM_L_RIDE,     48, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   36, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_CHH,      44, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    58, "....4...5...6.......4...5...7..."},
        },
        {   /* POUNCE: the cat plays */
            {PM_L_KICK,     98, "1.....2...1..3..1.....2...1..3.."},
            {PM_L_CLAP,     84, "....1.......1.......1.......1..."},
            {PM_L_CHH,      62, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_TOMHI,    70, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    74, "...4.4...4.4..4....4.4...4.4.5.5"},
            {PM_L_COWBELL,  56, "7.......7.......7.......7...6..."},
        },
    },
    [PM_DOG] = {
        {   /* CHIP: the original groove */
            {PM_L_KICK,    100, "1.......1..4....1.......1..4..6."},
            {PM_L_CLAP,     84, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   50, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_SHAKER,   40, ".4.4.4.4.4.4.4.4.4.4.4.4.4.4.4.4"},
            {PM_L_CHH,      60, "..3...3...3...3...3...3...3...3."},
            {PM_L_TOMLO,    76, "..........5..5............5.6.7."},
        },
        {   /* WALKIES: a steady boom-bap */
            {PM_L_KICK,    100, "1.....2...1.....1.....2...1..3.."},
            {PM_L_SNARE,    90, "....1.......1.......1.......1..."},
            {PM_L_CHH,      58, "..2...2...2...2...2...2...2...2."},
            {PM_L_SHAKER,   46, ".3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3"},
            {PM_L_CONGA,    72, "......4...5.......4...6...5...7."},
            {PM_L_RIDE,     54, "7.......7.......7.......7......."},
        },
        {   /* ZOOM: the zoomies */
            {PM_L_KICK,     96, "1...2...1...2...1...2...1...2.3."},
            {PM_L_CLAP,     86, "....1.......1.......1.......1..4"},
            {PM_L_CHH,      60, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_SHAKER,   44, ".3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3"},
            {PM_L_TOMLO,    76, "..........5..5............5.6.7."},
            {PM_L_COWBELL,  52, "......4.......4.......4.......4."},
        },
    },
    [PM_LLAMA] = {
        {   /* RIDE: the original groove */
            {PM_L_KICK,     92, "1.......1.......1.......1.....5."},
            {PM_L_RIM,      70, "....1.......1.......1.......1..."},
            {PM_L_RIDE,     58, "2...2..32...2..32...2..32...2..3"},
            {PM_L_CHH,      52, "....4.......4.......4.......4..."},
            {PM_L_COWBELL,  50, "......6.......6.......6.......6."},
            {PM_L_TOMHI,    66, ".............7.7.............7.7"},
        },
        {   /* ORBIT: sparse and spacey */
            {PM_L_KICK,     88, "1...............1.......2......."},
            {PM_L_RIM,      64, "........1...............1......."},
            {PM_L_RIDE,     52, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   38, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_CHH,      46, "..3...3...3...3...3...3...3...3."},
            {PM_L_COWBELL,  48, "......4.......5.......4...6...7."},
        },
        {   /* SPIT: the funky one */
            {PM_L_KICK,     94, "1.....2.1..3....1.....2.1..3...."},
            {PM_L_SNARE,    88, "....1.......1.......1.......1..."},
            {PM_L_CHH,      56, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_CONGA,    72, "...3.3...3.3..3....3.3...3.3.4.4"},
            {PM_L_COWBELL,  50, "......5.......5.......5...6...7."},
            {PM_L_RIM,      66, "....4.......4.......4.......4..."},
        },
    },
    [PM_BIRD] = {
        {   /* TOYBOX: a bouncy toybox groove: skipping shaker, off-beat woodblock and bell */
            {PM_L_KICK,     96, "1.....3.1.....3.1.....3.1...6.3."},
            {PM_L_RIM,      78, "....1.......1.......1.......1..7"},
            {PM_L_SHAKER,   54, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_CLAVE,    72, "..4...4...4...4...4...4...4...4."},
            {PM_L_TOMHI,    68, ".....5.....5.........5.....5.6.."},
            {PM_L_COWBELL,  56, "7.......7.......7.......7...7..."},
        },
        {   /* CHIRP: a quick high cascade */
            {PM_L_KICK,     92, "1.....2.1.....2.1.....2.1...3..."},
            {PM_L_RIM,      76, "....1.......1.......1.......1..."},
            {PM_L_CLAVE,    74, "..3...3...3...3...3...3...3...3."},
            {PM_L_SHAKER,   52, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_TOMHI,    70, ".....4.....4.........4.....4.5.."},
            {PM_L_COWBELL,  58, "7.......7.......7.......7...6..."},
        },
        {   /* NEST: soft and swung */
            {PM_L_KICK,     86, "1...............1.......2......."},
            {PM_L_SNARE,    44, "........1...............1......."},
            {PM_L_RIDE,     50, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   40, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_CHH,      46, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    62, "......4...5.......6...4...5...7."},
        },
    },
    [PM_STORK] = {
        {   /* DARBUKA: a Turkish-inspired darbuka groove: doum, crisp tek/ka, and shimmering zils */
            {PM_L_KICK,     98, "1.......1.....4.1.......1...6.4."},
            {PM_L_SNARE,    84, "....1.3.....1.......1.3.....1..7"},
            {PM_L_CHH,      54, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_RIM,      68, "..4...4...4...4...4...4...4...4."},
            {PM_L_CONGA,    72, "...5.5....5..5.....5.5....5.6.5."},
            {PM_L_RIDE,     52, "7.......7.......7.......7......."},
        },
        {   /* MAKAM: doum and tek syncopated, the aksak lilt */
            {PM_L_KICK,     98, "1.......1..2....1.......1..2.3.."},
            {PM_L_SNARE,    84, "....1..3....1.......1..3....1..4"},
            {PM_L_RIM,      68, "..2...2...2...2...2...2...2...2."},
            {PM_L_CHH,      54, "3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3."},
            {PM_L_CONGA,    72, "...4.4....4..4.....4.4....4..5.6"},
            {PM_L_RIDE,     52, "7.......7.......7.......7......."},
        },
        {   /* ZILS: a shimmer of zils over a soft doum */
            {PM_L_KICK,     90, "1...............1.......2......."},
            {PM_L_RIM,      62, "........1...............1......."},
            {PM_L_RIDE,     50, "....1.......1.......1.......1..."},
            {PM_L_CHH,      48, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_SHAKER,   42, ".3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3"},
            {PM_L_CONGA,    66, "......4...5.......6...4...5...7."},
        },
    },
    [PM_FROG] = {
        {   /* SWAMP: a bouncy swamp groove: the frog hops on the off-beats */
            {PM_L_KICK,    100, "1.......1..4....1.......1..4..6."},
            {PM_L_CLAP,     84, "....1.......1.......1.......1..."},
            {PM_L_CHH,      60, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    74, "...4.4...4.4..4....4.4...4.4.5.5"},
            {PM_L_SHAKER,   44, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_COWBELL,  56, "7.......7.......7.......7...7..."},
        },
        {   /* LILY: sparse, water drops on the backbeat */
            {PM_L_KICK,     88, "1...............1.......2......."},
            {PM_L_RIM,      60, "........1...............1......."},
            {PM_L_CONGA,    66, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   38, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_CHH,      44, "..3...3...3...3...3...3...3...3."},
            {PM_L_TOMLO,    70, "......4...5.......6...4...5...7."},
        },
        {   /* CROAK: rolling croaks */
            {PM_L_KICK,     96, "1.....2.1.....2.1.....2.1...3..."},
            {PM_L_CLAP,     84, "....1.......1.......1.......1..."},
            {PM_L_TOMLO,    74, "..4.4.4...4.4.4...4.4.4...4.4.4."},
            {PM_L_CONGA,    70, "..5.5.5...5.5.5...5.5.5...5.5.6."},
            {PM_L_SHAKER,   44, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_COWBELL,  54, "7.......7.......7.......7...3..."},
        },
    },
    [PM_OWL] = {
        {   /* LULLABY: a soft nocturnal lullaby pulse: spacious heartbeat, gentle night ride */
            {PM_L_KICK,     86, "1...............1.......1.....5."},
            {PM_L_RIM,      64, "........1...............1......."},
            {PM_L_SHAKER,   42, "1...2...2...2...2...2...2...2..."},
            {PM_L_CHH,      48, "..3...3...3...3...3...3...3...3."},
            {PM_L_RIDE,     50, "....4.......4.......4.......4..6"},
            {PM_L_CONGA,    60, "......6.......7.......6......7.."},
        },
        {   /* HOOT: barely a pulse, soft calls in the dark */
            {PM_L_KICK,     82, "1...............1..............."},
            {PM_L_RIM,      58, "........1...............1......."},
            {PM_L_RIDE,     46, "....1.......1.......1.......1..."},
            {PM_L_SHAKER,   34, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_CHH,      42, "..3...3...3...3...3...3...3...3."},
            {PM_L_CONGA,    56, "......4...5.......6...4...5...7."},
        },
        {   /* NIGHT: the night ride */
            {PM_L_KICK,     86, "1.......2.......1.......2...3..."},
            {PM_L_SNARE,    40, "........1...............1......."},
            {PM_L_RIDE,     48, "....1.......1.......1.......1..."},
            {PM_L_CHH,      44, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_SHAKER,   38, ".3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3"},
            {PM_L_CONGA,    60, "......4...5.......6...4...5...7."},
        },
    },
    [PM_TURTLE] = {
        {   /* PLOD: a slow half-time plod: heavy and steady */
            {PM_L_KICK,    100, "1.......1.......1.......1.....5."},
            {PM_L_SNARE,    88, "........1...............1......."},
            {PM_L_CHH,      56, "....4.......4.......4.......4..."},
            {PM_L_TOMLO,    72, "..............5.......7.......5."},
            {PM_L_SHAKER,   38, ".2...3...2...3...2...3...2...3.."},
            {PM_L_COWBELL,  48, "........6...............6......."},
        },
        {   /* BRUSHES: ambient sticks and brushes — soft swirls, sparse stick ticks, a gentle ride */
            {PM_L_KICK,     72, "1...............1..............."},
            {PM_L_SNARE,    34, "....2.......2.......2.......2..."},
            {PM_L_SHAKER,   32, ".3.3.3.3.3.3.3.3.3.3.3.3.3.3.3.3"},
            {PM_L_RIM,      62, "......1.......1.......1.......1."},
            {PM_L_CLAVE,    58, "....4.......4.......4.......4..."},
            {PM_L_RIDE,     44, "......5.......6.......5.......7."},
        },
        {   /* SWIM: a slow half-time swim */
            {PM_L_KICK,     94, "1.......2.......1.......2......."},
            {PM_L_SNARE,    80, "........1...............1......."},
            {PM_L_RIDE,     50, "....1.......1.......1.......1..."},
            {PM_L_TOMLO,    70, "..........3.......5............."},
            {PM_L_SHAKER,   40, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
            {PM_L_COWBELL,  46, "......4.......6.......4.......7."},
        },
    },
    [PM_OCTOPUS] = {
        {   /* BREAK: the drummer's showcase pocket: punchy breakbeat with fills */
            {PM_L_KICK,    100, "1.....3.1..4....1.....3.1..4..6."},
            {PM_L_SNARE,    92, "....1.......1..5....1.......1.67"},
            {PM_L_CHH,      62, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_OHH,      56, "..............4...............4."},
            {PM_L_TOMLO,    74, "............5.............6.5..."},
            {PM_L_CLAP,     78, "....7.......7.......7.......7..."},
        },
        {   /* DEEP: underwater half-time */
            {PM_L_KICK,    100, "1.......2.......1.......2......."},
            {PM_L_SNARE,    90, "........1...............1......."},
            {PM_L_OHH,      56, "....1.......1.......1.......1..."},
            {PM_L_TOMLO,    76, "..........3.......5.......4....."},
            {PM_L_RIDE,     50, "......6.......6.......6.......7."},
            {PM_L_CHH,      58, ".2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2"},
        },
        {   /* EIGHT: all eight arms, ghost notes and fills */
            {PM_L_KICK,    100, "1.....3.1..4....1.....3.1..4..6."},
            {PM_L_SNARE,    92, "....1..2....1..2....1..2....1..5"},
            {PM_L_CHH,      62, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_TOMHI,    72, "..3...3...3...3...3...3...3...3."},
            {PM_L_TOMLO,    74, "............4.............5.6..."},
            {PM_L_CRASH,    70, "7...............7..............."},
        },
    },
    [PM_DAD] = {                               /* the hidden dad's three grooves: cookout, dad-bop, breakbeat */
        {   /* COOKOUT: four-on-the-floor barbecue */
            {PM_L_KICK,    100, "1...2...1...2...1...2...1...2.3."},
            {PM_L_CLAP,     88, "....1.......1.......1.......1..."},
            {PM_L_CHH,      60, "..3...3...3...3...3...3...3...3."},
            {PM_L_SHAKER,   46, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_COWBELL,  54, "7.......7.......7.......7...6..."},
            {PM_L_TOMLO,    72, "........4...5.......4...5......."},
        },
        {   /* DADBOP: boom-bap, the dad nod */
            {PM_L_KICK,     98, "1..2....1..2....1..2....1..2.3.."},
            {PM_L_SNARE,    90, "....1.......1.......1.......1..."},
            {PM_L_RIDE,     52, "..3...3...3...3...3...3...3...3."},
            {PM_L_SHAKER,   42, ".4.4.4.4.4.4.4.4.4.4.4.4.4.4.4.4"},
            {PM_L_CONGA,    70, "......5...6.......5...6...5...7."},
            {PM_L_TOMHI,    66, "............4...............4..."},
        },
        {   /* SLIPPY: the breakbeat, after hours */
            {PM_L_KICK,    100, "1....2..1..3....1....2..1..3.4.."},
            {PM_L_SNARE,    92, "....1..2....1..5....1..2....1.67"},
            {PM_L_CHH,      62, "2.2.2.2.2.2.2.2.2.2.2.2.2.2.2.2."},
            {PM_L_OHH,      56, "..............4...............4."},
            {PM_L_TOMLO,    74, "............3.............5.6..."},
            {PM_L_CRASH,    68, "7...............7..............."},
        },
    },
};

/* ------------------------------------- the DRUMS backing track: the click --- */
/* one voice plays the pattern's rhythm, two bars of sixteenths as PM_PATTERN: '.' rests, '1' .. '4' a hit at
 * velocity tier 1 .. 4, 'A' .. 'D' the same hit an octave up (the accented click). BREAK .. EIGHT have no string
 * of their own — they play the octopus's PM_NGROOVE grooves above at full density (pm_step) */
static const char *const PM_CLICK_STEPS[PM_NPAT] = {
    [PM_PAT_STEADY] = "D...2...2...2...D...2...2...2...",   /* quarters, the bar's first accented */
    [PM_PAT_ROCK]   = "2.2.C.2.2.2.C.2.2.2.C.2.2.2.C.2.",   /* eighths, the backbeat (2 and 4) accented */
    [PM_PAT_LATIN]  = "2..2..2...2.2...2..2..2...2.2...",   /* the son clave, as PM_REPEAT's 0x1449 */
    [PM_PAT_FOLK]   = "2...B...2...B...2...B...2...B...",   /* boom-chick: low on 1 and 3, high on 2 and 4 */
    [PM_PAT_BREAK]  = "................................",
    [PM_PAT_BREAK2] = "................................",
    [PM_PAT_BREAK3] = "................................",
};
static const uint8_t PM_CLICK_VEL[4] = {58, 78, 98, 118};   /* the tiers '1' .. '4' (and 'A' .. 'D') */
/* the voice's sound: its lane in pm_out.c's PM_CLICK_KIT (METRONOME, BEEP, CLAVE, COWBELL, RIM) */
static const uint8_t PM_CLICK_LANE[PM_NCLICK] = {PM_L_RIM, PM_L_TOMHI, PM_L_CLAVE, PM_L_COWBELL, PM_L_CONGA};

/* ------------------------------------------------------------- output --- */
static void pm_note_on(pm_t *pm, uint32_t note, uint32_t vel)   /* always sounds (a second owner retriggers it) */
{
    note &= 127u;
    if (pm->cnt[note] < 255u)
        pm->cnt[note]++;
    pm->n_note_on++;
    pm->last_note = (uint8_t)note;
    pm->out->note_on(pm->ud, (uint8_t)note, (uint8_t)vel);
}
static void pm_note_off(pm_t *pm, uint32_t note)                /* off when its last owner lets go */
{
    note &= 127u;
    if (!pm->cnt[note] || --pm->cnt[note])
        return;
    pm->n_note_off++;
    pm->out->note_off(pm->ud, (uint8_t)note);
}
static void pm_hit(pm_t *pm, uint32_t lane, int32_t semi, uint32_t vel, uint32_t src)
{
    pm->n_drum++;
    pm->lane_hits[lane % PM_NLANE]++;
    pm->out->drum(pm->ud, (uint8_t)lane, (int8_t)semi, (uint8_t)vel, (uint8_t)src);
}
static uint32_t pm_count(uint32_t m)
{
    uint32_t n = 0;
    for (; m; m &= m - 1u)
        n++;
    return n;
}
static void pm_bass_off(pm_t *pm)
{
    if (pm->ph_bass)
        pm_note_off(pm, pm->ph_bass);
    pm->ph_bass = 0;
    pm->bass_song = 0;
}
/* the repeat's sounding note i ends (or is stolen for a newer): the rest close up, oldest first */
static void pm_rep_snd_drop(pm_t *pm, uint32_t i)
{
    pm_note_off(pm, pm->rep_snd[i]);
    for (; i + 1u < pm->rep_nsnd; i++) {
        pm->rep_snd[i] = pm->rep_snd[i + 1u];
        pm->rep_snd_off[i] = pm->rep_snd_off[i + 1u];
    }
    pm->rep_nsnd--;
}
static void pm_repeat_stop(pm_t *pm)   /* the repeat yields: its notes off now, the phrase spent */
{
    while (pm->rep_nsnd)
        pm_rep_snd_drop(pm, 0);
    pm->rep_playing = 0;
    pm->rep_grid = 0;
    pm->rep_n = 0;
    pm->rep_i = 0;
}
static void pm_rep_drop0(pm_t *pm)     /* the phrase's oldest entry drops out (span or full) */
{
    uint32_t j;
    for (j = 0; j + 1u < pm->rep_n; j++)
        pm->rep[j] = pm->rep[j + 1u];
    pm->rep_n--;
}
/* the phrase remembers a note (the repeat's record; the oldest drops out past the span or when full), with the
 * note's nearest sixteenth on the clock while the beat plays — the repeat starts on the same beat of the bar */
static void pm_rep_record(pm_t *pm, uint32_t key, uint32_t note, uint32_t on, uint32_t off)
{
    while (pm->rep_n && on - pm->rep[0].on > PM_MS(PM_REP_SPAN))   /* only the last seconds */
        pm_rep_drop0(pm);
    if (pm->rep_n >= PM_REP_N)             /* full: the oldest drops out */
        pm_rep_drop0(pm);
    pm->rep[pm->rep_n].key = (uint8_t)key;
    pm->rep[pm->rep_n].note = (uint8_t)note;
    pm->rep[pm->rep_n].on = on;
    pm->rep[pm->rep_n].off = off;
    pm->rep[pm->rep_n].gstep = pm->beat
        ? pm->n_step + (pm->pos * 2u >= pm_step_len(pm, pm->step) ? 1u : 0u)
        : PM_GSTEP_NONE;
    pm->rep_n++;
}
static void pm_song_off(pm_t *pm)
{
    if (pm->song_note)
        pm_note_off(pm, pm->song_note);
    pm->song_note = 0;
    pm->song_left = 0;
}
static void pm_tune_next(pm_t *pm, uint32_t key)   /* the tune's next note (the high keys an octave up); it ends: round again */
{
    const pm_tune_t *t = pm_tune(pm);
    const pm_tnote_t *n = &t->note[pm->tune_pos % t->n];
    pm_song_off(pm);
    pm->song_note = (uint8_t)(n->note + (key >= 14u ? 12u : 0u));
    pm->song_root = n->root;
    pm->song_left = (uint32_t)n->len * PM_STEP_UNITS / pm_bpm(pm);
    pm_note_on(pm, pm->song_note, 96);
    if (++pm->tune_pos >= t->n)
        pm->tune_pos = 0;
}
/* ------------------------------------------------------------ the keys --- */
static void pm_order_drop(pm_t *pm, uint32_t key)
{
    uint32_t i, k = 0;
    for (i = 0; i < pm->norder; i++)
        if (pm->order[i] != key)
            pm->order[k++] = pm->order[i];
    pm->norder = (uint8_t)k;
}
static void pm_release_keys(pm_t *pm)                 /* every key's note off, every key forgotten */
{
    uint32_t k;
    for (k = 0; k < PM_NKEY; k++)
        if (((pm->voiced >> k) & 1u) && ((pm->sounded >> k) & 1u))
            pm_note_off(pm, pm->snote[k]);
    while (pm->qoff_n)                                 /* the short notes of presses released before their grid */
        pm_note_off(pm, pm->qoff_note[--pm->qoff_n]);
    pm->qp_n = 0;                                     /* presses waiting for the grid are forgotten */
    if (!pm->bass_song)
        pm_bass_off(pm);                              /* (the song's bass belongs to the beat, not the keys) */
    pm_song_off(pm);
    pm_repeat_stop(pm);
    pm->held = pm->voiced = pm->sounded = 0;
    pm->norder = 0;
    pm->multi_age = 0;
}

/* subtle deterministic velocity humanization (-8 .. +7): repeated presses feel played, not machine-gunned */
static int32_t pm_vel_jitter(uint32_t seq, uint32_t key)
{
    uint32_t h = (seq * 2654435761u) ^ (key * 40503u);
    return (int32_t)((h >> 28) & 15u) - 8;
}

/* with the beat on, a press this close before the next sixteenth waits for it (the light snap to the grid);
 * 0: sound at once. The clock free-runs, so the grid's phase is always known */
static int pm_quant_wait(const pm_t *pm)
{
    if (!pm->beat)
        return 0;
    return (pm_step_len(pm, pm->step) - pm->pos) / pm_bpm(pm) <= PM_MS(PM_QUANT_MS);
}
/* queue a press for the next sixteenth; 0 when the queue is full (the caller then sounds it at once) */
static int pm_qpend_push(pm_t *pm, uint32_t key, uint32_t note, uint32_t vel, uint32_t lane, int32_t semi, int drum)
{
    pm_qpend_t *e;
    if (pm->qp_n >= PM_QPEND)
        return 0;
    e = &pm->qp[pm->qp_n++];
    e->key = (uint8_t)key;
    e->note = (uint8_t)note;
    e->vel = (uint8_t)vel;
    e->lane = (uint8_t)lane;
    e->semi = (int8_t)semi;
    e->drum = (uint8_t)(drum != 0);
    return 1;
}
/* every waiting press sounds on this sixteenth (called from pm_step): a drum hit, or a synth note — held and
 * still owning its voice: sounded (retriggered cleanly); evicted before the grid: silent; released before it:
 * a short note, so the press is not lost */
static void pm_qpend_fire(pm_t *pm)
{
    uint32_t i;
    for (i = 0; i < pm->qp_n; i++) {
        const pm_qpend_t *e = &pm->qp[i];
        uint32_t bit = 1u << e->key;
        if (e->drum) {
            pm_hit(pm, e->lane, e->semi, e->vel, PM_SRC_KEY);
        } else if ((pm->held & bit) && (pm->voiced & bit)) {
            if (pm->sounded & bit)
                pm_note_off(pm, pm->snote[e->key]);   /* retrigger: the note actually sounding goes off first */
            pm_note_on(pm, e->note, e->vel);
            pm->snote[e->key] = e->note;
            pm->sounded |= bit;
            pm_rep_record(pm, e->key, e->note, pm->t_samples, 0);
        } else if (!(pm->held & bit)) {
            uint32_t at = pm->t_samples + PM_REP_MIN;
            pm_note_on(pm, e->note, e->vel);          /* released before the grid: a short note */
            pm_rep_record(pm, e->key, e->note, pm->t_samples, at);
            if (pm->qoff_n < PM_QOFF_MAX) {
                pm->qoff_note[pm->qoff_n] = e->note;
                pm->qoff_at[pm->qoff_n] = at;
                pm->qoff_n++;
            } else
                pm_note_off(pm, e->note);             /* too many short notes at once: a blip, off at once */
        }                                           /* evicted before the grid: stays silent */
    }
    pm->qp_n = 0;
}

/* SYNTH: sound a key's note — at most PM_MAX_HELD notes from the keys (the oldest sounding key lets go, it
 * stays held), each a little softer with more notes — and remember it for the repeat (after a pause the pet
 * sings the phrase back). With the beat on, a press near a sixteenth waits for it (the light snap) */
static void pm_voice_key(pm_t *pm, uint32_t key, uint32_t note)
{
    uint32_t i, n = pm_count(pm->voiced), vel, bit = 1u << key;
    for (i = 0; n >= PM_MAX_HELD && i < pm->norder; i++) {
        uint32_t o = pm->order[i];
        if ((pm->voiced >> o) & 1u) {
            pm->voiced &= ~(1u << o);
            if ((pm->sounded >> o) & 1u) {          /* only a note that sounded is let go */
                pm->sounded &= ~(1u << o);
                pm_note_off(pm, pm->snote[o]);
            }
            n--;
        }
    }
    vel = (uint32_t)(104 - 7 * (int32_t)n + pm_vel_jitter(pm->n_note_on, key));   /* more notes: softer + organic feel */
    pm->voiced |= bit;
    pm->knote[key] = (uint8_t)note;
    if (pm_quant_wait(pm) && pm_qpend_push(pm, key, note, vel, 0, 0, 0))
        return;                                     /* the note waits for the next sixteenth (fired by pm_step) */
    pm_note_on(pm, pm->knote[key], vel);
    pm->snote[key] = (uint8_t)note;
    pm->sounded |= bit;
    if (!pm_is_dad_pet(pm->pet))               /* the dad never sings back: he plays only what you play */
        pm_rep_record(pm, key, note, pm->t_samples, 0);
}

void pm_key(pm_t *pm, uint32_t key, int down)
{
    uint32_t bit;
    if (key >= PM_NKEY)
        return;
    bit = 1u << key;
    if (!down) {
        uint32_t i;
        if (!(pm->held & bit))
            return;                                   /* (a key from before the mode change, or never seen) */
        pm->held &= ~bit;
        pm_order_drop(pm, key);
        if (pm->mode == PM_SYNTH && (pm->style == PM_ST_KEYS || pm->style == PM_ST_STRUM))   /* its phrase entry ends, singable length */
            for (i = pm->rep_n; i > 0u; i--)
                if (pm->rep[i - 1u].key == key && !pm->rep[i - 1u].off) {
                    uint32_t dur = pm->t_samples - pm->rep[i - 1u].on;
                    if (dur < PM_REP_MIN)
                        dur = PM_REP_MIN;
                    if (dur > PM_REP_MAX)
                        dur = PM_REP_MAX;
                    pm->rep[i - 1u].off = pm->rep[i - 1u].on + dur;
                    break;
                }
        if (pm->voiced & bit) {
            pm->voiced &= ~bit;
            if (pm->sounded & bit) {               /* only a note that sounded is let go (a waiting press has not) */
                pm->sounded &= ~bit;
                pm_note_off(pm, pm->snote[key]);
            }
        }
        return;
    }
    if (pm->held & bit) {                             /* down twice (a lost release): as a new press */
        pm_key(pm, key, 0);
    }
    pm->held |= bit;
    pm->age[key] = 0;
    pm->order[pm->norder++] = (uint8_t)key;
    if (pm->rep_playing)
        pm_repeat_stop(pm);                           /* any press: the repeat yields at once */
    pm->rep_idle = 0;
    if (pm->mode == PM_DRUMS) {
        int32_t semi;
        uint32_t lane = pm_key_lane(key, &semi);
        uint32_t vel = (uint32_t)(112 + pm_vel_jitter(pm->n_drum, key));
        if (pm_quant_wait(pm) && pm_qpend_push(pm, key, 0, vel, lane, semi, 1))
            return;                                   /* the hit waits for the next sixteenth */
        pm_hit(pm, lane, semi, vel, PM_SRC_KEY);      /* now, not on the grid */
        return;
    }
    if (pm->style == PM_ST_TALK) {                    /* a key says its letter; the 27th says yay */
        pm->n_say++;
        pm->last_say = (uint8_t)(key < 26u ? key : 26u);
        if (pm->out->say)
            pm->out->say(pm->ud, pm->last_say);
        return;
    }
    if (pm->style == PM_ST_TUNE) {                    /* any key: the next note of the tune */
        pm_tune_next(pm, key);
        return;
    }
    if (pm->style == PM_ST_STRUM) {             /* the white keys are a chord harp's strings: a press plucks
                                                 * the chord tone nearest the key's own pitch */
        pm_voice_key(pm, key, pm_strum_note(pm, key));
        return;
    }
    pm_voice_key(pm, key, pm_key_note(pm, key));
}

void pm_set_mode(pm_t *pm, uint32_t mode)
{
    mode = mode == PM_DRUMS ? PM_DRUMS : PM_SYNTH;
    if (mode == pm->mode)
        return;
    pm_release_keys(pm);
    if (mode == PM_DRUMS)
        pm_bass_off(pm);                              /* (the song's bass is SYNTH's) */
    pm->mode = (uint8_t)mode;
}
void pm_set_pet(pm_t *pm, uint32_t pet)
{
    uint32_t next = pet % PM_NPET;
    uint32_t want_mode = pm_is_drum_pet(next) ? PM_DRUMS : PM_SYNTH;
    if (pm_is_dad_pet(next))
        pm_repeat_stop(pm);                    /* the dad keeps no phrase: nothing stale sings after him */
    pm->pet = (uint8_t)next;
    pm->knob[PM_K_SOUND] = (int8_t)pm_preset_home(pm->pet);   /* (the world stays: the pet and the world are independent) */
    pm->tune_i = 0;
    pm->tune_pos = 0;
    if (want_mode != pm->mode)
        pm_set_mode(pm, want_mode);
}
void pm_set_style(pm_t *pm, uint32_t style)
{
    style = style < PM_NSTYLE ? style : PM_ST_KEYS;
    if (style == pm->style) {
        if (style == PM_ST_TUNE) {                    /* TUNE again: the next tune here */
            pm_song_off(pm);
            pm->tune_i = (uint8_t)((pm->tune_i + 1u) % PM_PET_TUNES);
            pm->tune_pos = 0;
        }
        return;
    }
    pm_release_keys(pm);
    pm->style = (uint8_t)style;
    pm->tune_pos = 0;
}
void pm_set_knob(pm_t *pm, uint32_t id, int32_t v)
{
    const pm_knob_t *k;
    if (id >= PM_NKNOB)
        return;
    k = &PM_KNOB[id];
    if (id == PM_K_SOUND) {                        /* drum pet cycles all 7 kits; synth pets cycle their own 4
                                                 * presets; the dad cycles his whole hidden stash */
        if (pm_is_drum_pet(pm->pet)) {
            v = (v % (int32_t)PM_NKIT + (int32_t)PM_NKIT) % (int32_t)PM_NKIT;
        } else if (pm_is_dad_pet(pm->pet)) {
            v = (int32_t)PM_DAD_PRESET_HOME +
                ((v - (int32_t)PM_DAD_PRESET_HOME) % (int32_t)PM_NDAD_PRESETS + (int32_t)PM_NDAD_PRESETS) % (int32_t)PM_NDAD_PRESETS;
        } else {
            int32_t home = (int32_t)pm_preset_home(pm->pet);
            v = ((v - home) % 4 + 4) % 4 + home;
        }
    } else if (k->wrap) {                             /* round and round */
        int32_t n = k->max - k->min + 1;
        v = ((v - k->min) % n + n) % n + k->min;
    }
    v = v < k->min ? k->min : v > k->max ? k->max : v;
    if (id == PM_K_WORLD && v != pm->knob[id]) {      /* a new world: its tunes from the first */
        pm->tune_i = 0;
        pm->tune_pos = 0;
    }
    pm->knob[id] = (int8_t)v;
}
void pm_home(pm_t *pm)
{
    uint32_t i;
    for (i = 0; i < PM_NKNOB; i++)
        if (i != PM_K_WORLD)                          /* (HOME leaves the world alone) */
            pm->knob[i] = (int8_t)pm_knob_def(i, pm->pet);
}
void pm_panic(pm_t *pm)
{
    uint32_t n;
    pm_release_keys(pm);
    pm_bass_off(pm);
    for (n = 0; n < 128u; n++)
        if (pm->cnt[n]) {
            pm->cnt[n] = 1;
            pm_note_off(pm, n);
        }
}
uint32_t pm_bpm(const pm_t *pm) { return (uint32_t)(104 + 4 * pm->knob[PM_K_SPEED]); }
uint32_t pm_notes_on(const pm_t *pm)
{
    uint32_t n, c = 0;
    for (n = 0; n < 128u; n++)
        c += pm->cnt[n] != 0;
    return c;
}

/* ----------------------------------------------------------- the clock --- */
static uint32_t pm_step_len(const pm_t *pm, uint32_t step)   /* BOUNCE: the even steps longer, the odd ones shorter */
{
    uint32_t sw = PM_STEP_UNITS / 24u * (uint32_t)pm->knob[PM_K_BOUNCE];
    return (step & 1u) ? PM_STEP_UNITS - sw : PM_STEP_UNITS + sw;
}

/* the repeat on the grid: the phrase's notes due on this sixteenth (called from pm_step), each with its own
 * length; the onsets ride the step clock, so BOUNCE's swing is kept */
static void pm_rep_grid_fire(pm_t *pm)
{
    while (pm->rep_i < pm->rep_n && pm->rep_nstep0 + pm->rep_q[pm->rep_i] <= pm->n_step) {
        uint32_t dur = pm->rep[pm->rep_i].off ? pm->rep[pm->rep_i].off - pm->rep[pm->rep_i].on : PM_REP_MAX;
        if (pm->rep_nsnd >= PM_REP_VOICES)   /* full: the oldest repeat note lets go, as the keys do */
            pm_rep_snd_drop(pm, 0);
        pm->rep_snd[pm->rep_nsnd] = pm->rep[pm->rep_i].note;
        pm->rep_snd_off[pm->rep_nsnd] = (pm->t_samples - pm->rep_t0) + dur;
        pm->rep_nsnd++;
        pm_note_on(pm, pm->rep[pm->rep_i].note, PM_REP_VEL);
        pm->rep_i++;
    }
}

static void pm_step(pm_t *pm)                         /* step pm->step begins */
{
    uint32_t s = pm->step, fired = 0, nh = 0, i, l;
    pm->n_step++;
    if (s % 4u == 0u) {                               /* a KNOB change waits for the beat */
        pm->busy = (uint8_t)pm->knob[PM_K_BUSY];
        pm->click = (uint8_t)pm->knob[PM_K_CLICK];
        pm->pat = (uint8_t)pm->knob[PM_K_PATTERN];
        pm->groove = (uint8_t)pm->knob[PM_K_GROOVE];
    }
    if (pm->beat && s % 16u == 0u && pm->n_step > 1u)
        pm->bar++;                                    /* (the first step of the beat is bar 0) */
    if (pm->beat && pm->mode == PM_SYNTH) {           /* the song's bass: the chord's root on beats 1 and 3, let go
                                                       * two steps before the next (the bloom's bass makes way) */
        if (s % 8u == 0u) {
            if (pm->ph_bass)
                pm_bass_off(pm);
            pm->ph_bass = (uint8_t)(36u + pm_chord_root(pm));
            pm->bass_song = 1;
            pm_note_on(pm, pm->ph_bass, s % 16u == 0u ? 60u : 52u);
        } else if (s % 8u == 6u && pm->bass_song) {
            pm_bass_off(pm);
        }
    } else if (pm->bass_song) {
        pm_bass_off(pm);
    }
    if (pm->beat) {
        if (pm->mode == PM_DRUMS && pm->pat < PM_PAT_BREAK) {
            /* the click track: the voice plays the pattern's rhythm — one hit a step, outside the groove's caps */
            char c = PM_CLICK_STEPS[pm->pat % PM_NPAT][s];
            uint32_t tier = 0;
            int32_t semi = 0;
            if (c >= '1' && c <= '4')
                tier = (uint32_t)(c - '0');
            else if (c >= 'A' && c <= 'D') {
                tier = (uint32_t)(c - 'A') + 1u;
                semi = 12;                            /* the accented click, an octave up */
            }
            if (tier)
                pm_hit(pm, PM_CLICK_LANE[pm->click % PM_NCLICK], semi,
                       (uint32_t)((int32_t)PM_CLICK_VEL[tier - 1u] + (pm_vel_jitter(pm->n_step, pm->click) >> 1)),
                       PM_SRC_CLICK);
        } else {
            /* SYNTH: the pet's selected groove at BUSY's level; DRUMS BREAK .. EIGHT: the octopus's own groove
             * (pat - PM_PAT_BREAK) at full density */
            uint32_t g = pm->mode == PM_DRUMS ? (uint32_t)(pm->pat - PM_PAT_BREAK) : pm->groove;
            const pm_row_t *row = PM_PATTERN[pm->pet % PM_NPET][g % PM_NGROOVE];
            uint32_t lvl = pm->mode == PM_DRUMS ? 6u : pm->busy;
            for (i = 0; i < PM_ROWS; i++) {
                char c = row[i].steps[s];
                uint32_t vel = (uint32_t)((int32_t)row[i].vel + (s % 4u == 0u ? 8 : 0) +
                                          (pm_vel_jitter(pm->n_step, row[i].lane) >> 1));
                if (c < '1' || c > '9' || (uint32_t)(c - '0') > lvl + 1u)
                    continue;
                if (((fired >> row[i].lane) & 1u) || nh >= PM_STEP_HITS)
                    continue;
                fired |= 1u << row[i].lane;
                nh++;
                pm_hit(pm, row[i].lane, 0, vel, PM_SRC_BEAT);
            }
        }
    }
    if (pm->qp_n)
        pm_qpend_fire(pm);                            /* the presses that waited for this sixteenth */
    if (pm->rep_playing && pm->rep_grid)
        pm_rep_grid_fire(pm);                         /* the phrase riding the clock */
    if (pm->mode == PM_DRUMS) {
        for (l = 0; l < PM_NLANE; l++) {
            int8_t cand[4];
            uint32_t nc = 0;
            if (!((PM_REPEAT[l].steps >> (s % 16u)) & 1u))
                continue;
            for (i = 0; i < pm->norder && nc < 4u; i++) {
                uint32_t k = pm->order[i];
                if (PM_DRUM_KEY[k].lane == l && pm->age[k] >= PM_MS(PM_REPEAT_MS))
                    cand[nc++] = PM_DRUM_KEY[k].semi;
            }
            if (!nc || ((fired >> l) & 1u) || nh >= PM_STEP_HITS)
                continue;
            fired |= 1u << l;
            nh++;
            pm_hit(pm, l, cand[pm->lane_rr[l]++ % nc], PM_REPEAT[l].vel + (s % 4u == 0u ? 8u : 0u), PM_SRC_REPEAT);
        }
        return;
    }
    {   /* SYNTH: the bloom — two or more keys held this long open a bass an octave under the lowest held
         * note (a drone under the fingers; nothing plays itself over them). With the beat on the song's bass
         * covers it. */
        uint32_t lowest = 127u;
        if ((pm->style != PM_ST_KEYS && pm->style != PM_ST_STRUM) || pm->norder < 2u || pm->multi_age < PM_MS(PM_PHRASE_MS))
            return;
        for (i = 0; i < pm->norder; i++) {
            uint32_t n = pm->knote[pm->order[i]];
            if (n < lowest)
                lowest = n;
        }
        if (!pm->ph_bass && !pm->beat) {
            pm->ph_bass = (uint8_t)(lowest - 12u);
            pm_note_on(pm, pm->ph_bass, 56);
        }
    }
}

void pm_set_beat(pm_t *pm, int on)
{
    on = on != 0;
    if (on == pm->beat)
        return;
    pm->beat = (uint8_t)on;
    if (on) {                                         /* the groove from its first step, at once */
        pm->pos = 0;
        pm->step = 0;
        pm->bar = 0;
        pm_step(pm);
    } else if (pm->bass_song) {
        pm_bass_off(pm);
    }
}

void pm_tick(pm_t *pm, uint32_t n)
{
    uint32_t k, len;
    pm->t_samples += n;
    {   /* the short notes of presses released before their sixteenth come */
        uint32_t i = 0;
        while (i < pm->qoff_n) {
            if ((int32_t)(pm->qoff_at[i] - pm->t_samples) <= 0) {
                uint32_t j;
                pm_note_off(pm, pm->qoff_note[i]);
                for (j = i; j + 1u < pm->qoff_n; j++) {
                    pm->qoff_note[j] = pm->qoff_note[j + 1u];
                    pm->qoff_at[j] = pm->qoff_at[j + 1u];
                }
                pm->qoff_n--;
            } else
                i++;
        }
    }
    if (pm->song_note) {
        if (pm->song_left <= n) {
            pm_song_off(pm);
            if (pm->style == PM_ST_TUNE && pm->mode == PM_SYNTH && pm->norder)   /* a key held: the tune plays on, at SPEED */
                pm_tune_next(pm, pm->order[pm->norder - 1u]);
        } else
            pm->song_left -= n;
    }
    for (k = 0; k < PM_NKEY; k++)
        if (((pm->held >> k) & 1u) && pm->age[k] < PM_AGE_MAX)
            pm->age[k] += n;
    if (pm->mode == PM_SYNTH && pm->norder >= 2u) {
        if (pm->multi_age < PM_AGE_MAX)
            pm->multi_age += n;
    } else {
        pm->multi_age = 0;
    }
    /* the repeat's clock: quiet counts only while no key is held */
    if (pm->norder)
        pm->rep_idle = 0;
    else if (pm->rep_idle < PM_AGE_MAX)
        pm->rep_idle += n;
    if (pm->rep_playing) {                      /* the phrase sings back */
        uint32_t i;
        if (!pm->rep_grid || (int32_t)(pm->t_samples - pm->rep_t0) >= 0) {
            uint32_t el = pm->t_samples - pm->rep_t0;
            if (!pm->rep_grid)                  /* its own timing (on the grid the notes fire in pm_step) */
                while (pm->rep_i < pm->rep_n && pm->rep[pm->rep_i].on - pm->rep_base <= el) {
                    uint32_t off = pm->rep[pm->rep_i].off;
                    if (pm->rep_nsnd >= PM_REP_VOICES)   /* full: the oldest repeat note lets go, as the keys do */
                        pm_rep_snd_drop(pm, 0);
                    pm->rep_snd[pm->rep_nsnd] = pm->rep[pm->rep_i].note;
                    pm->rep_snd_off[pm->rep_nsnd] = (off ? off : pm->rep[pm->rep_i].on + PM_REP_MAX) - pm->rep_base;
                    pm->rep_nsnd++;
                    pm_note_on(pm, pm->rep[pm->rep_i].note, PM_REP_VEL);
                    pm->rep_i++;
                }
            for (i = 0; i < pm->rep_nsnd; )
                if (pm->rep_snd_off[i] <= el)
                    pm_rep_snd_drop(pm, i);
                else
                    i++;
            if (pm->rep_i >= pm->rep_n && !pm->rep_nsnd) {   /* sung once: the phrase is spent */
                pm->rep_playing = 0;
                pm->rep_n = 0;
                pm->rep_grid = 0;
            }
        }
    }
    if (pm->ph_bass && !pm->bass_song && pm->norder < 2u)   /* the keys went: the bloom's bass with them */
        pm_bass_off(pm);
    pm->pos += n * pm_bpm(pm);
    while (pm->pos >= (len = pm_step_len(pm, pm->step))) {
        pm->pos -= len;
        pm->step = (uint8_t)((pm->step + 1u) % PM_NSTEP);
        pm_step(pm);
    }
    if (!pm->rep_playing && !pm_is_dad_pet(pm->pet) && pm->mode == PM_SYNTH &&
        (pm->style == PM_ST_KEYS || pm->style == PM_ST_STRUM) &&
        pm->rep_n && !pm->norder && pm->rep_idle >= PM_MS(PM_REPEAT_WAIT)) {
        uint32_t i;
        pm->rep_playing = 1;                    /* the pause is over: the pet sings back */
        pm->rep_i = 0;
        pm->rep_nsnd = 0;
        pm->rep_base = pm->rep[0].on;
        if (pm->beat) {                         /* on the grid: the phrase rides the step clock. Played with the
                                                 * beat on, it starts on the same beat of the two-bar pattern (the
                                                 * next boundary at its first note's position, within two bars) and
                                                 * keeps its exact grid rhythm; played with the beat off, the next
                                                 * sixteenth starts it and each note snaps to its nearest sixteenth */
            uint32_t d = 0;
            int recorded = 1;
            pm->rep_grid = 1;
            pm->rep_step = PM_STEP_UNITS / pm_bpm(pm);
            for (i = 0; i < pm->rep_n; i++)
                if (pm->rep[i].gstep == PM_GSTEP_NONE)
                    recorded = 0;
            if (recorded) {
                uint32_t g0 = pm->rep[0].gstep;
                d = (g0 - pm->n_step - 1u) & (PM_NSTEP - 1u);   /* forward to the same beat of the pattern */
                pm->rep_nstep0 = pm->n_step + 1u + d;
                for (i = 0; i < pm->rep_n; i++)
                    pm->rep_q[i] = (uint16_t)(pm->rep[i].gstep - g0);
            } else {
                pm->rep_nstep0 = pm->n_step + 1u;
                for (i = 0; i < pm->rep_n; i++)
                    pm->rep_q[i] = (uint16_t)((pm->rep[i].on - pm->rep_base + pm->rep_step / 2u) / pm->rep_step);
            }
            pm->rep_t0 = pm->t_samples + (pm_step_len(pm, pm->step) - pm->pos) / pm_bpm(pm) + d * pm->rep_step;
        } else {
            pm->rep_grid = 0;
            pm->rep_t0 = pm->t_samples;
        }
    }
}

void pm_init(pm_t *pm, const pm_out_t *out, void *ud)
{
    uint32_t i;
    uint8_t *p = (uint8_t *)pm;
    for (i = 0; i < sizeof *pm; i++)
        p[i] = 0;
    pm->out = out;
    pm->ud = ud;
    pm->pet = pm_startup_pet % PM_NPET;
    pm->mode = pm_is_drum_pet(pm->pet) ? PM_DRUMS : PM_SYNTH;
    pm->style = PM_ST_KEYS;
    pm_home(pm);
    pm->t_samples = 1;
    pm->busy = (uint8_t)pm->knob[PM_K_BUSY];
    pm->click = (uint8_t)pm->knob[PM_K_CLICK];
    pm->pat = (uint8_t)pm->knob[PM_K_PATTERN];
    pm->groove = (uint8_t)pm->knob[PM_K_GROOVE];
    pm->step = PM_NSTEP - 1u;                         /* the first tick's step is 0 */
    pm->pos = PM_STEP_UNITS;
}
