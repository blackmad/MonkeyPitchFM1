# World-Based Effects Chains

The WORLD knob (ALGORITHM) changes both the scene and the sound. Each of the thirteen environments has its own
audio chain, applied to the full mix (synth, drums and the spoken voice together). Implemented in
`firmware/src/pm_fx.c`; the DSP is adapted from **Skiff** (illuminus5/Skiff, GPL-3.0-only, same Felucca `fx.c`
lineage), credited in the file header.

## What a world changes

1. **Sends** — offsets on the synth part's reverb / delay / chorus / drive sends. Added in `pm_sound.c`
   `pm_sound_apply()` on top of the pet's own base and the SPACE knob.
2. **Globals** — the shared buses' parameters (`song.g`: delay time / feedback / colour, reverb size / damp,
   chorus rate / depth), written when the new world takes over. Power-on defaults are captured by
   `pm_fx_init()` and restored by worlds that don't override a field.
3. **Insert** — a master insert on the summed mix, between `fx.c`'s dry+wet sum and `master_out()` (the same
   place `perform.c`'s `perf_master` inserts the FX hold layer). Five stages, each world picking its chain:
   - **Noise bed** — a xorshift32 white source shaped per world (below), added to the signal *before* the
     filtering stages so a world's filter shapes its own bed (STORM's low-pass muffles its own thunder).
   - **Crusher** — bit reduction (rounded, Skiff's `ins_shape` IT_CRUSH), sample-hold (1/2/4/8 samples) and a
     two-pole post low-pass.
   - **SVF** — the trapezoidal state-variable filter of `dsp.c` as Skiff's `ins_filter` runs it: LP or HP
     output, resonance, and an optional slow LFO wobble on the cutoff.
   - **Phaser** — four first-order allpasses swept by an LFO (Skiff's `cho_mode` PHASER branch), run at an
     eighth of the input for headroom, with feedback.
   - **Radio** (RADIO only) — the 1947 output color, ported from the Clavioline
     (MammothCheese/clavioline, GPL-3.0-only): `valve()` (mostly 2nd harmonic, then a soft ceiling) into
     `speaker()` (three biquads: a ~100 Hz high-pass, +4 dB at 2.2 kHz, a ~5.5 kHz low-pass), verbatim with
     their coefficients, adapted to the mix's scale. Last in the chain, on the whole mix.

## The noise bed and the critters (JUNGLE, STORM)

The rain and rumble shapes (`PMFX_NZ_RAIN`, `PMFX_NZ_RUMBLE`) still exist in `pm_fx.c` — rain is white noise
through two moving averages into two one-pole LPs (~4.7 kHz) and an HP tracker (~800 Hz), rumble two cascaded
one-pole LPs at ~120 Hz — but **no world uses them since 2026-12-22**: the owner found both beds hissy, so
JUNGLE and STORM dropped them (they remain available for a future world that wants weather).

JUNGLE keeps the **critters** (`PMFX_NZ_CRITTER`), now tuned to one scale: every event lands on a note of a
C-major-pentatonic table (`PMFX_PENT`, C4..A6), so the background is music, not noise. Every 1.5–5 s, while
the toy is being played, one event — a **bird chirp** (two sweeps with a gap, gliding from one pentatonic note
to a neighbour, 523–1319 Hz), a **water drop** (a fast plink falling three scale steps, 330–880 Hz), or an
**insect** (a soft pentatonic sine, 523–784 Hz, under a gentle 5–9 Hz tremolo with a slow swell — no noise).
Each is panned randomly and fades with the activity gate below.

STORM has **thunder** (`PMFX_NZ_THUNDER`): a low sine sweeping 160→70 Hz over 2–3.5 s with a 300–700 ms
attack and a long decay, every 4–10 s while played (high enough for the pocket speaker to reproduce). Once
started it rolls to its own end at full level instead of fading with the activity gate — real thunder does
not stop when you stop playing.

The critters and thunder play **only while the toy is being played**: a block whose mix peak exceeds
`PMFX_BED_PEAK` (400) restarts a 2 s hold (`PMFX_BED_HOLD`); silence past the hold glides the bed's gain to 0
over ~3 ms, and no new event starts while the gain is low. The detector watches the dry sum, so the events
never trigger themselves. The repeat's sung-back notes count as "being played".

## The thirteen worlds

| # | World | Insert | Sends / globals | Character |
| --- | --- | --- | --- | --- |
| 0 | NIGHT | none (bypass, bit-identical) | defaults | clean, the pet's own reverb + SPACE delay |
| 1 | SEA | resonant LP ~500 Hz, cutoff wobbling ±12 steps at 0.3 Hz, full wet | reverb size 127, send +40; delay send killed | underwater, burbly |
| 2 | BALLOONS | gentle HP 300 Hz, full wet | chorus rate 30 / depth 90, send +50; 16th delay, feedback 40 | floating, thin and dreamy |
| 3 | SPACE | 4-stage phaser, 0.5 Hz, deep, feedback 40, half wet | quarter delay, feedback 90, send +30; reverb size 127, +30 | cosmic, swirling, long tails |
| 4 | MEADOW | gentle HP 150 Hz, full wet | 32nd bright slap (colour 100), feedback 30; reverb −20; chorus +15 | open, airy, dry |
| 5 | SNOW | crusher (10 bits taken, hold 4) → LP 3 kHz, full wet | reverb size 100, send +35; delay −20 | cold, crunchy lo-fi |
| 6 | CANYON | gentle HP 150 Hz, full wet | quarter delay, feedback 65, dark colour 20, send +55; reverb −10 | big dry slap-back echoes |
| 7 | CANDY | HP 300 Hz, full wet | fast light chorus (1.2 Hz, depth 40, +40); bright 16th delay (colour 110, +25); reverb size 80, +15 | sweet, bright sparkle |
| 8 | JUNGLE | pentatonic critters: bird chirps, water drops, insect tremolo (no rain bed) | 32nd canopy slap (feedback 35, colour 80, +20); reverb +10 | wet green dub echo, tuned birds and bugs under the toy |
| 9 | STORM | musical thunder (160→70 Hz sine sweep) → LP 1.5 kHz, full wet | reverb size 110, +30; delay −20 | muffled rolling thunder |
| 10 | SPOOKY | slow shallow phaser (0.15 Hz, depth 60, fb 30, 3/4 wet) | slow deep chorus (0.19 Hz, depth 70, +30); long dark reverb (size 127, damp 100, +40); delay −30 | eerie, dark, swaying |
| 11 | CIRCUS | none (sends only) | fast chorus (+35); 16th oom-pah delay (fb 45, colour 100, +30); reverb size 70, +15; drive +25 | bright, bouncy |
| 12 | RADIO | the 1947 output color (valve + speaker cabinet, ported from the Clavioline), full wet | small warm room (reverb send +15); no delay, no chorus | old parlor radio: band-limited, warm 2nd harmonic |

Cutoff indices are the `dsp.c` log scale (0..127 → 30 Hz..16 kHz): 32 ≈ 150 Hz, 47 ≈ 300 Hz, 57 ≈ 500 Hz,
79 ≈ 1.5 kHz, 93 ≈ 3 kHz. LFO rates are `LFO_INC` indices (0.05..40 Hz log): 21 ≈ 0.15 Hz, 34 ≈ 0.3 Hz,
44 ≈ 0.5 Hz, 60 ≈ 1.2 Hz. Delay times are `fx.c`'s `DIV_DEN` divisions of a quarter note: 0 = quarter,
2 = sixteenth, 3 = 32nd.

The pets' home worlds (`pm_world_home`: Monkey→MEADOW, Cat→NIGHT, Dog→BALLOONS, Llama→SPACE) all sit in the
original six — unchanged by the six new worlds.

## Click-free switching

The UI thread only posts the new world (`pmfx.pending`). The audio ISR fades the insert's wet share to 0 over
~2.9 ms (`PMFX_SLOPE` 256/sample), swaps the configuration and clears all states at silence, then fades back to
the new world's wet share. A world with wet share 0 (NIGHT, CIRCUS) leaves `pm_fx_active()` false and `fx.c`'s
own mix loop runs, bit-identical. Measured: max sample step at a switch 123–229 vs 1471–2902 while sounding.

**At rest, the insert costs nothing** (GR!MM's `hall_idle`/`tape_idle` pattern, adapted — credit in
LICENSING.md): a silent block with no critter in flight, the bed and the wet share settled, no world posted
and every stage's state zero passes through untouched (`pmfx_at_rest`), the per-sample loop skipped. All
stages output their input unchanged then (the input is digital silence), so the mix is bit-identical.

## The fx.c hook

`fx.c` carries a small guarded hook, inert unless `PM_FX_WORLD` is defined (PurpleMonkey's units define it;
ChoralRoot's do not): forward declarations beside `events_block`, and in `mix_block()` after the FX-hold check,
`if (pm_fx_active()) { pm_fx_master(out, n, mg); return; }`. `pm_fx_master` follows `perf_master`'s pattern:
the dry+wet sum at the master level into `mix_l`/`mix_r`, the insert in place, then `master_out` per sample.
Recorded in `docs/UPSTREAM.md`.

## Verification (host emulator, 2026-12-20)

- All twelve worlds rendered to WAV with identical note scripts; every world measures distinct (RMS, decay
  tail, spectral centroid, band energies). Highlights vs NIGHT (centroid 998 Hz, tail RMS 67): SEA 647 Hz /
  628 (dark, huge reverb); BALLOONS 2099 Hz / 36 (thin, short); SPACE 1073 Hz / 430 (phaser + long delay);
  CANYON 1723 Hz / 298 (quarter-note echo bumps visible in the envelope); CANDY 1939 Hz / 33; SPOOKY 754 Hz /
  470 (dark, long); JUNGLE 3343 Hz with the rain bed under the mix (bed-only RMS 816 vs the full NIGHT mix's
  1620); STORM 988 Hz, bed-only RMS 581, >6 kHz band 0.022 (its own LP muffles the rain).
- The bed's activity gate: after the last note the bed holds ~2 s, plays on through the repeat's sung-back
  phrase, then fades to digital silence (per-second RMS 765 → 501 → 1).
- Rain spectrum: energy concentrated in 2–6 kHz (0.47) with rolloff above 11 kHz; an earlier one-pole-only
  chain measured 0.62 of its energy above 6 kHz (hiss) — the moving averages fixed it.
- Critters (A/B render, the CRITTER flag on vs off, everything else bit-identical): the difference track shows
  bird chirps as exactly two sweeps with a gap (peaks ~900 over the ~480 rain bed), insect swells at RMS
  120–170 with the tremolo's flicker, panned; a first insect level (amp 500–900) measured RMS 25–80 —
  inaudible — and was raised x5.
- Visuals: screenshots of all twelve worlds (decor: cacti, lollipops, vines, rain streaks, ghosts, tent
  stripes, crescent moon); event particles verified (CIRCUS confetti on notes, NIGHT bubbles, STORM rain);
  STORM's lightning caught on rapid shots — sky brightness 57 → 174 for ~150 ms every 2.5–7 s.
- CPU: noise worlds 16–17% avg / 27% max of the 2902 µs block budget; the full test suite's heaviest load
  peaks at 48%; zero blocks over budget; at most 112 of 225 LCD tiles in a frame.
- `tests/run_pm_tests.sh` passes (439,253 checks, 0 failed); the device unit syntax-checks clean.

### 2026-12-22 update — the noise beds become music

JUNGLE and STORM lost their rain/rumble beds (the owner found them hissy). The critters were retuned to one
C-major-pentatonic table and the insect's noise shimmer became a pitched sine tremolo; STORM gained the
sine-sweep thunder above. Verified by `tools/emu/scripts/pm_storm.txt` (new in `test_pm.sh`): the world on
ALGORITHM +9, six presses sounded, hands-off silent, CPU 23 % of the block budget, and a WAV check finding
low-band (<120 Hz) energy in the gaps between presses — 76 windows over the 29 s script, i.e. thunder rolling
through the pauses. The older rain measurements above are history, kept for the record.
- Not yet verified: listening on real hardware, and the exact effect intensities (the config table in
  `pm_fx.c` is meant to be tuned by ear).

## Memory

The insert is state-only: ~250 bytes of RAM (filter integrators, phaser states, crush hold, noise filter
states), no new buffers. All worlds share one set of processors — a world is a parameter row, not its own DSP.
The sends and globals reuse the existing buses and their buffers.
