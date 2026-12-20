# World-Based Effects Chains

The WORLD knob (ALGORITHM) changes both the scene and the sound. Each of the six environments has its own
audio chain, applied to the full mix (synth, drums and the spoken voice together). Implemented in
`firmware/src/pm_fx.c`; the DSP is adapted from **Skiff** (illuminus5/Skiff, GPL-3.0-only, same Felucca `fx.c`
lineage), credited in the file header.

## What a world changes

1. **Sends** — offsets on the synth part's reverb / delay sends and its chorus send (which is wholly the
   world's). Added in `pm_sound.c` `pm_sound_apply()` on top of the pet's own reverb base and the SPACE knob.
2. **Globals** — the shared buses' parameters (`song.g`: delay time / feedback / colour, reverb size / damp,
   chorus rate / depth), written when the new world takes over. Power-on defaults are captured by
   `pm_fx_init()` and restored by worlds that don't override a field.
3. **Insert** — a master insert on the summed mix, between `fx.c`'s dry+wet sum and `master_out()` (the same
   place `perform.c`'s `perf_master` inserts the FX hold layer). Three stages, each world picking its chain:
   - **Crusher** — bit reduction (rounded, Skiff's `ins_shape` IT_CRUSH), sample-hold (1/2/4/8 samples) and a
     two-pole post low-pass.
   - **SVF** — the trapezoidal state-variable filter of `dsp.c` as Skiff's `ins_filter` runs it: LP or HP
     output, resonance, and an optional slow LFO wobble on the cutoff.
   - **Phaser** — four first-order allpasses swept by an LFO (Skiff's `cho_mode` PHASER branch), run at an
     eighth of the input for headroom, with feedback.

## The six worlds

| World | Insert | Sends / globals | Character |
| --- | --- | --- | --- |
| NIGHT | none (bypass, bit-identical) | defaults | clean, the pet's own reverb + SPACE delay |
| SEA | resonant LP ~500 Hz, cutoff wobbling ±12 steps at 0.3 Hz, full wet | reverb size 127, send +40; delay send killed | underwater, burbly |
| BALLOONS | gentle HP 300 Hz, full wet | chorus rate 30 / depth 90, send +50; 16th delay, feedback 40 | floating, thin and dreamy |
| SPACE | 4-stage phaser, 0.5 Hz, deep, feedback 40, half wet | quarter delay, feedback 90, send +30; reverb size 127, +30 | cosmic, swirling, long tails |
| MEADOW | gentle HP 150 Hz, full wet | 32nd bright slap (colour 100), feedback 30; reverb −20; chorus +15 | open, airy, dry |
| SNOW | crusher (10 bits taken, hold 4) → LP 3 kHz, full wet | reverb size 100, send +35; delay −20 | cold, crunchy lo-fi |

Cutoff indices are the `dsp.c` log scale (0..127 → 30 Hz..16 kHz): 32 ≈ 150 Hz, 47 ≈ 300 Hz, 57 ≈ 500 Hz,
93 ≈ 3 kHz. LFO rates are `LFO_INC` indices (0.05..40 Hz log): 34 ≈ 0.3 Hz, 44 ≈ 0.5 Hz.

## Click-free switching

The UI thread only posts the new world (`pmfx.pending`). The audio ISR fades the insert's wet share to 0 over
~2.9 ms (`PMFX_SLOPE` 256/sample), swaps the configuration and clears all states at silence, then fades back to
the new world's wet share. A world with wet share 0 (NIGHT) leaves `pm_fx_active()` false and `fx.c`'s own mix
loop runs, bit-identical. Measured: max sample step at a switch 123–229 vs 1471–2902 while sounding.

## The fx.c hook

`fx.c` carries a small guarded hook, inert unless `PM_FX_WORLD` is defined (PurpleMonkey's units define it;
ChoralRoot's do not): forward declarations beside `events_block`, and in `mix_block()` after the FX-hold check,
`if (pm_fx_active()) { pm_fx_master(out, n, mg); return; }`. `pm_fx_master` follows `perf_master`'s pattern:
the dry+wet sum at the master level into `mix_l`/`mix_r`, the insert in place, then `master_out` per sample.
Recorded in `docs/UPSTREAM.md`.

## Verification (host emulator, 2026-12-20)

- All six worlds rendered to WAV with identical note scripts; measured differences: spectral centroid
  647 Hz (SEA) .. 2099 Hz (BALLOONS) vs 998 Hz (NIGHT); SEA's 2–6 kHz band energy 0.098 → 0.018 (LP working);
  BALLOONS' <300 Hz band 0.425 → 0.131 (HP working); SPACE tail RMS 1298 vs NIGHT 969 (long delay + reverb).
- SEA's wobble: spectral centroid oscillates 1207–2983 Hz over successive windows.
- SNOW's crusher: A/B render with the stage disabled — 77.6% of samples differ; algorithm replica confirms
  exact 4-sample hold and 1024-multiple quantization levels.
- Phaser: algorithm replica shows deep moving notches at 50% wet.
- CPU: heaviest load (8 FM6 voices, phrase, busiest beat, 13 drum keys) in SPACE (the most expensive insert):
  device estimate max 1390 µs of the 2902 µs block budget (48%), zero blocks over 80%. Light scripts with
  inserts active: 15–20%.
- `tests/run_pm_tests.sh` passes; the device unit syntax-checks clean.
- Not yet verified: listening on real hardware, and the exact effect intensities (the config table in
  `pm_fx.c` is meant to be tuned by ear).

## Memory

The insert is state-only: ~200 bytes of RAM (filter integrators, phaser states, crush hold), no new buffers.
All worlds share one set of processors — a world is a parameter row, not its own DSP. The sends and globals
reuse the existing buses and their buffers.
