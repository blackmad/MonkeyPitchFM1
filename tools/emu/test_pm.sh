#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Headless acceptance of the PurpleMonkey emulator (no window, no audio device, simulated time: deterministic):
#   sh tools/emu/test_pm.sh         builds build/host/pm_emu when a source is newer, runs the scripts
# The scripts: tools/emu/scripts/pm_slice.txt (the first slice end to end) and the generated ones of
# tools/emu/pm_scripts.py (every key in both modes, random playing, the heaviest load). Outputs: build/emu/pm/
# (overwritten by each run; nothing is deleted).
# What this checks is the emulator: the same firmware sources on a Mac. Nothing here has run on an FM-1.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
EMU=build/host/pm_emu
OUT=build/emu/pm
fail=0
ok()  { echo "  ok    $*"; }
bad() { echo "  FAIL  $*"; fail=1; }
num() { sed -n "s/.*$1 \([0-9][0-9]*\).*/\1/p" "$2" | tail -1; }

if [ ! -x "$EMU" ] || [ -n "$(find tools firmware/src tests/hostsim.c -newer "$EMU" \( -name '*.[ch]' -o -name 'gen_*.py' \) 2>/dev/null | head -1)" ]; then
    sh tools/emu/build_pm.sh || { echo "build failed"; exit 1; }
fi
mkdir -p "$OUT/again"
python3 tools/emu/pm_scripts.py "$OUT" || exit 1

run() {   # run NAME SCRIPT: the log in $OUT/NAME.log, the WAV in $OUT/NAME.wav
    "$EMU" --headless --script "$2" --wav "$OUT/$1.wav" >"$OUT/$1.log" 2>&1
    st=$?
    if [ $st -eq 0 ]; then ok "$1: exit 0 ($(grep -c '^expect .*: ok' "$OUT/$1.log") expectations met)"
    else bad "$1: exit $st (see $OUT/$1.log)"; grep 'FAILED\|script' "$OUT/$1.log" | head -8 | sed 's/^/        /'; fi
}
# after hands off: the engine holds no note, no synth or drum voice sounds, no event was lost, and the output's last
# second is silent (|sample| <= 1: fx.c's DC blocker leaves a 1 LSB dither behind a kick, not a sound)
quiet() {
    last=$(grep 'pm: held' "$OUT/$1.log" | tail -1)
    echo "$last" | grep -q 'held 0000000 voiced 0000000 .*(engine holds 0) phrase 0  synth voices 0 drum voices 0' \
        && ok "$1: hands off: no key held, no note on, no voice sounding" || bad "$1: something still sounds:$last"
    [ "$(num 'events lost' "$OUT/$1.log")" = 0 ] && ok "$1: no input event lost" || bad "$1: input events lost"
    w=$(python3 tools/emu/pm_wav.py "$OUT/$1.wav")
    tp=$(echo "$w" | sed -n 's/.*tail_peak \([0-9]*\).*/\1/p')
    [ "${tp:-9}" -le 1 ] && ok "$1: the last second is silent" || bad "$1: the last second peaks at $tp"
    fsn=$(echo "$w" | sed -n 's/.*full_scale \([0-9]*\).*/\1/p')
    [ "${fsn:-9}" = 0 ] && ok "$1: no sample at full scale ($w)" || bad "$1: $fsn samples at full scale ($w)"
}
# the audio ISR's cost: the emulator's device estimate (host instructions per block, tools/emu/README.md), its
# worst block against the 2.9 ms a block has. The firmware does the same work on every run of a script (simulated
# time), but the host's instruction counter now and then charges a block for something else (seen: one block in
# 23000 at 170 %, gone on the next run); so a run over the limit is repeated, up to twice, and the lowest worst
# block counts: what every run has in common
peak_of() { sed -n 's/^cpu: host instructions per 128-frame block.*(\([0-9]*\) % \/ \([0-9]*\) %).*/\2/p' "$1"; }
cpu() {   # cpu NAME LIMIT SCRIPT
    pct=$(peak_of "$OUT/$1.log")
    for again in 2 3; do
        [ -n "$pct" ] && [ "$pct" -lt "$2" ] && break
        "$EMU" --headless --script "$3" >"$OUT/$1.cpu$again.log" 2>&1
        p2=$(peak_of "$OUT/$1.cpu$again.log")
        [ -n "$p2" ] && { [ -z "$pct" ] || [ "$p2" -lt "$pct" ]; } && pct=$p2
    done
    [ -n "$pct" ] && [ "$pct" -lt "$2" ] \
        && ok "$1: the audio block's device estimate peaks at $pct % of its budget (limit $2 %)" \
        || bad "$1: the audio block's device estimate peaks at ${pct:-?} % (limit $2 %) on every run"
    [ "$(num 'voices shed on overload' "$OUT/$1.log")" = 0 ] && ok "$1: no voice shed on overload" || bad "$1: voices shed"
    tm=$(num 'most in a frame' "$OUT/$1.log")
    [ "${tm:-999}" -le 112 ] && ok "$1: at most $tm tiles (of 225) sent to the LCD in a frame" || bad "$1: $tm tiles in a frame"
}

echo "the first slice (pm_slice.txt): Cat in SYNTH, a note, held keys, BEAT, DRUMS, BUSY, the pets"
run slice tools/emu/scripts/pm_slice.txt
for s in boot idle note hold beat busy pattern drums dog llama monkey; do
    grep -q "^screenshot: $OUT/$s.ppm" "$OUT/slice.log" && [ -s "$OUT/$s.ppm" ] || bad "no screenshot $s.ppm"
done
sed -n '/^screenshot: .*hold.ppm/,/^screenshot: .*beat.ppm/p' "$OUT/slice.log" | grep 'pm: held' | tail -1 \
    | grep -q '(engine holds 0) phrase 0  synth voices 0 ' \
    && ok "slice: 6 s after the held keys' release: no note on, no synth voice" || bad "slice: a note outlived its keys"
echo "the backing takes the four KNOBs while PLAY is on (pm_beatknobs.txt)"
run beatknobs tools/emu/scripts/pm_beatknobs.txt
grep -q 'mode synth pet cat .*beat 1 .*bpm 136 .*speed 8 busy 6 bounce 0 squish 0 .*wobble 0 .*length 0 .*groove 1' "$OUT/beatknobs.log" \
    && ok "beatknobs: SYNTH+beat: K1 tempo, K2 the groove's PATTERN, K4 BUSY (WOBBLE/LENGTH/SQUISH untouched)" \
    || bad "beatknobs: SYNTH+beat mapping wrong (see $OUT/beatknobs.log)"
grep -q 'beat 0 .*busy 6 .*squish 0 .*wobble 1 .*length 1 .*groove 1' "$OUT/beatknobs.log" \
    && ok "beatknobs: beat off: K2/K4 are WOBBLE/LENGTH again (GROOVE/BUSY kept)" \
    || bad "beatknobs: beat-off mapping wrong (see $OUT/beatknobs.log)"
grep -q 'mode drums pet octopus .*beat 1 .*sound 1 .*pattern 1' "$OUT/beatknobs.log" \
    && ok "beatknobs: DRUMS+beat: K2 PATTERN, K4 KITS" \
    || bad "beatknobs: DRUMS+beat mapping wrong (see $OUT/beatknobs.log)"
[ "$(PM_EMU_MIDI=1 "$EMU" --headless --script tools/emu/scripts/pm_midi.txt --wav "$OUT/midi.wav" 2>&1 | tee "$OUT/midi.log" | grep -c '^expect .*: ok')" = 4 ] \
    && grep 'pm: held' "$OUT/midi.log" | tail -1 | grep -q 'notes-on 3 (engine holds 0) phrase 0  synth voices 0 drum voices 0' \
    && grep 'pm: drum' "$OUT/midi.log" | tail -1 | grep -q 'drum hits 2 ' \
    && ok "MIDI in: channel 1 plays the synth, channel 10 the kit, CC 123 lets go; nothing left sounding" \
    || bad "MIDI in (see $OUT/midi.log)"
mkdir -p "$OUT/rigs"
"$EMU" --headless --script tools/emu/scripts/pm_rigs.txt >"$OUT/rigs.log" 2>&1
# per pet, in the script's order: just arrived, at rest, one key held, three keys held, the beat alone, 22 s of nothing
got=$(grep '  pet: rig' "$OUT/rigs.log" | sed 's/.*rig \(-*[0-9]*\) face \([0-9]\) anim \([0-9]\).*/\1:\2:\3/' | tr '\n' ' ')
want=""
for r in 0 1 2 3 4 5; do want="$want$r:4:0 $r:N:0 $r:3:1 $r:2:2 $r:N:1 $r:5:0 "; done
[ "$(echo "$got" | sed 's/:[01]:\([01]\) /:N:\1 /g')" = "$want" ] \
    && ok "the six rigs: monkey, cat, dog, llama, bird, stork each on its own rig; surprised on arrival, neutral (or a blink) at rest, sing for a held note, happy and dancing for three, sleepy after 20 s" \
    || bad "rigs and faces: got $got"

# the engine and the scale follow the preset: cat ANALOG 0, dog TRIO 6, llama PHYS 9, bird and monkey FM6 12;
# the stork's leads are ANALOG and carry their makam (Hicaz 1, Rast 2, Ussak 3), its drone PHYS 9 with
# Hicaz's map; stepping SOUND within a pet stays on its engine, and crossing back to the cat is ANALOG again
"$EMU" --headless --script tools/emu/scripts/pm_engines.txt >"$OUT/engines.log" 2>&1
got=$(grep '  pm: mode' "$OUT/engines.log" | sed 's/.*pet \([a-z]*\) eng \([0-9]*\) scale \([0-9]*\).*sound \([0-9]*\).*/\1:\2:\3:\4/' | tr '\n' ' ')
want="cat:0:0:4 dog:6:0:8 llama:9:0:12 bird:12:0:16 stork:0:1:20 stork:0:2:21 stork:0:3:22 stork:9:1:23 frog:14:0:24 owl:13:0:28 turtle:0:0:32 octopus:0:0:0 octopus:0:0:1 monkey:12:0:0 cat:0:0:4 dog:6:0:8 "
[ "$got" = "$want" ] \
    && ok "the engine and scale follow the preset: all ten pets cycle (including Octopus drums + kit stepping)" \
    || bad "engines: got $got"
quiet slice
cpu slice 70 tools/emu/scripts/pm_slice.txt

# the OWL's group (engine 13, the VA sounds): select the owl, then step through CLOUDPAD, BELLS, SOFTAAH,
# HOLLOW — each pet only plays its own four
"$EMU" --headless --script tools/emu/scripts/pm_va.txt --wav "$OUT/va.wav" >"$OUT/va.log" 2>&1
got=$(grep '  pm: mode' "$OUT/va.log" | sed 's/.*pet \([a-z]*\) eng \([0-9]*\) scale \([0-9]*\).*sound \([0-9]*\).*/\1:\2:\3:\4/' | tr '\n' ' ')
want="owl:13:0:28 owl:13:0:28 owl:13:0:29 owl:13:0:29 owl:13:0:30 owl:13:0:30 owl:13:0:31 owl:13:0:31 owl:13:0:28 owl:13:0:28 "
[ "$got" = "$want" ] \
    && ok "the owl's VA group: CLOUDPAD, BELLS, SOFTAAH, HOLLOW on engine 13, wrapping within the owl's own four" \
    || bad "VA group: got $got"
quiet va
cpu va 70 tools/emu/scripts/pm_va.txt

# the STRUM style (GLO): the white keys pluck the pet's chord; a swipe strums it, the repeat sings it back
# after the pause, a new press yields to it, and EDIT leaves for TALK
"$EMU" --headless --script tools/emu/scripts/pm_strum.txt --wav "$OUT/strum.wav" >"$OUT/strum.log" 2>&1 \
    && ok "strum: exit 0 ($(grep -c '^expect .*: ok' "$OUT/strum.log") expectations met)" || bad "strum: exit $? (see $OUT/strum.log)"
grep '  pm: mode' "$OUT/strum.log" | head -1 | grep -q 'style 3' \
    && ok "GLO enters the STRUM style (style 3)" || bad "GLO did not enter STRUM: $(grep '  pm: mode' "$OUT/strum.log" | head -1)"
n=$(grep -c '^expect sound .*: ok' "$OUT/strum.log")
[ "$n" = 6 ] && ok "the swipe and the new press all sounded (6 of 6)" || bad "$n of 6 presses sounded"
got=$(grep '  pm: held' "$OUT/strum.log" | sed 's/.*notes-on \([0-9]*\).*/\1/' | tr '\n' ' ')
want="0 5 10 11 11 "
[ "$got" = "$want" ] \
    && ok "the strum: 5 plucks, the repeat sings the 5 back after the pause (10), the new press yields (11)" \
    || bad "strum notes-on: got $got, want $want"
grep '  pm: mode' "$OUT/strum.log" | tail -1 | grep -q 'style 2' \
    && ok "EDIT leaves STRUM for TALK" || bad "EDIT did not leave STRUM"
quiet strum
cpu strum 70 tools/emu/scripts/pm_strum.txt

# the RADIO world (ALGORITHM +12): the 1947 output color sounds, and the knob round to NIGHT bypasses it
"$EMU" --headless --script tools/emu/scripts/pm_radio.txt --wav "$OUT/radio.wav" >"$OUT/radio.log" 2>&1 \
    && ok "radio: exit 0 ($(grep -c '^expect .*: ok' "$OUT/radio.log") expectations met)" || bad "radio: exit $? (see $OUT/radio.log)"
got=$(grep '  pm: mode' "$OUT/radio.log" | sed 's/.*world \([0-9]*\).*/\1/' | tr '\n' ' ')
want="12 12 0 0 "
[ "$got" = "$want" ] \
    && ok "ALGORITHM reaches the RADIO world (12) and wraps round to NIGHT (0)" || bad "radio worlds: got $got, want $want"
n=$(grep -c '^expect sound .*: ok' "$OUT/radio.log")
[ "$n" = 4 ] && ok "the radio color and NIGHT both sound (4 of 4)" || bad "$n of 4 presses sounded"
quiet radio
cpu radio 70 tools/emu/scripts/pm_radio.txt

# the TURTLE's group (the drones, mined from GR!MM): select the turtle, then MONK (ANALOG), DEEPWELL (FM6),
# IRONLUNG and BOWBELL (PHYS), each sounding when held
"$EMU" --headless --script tools/emu/scripts/pm_drones.txt --wav "$OUT/drones.wav" >"$OUT/drones.log" 2>&1 \
    && ok "drones: exit 0 ($(grep -c '^expect .*: ok' "$OUT/drones.log") expectations met)" || bad "drones: exit $? (see $OUT/drones.log)"
got=$(grep '  pm: mode' "$OUT/drones.log" | sed 's/.*pet \([a-z]*\) eng \([0-9]*\) scale \([0-9]*\).*sound \([0-9]*\).*/\1:\2:\3:\4/' | tr '\n' ' ')
want="turtle:0:0:32 turtle:0:0:32 turtle:12:0:33 turtle:12:0:33 turtle:9:0:34 turtle:9:0:34 turtle:9:0:35 turtle:9:0:35 turtle:0:0:32 turtle:0:0:32 "
[ "$got" = "$want" ] \
    && ok "the turtle's drones: MONK (ANALOG), DEEPWELL (FM6), IRONLUNG and BOWBELL (PHYS), wrapping within the turtle's own four" \
    || bad "drones: got $got"
n=$(grep -c '^expect sound .*: ok' "$OUT/drones.log")
[ "$n" = 4 ] && ok "all four drones sound when held (4 of 4)" || bad "$n of 4 drones sounded"
quiet drones
cpu drones 70 tools/emu/scripts/pm_drones.txt

# the FROG's group (engine 14, the ladder): select the frog, then LADDER, BASS, SOLO, ACID each sounding
# when held, plus a three-key chord at the poly cap
"$EMU" --headless --script tools/emu/scripts/pm_moog.txt --wav "$OUT/moog.wav" >"$OUT/moog.log" 2>&1 \
    && ok "moog: exit 0 ($(grep -c '^expect .*: ok' "$OUT/moog.log") expectations met)" || bad "moog: exit $? (see $OUT/moog.log)"
got=$(grep '  pm: mode' "$OUT/moog.log" | sed 's/.*pet \([a-z]*\) eng \([0-9]*\) scale \([0-9]*\).*sound \([0-9]*\).*/\1:\2:\3:\4/' | tr '\n' ' ')
want="frog:14:0:24 frog:14:0:24 frog:14:0:25 frog:14:0:25 frog:14:0:26 frog:14:0:26 frog:14:0:27 frog:14:0:27 frog:14:0:27 frog:14:0:24 frog:14:0:24 "
[ "$got" = "$want" ] \
    && ok "the frog's ladder group: LADDER, BASS, SOLO, ACID on engine 14 (a three-key chord at the poly cap), wrapping within the frog's own four" \
    || bad "moog: got $got"
n=$(grep -c '^expect sound .*: ok' "$OUT/moog.log")
[ "$n" = 5 ] && ok "all four ladder presets and the three-key chord sound (5 of 5)" || bad "$n of 5 ladder expectations sounded"
quiet moog
cpu moog 70 tools/emu/scripts/pm_moog.txt

# the JUNGLE world (ALGORITHM +8): the tape delay (wow, flutter, saturated feedback) and the glue
# compressor on the whole mix, after X0X; the pentatonic critters under them (no rain bed); the knob round wraps
# to NIGHT, which bypasses the insert
"$EMU" --headless --script tools/emu/scripts/pm_jungle.txt --wav "$OUT/jungle.wav" >"$OUT/jungle.log" 2>&1 \
    && ok "jungle: exit 0 ($(grep -c '^expect .*: ok' "$OUT/jungle.log") expectations met)" || bad "jungle: exit $? (see $OUT/jungle.log)"
got=$(grep '  pm: mode' "$OUT/jungle.log" | sed 's/.*world \([0-9]*\).*/\1/' | tr '\n' ' ')
want="8 8 8 0 0 "
[ "$got" = "$want" ] \
    && ok "ALGORITHM reaches the JUNGLE world (8) and wraps round to NIGHT (0)" || bad "jungle worlds: got $got, want $want"
n=$(grep -c '^expect sound .*: ok' "$OUT/jungle.log")
[ "$n" = 5 ] && ok "the jungle tape+compressor and NIGHT both sound (5 of 5)" || bad "$n of 5 presses sounded"
quiet jungle
cpu jungle 70 tools/emu/scripts/pm_jungle.txt

# the STORM world (ALGORITHM +9): musical thunder only — a low sine sweep (160 -> 70 Hz) every few
# seconds while played, no rain/rumble noise beds
"$EMU" --headless --script tools/emu/scripts/pm_storm.txt --wav "$OUT/storm.wav" >"$OUT/storm.log" 2>&1 \
    && ok "storm: exit 0 ($(grep -c '^expect .*: ok' "$OUT/storm.log") expectations met)" || bad "storm: exit $? (see $OUT/storm.log)"
got=$(grep '  pm: mode' "$OUT/storm.log" | sed 's/.*world \([0-9]*\).*/\1/' | tr '\n' ' ')
want="9 9 9 9 9 "
[ "$got" = "$want" ] \
    && ok "ALGORITHM reaches the STORM world (9) and stays there" || bad "storm worlds: got $got, want $want"
n=$(grep -c '^expect sound .*: ok' "$OUT/storm.log")
[ "$n" = 6 ] && ok "the storm thunder world sounds (6 of 6)" || bad "$n of 6 presses sounded"
quiet storm
cpu storm 70 tools/emu/scripts/pm_storm.txt
# the thunder itself: low-band energy (below 120 Hz) in the gaps between presses, and none in the last second
if python3 - "$OUT/storm.wav" <<'EOF'
import wave, struct, math, sys
w = wave.open(sys.argv[1]); n = w.getnframes(); fs = w.getframerate(); ch = w.getnchannels()
s = struct.unpack('<%dh' % (n * ch), w.readframes(n))
mono = [(s[i * ch] + s[i * ch + 1]) / 2 for i in range(n)]
a = math.exp(-2 * math.pi * 120 / fs); lp = 0.0; low = []
for x in mono:
    lp = (1 - a) * x + a * lp; low.append(lp)
win = fs // 10; gaps = 0
for t in range(n // win):
    seg = low[t * win:(t + 1) * win]
    rms = math.sqrt(sum(x * x for x in seg) / len(seg))
    if rms > 100 and 3.0 < t / 10 < 28.0:   # inside the hands-off gaps, away from the presses
        gaps += 1
print(f"  storm: {gaps} low-band windows in the gaps")
sys.exit(0 if gaps >= 3 else 1)
EOF
then ok "storm: thunder sounds in the gaps between presses (low-band energy found)"
else bad "storm: no thunder found in the gaps"
fi

# the HIDDEN DAD (pm_engine.h PM_DAD): hold HOME 2 s summons him — his piano, 12-TONE, dry NIGHT, silent,
# no auto-repeat; SOUND wraps his 34-preset stash; hold again or turn PET sends him back (pet, 12-TONE,
# world restored); the PET wheel skips him
run dad tools/emu/scripts/pm_dad.txt
got=$(grep '  pm: mode' "$OUT/dad.log" | sed 's/.*pet \([a-z]*\).*sound \([0-9]*\).*world \([0-9]*\).*/\1:\2:\3/' | tr '\n' ' ')
want="cat:4:0 dad:36:0 dad:37:0 dad:36:0 dad:36:0 dad:36:0 cat:4:0 monkey:0:0 dad:36:0 monkey:0:0 "
[ "$got" = "$want" ] \
    && ok "the hidden dad: hold HOME summons him (piano 36, dry NIGHT 0), SOUND wraps his stash, hold or PET sends him back, the wheel skips him" \
    || bad "dad: got $got, want $want"
got=$(grep '  pm: held' "$OUT/dad.log" | sed 's/.*notes-on \([0-9]*\).*/\1/' | tr '\n' ' ')
want="0 0 0 0 1 1 1 1 1 1 "
[ "$got" = "$want" ] \
    && ok "dad: no auto-repeat — notes-on stays at 1 through the 2.6 s pause (PM_REPEAT_WAIT 2000 ms)" \
    || bad "dad: auto-repeat sang back (notes-on $got)"
[ "$(grep -c '^expect led SEQ on .*: ok' "$OUT/dad.log")" = 1 ] && [ "$(grep -c '^expect led SEQ dim .*: ok' "$OUT/dad.log")" = 1 ] \
    && ok "dad: 12-TONE lights on him and goes dim when he leaves" || bad "dad: the 12-TONE LED did not follow"
[ "$(grep -c '^expect sound .*: ok' "$OUT/dad.log")" = 1 ] \
    && ok "dad: his piano sounds" || bad "dad: his piano did not sound"

echo "every key, both modes, the beat off and on (pm_keys.txt)"
run keys "$OUT/pm_keys.txt"
n=$(grep -c '^expect sound .*: ok' "$OUT/keys.log")
[ "$n" = 108 ] && ok "108 presses sounded (27 keys x SYNTH, DRUMS x beat off, on)" || bad "$n of 108 presses sounded"
n=$(grep -c '^expect led .* on .*: ok' "$OUT/keys.log")
[ "$n" = 108 ] && ok "108 held keys lit their LED" || bad "$n of 108 held keys lit their LED"
quiet keys

echo "random playing for 60 s, then hands off (pm_mash.txt)"
run mash "$OUT/pm_mash.txt"
quiet mash
cpu mash 70 "$OUT/pm_mash.txt"
grep 'pm: mode' "$OUT/mash.log" | tail -1 | grep -q 'speed 0 busy 2 bounce 0 squish 0 sound \(0\|4\|8\|12\|16\|20\) tone 0 wobble 0 space 0 length 0 world \([0-9]\|1[01]\)' \
    && ok "HOME: every knob back at its familiar setting" || bad "HOME left a knob turned"

echo "the heaviest load (pm_load.txt): FM6 voices at their cap with the phrase, the busiest beat, 13 drum keys repeating"
run load "$OUT/pm_load.txt"
grep -q 'synth voices [6-8] ' "$OUT/load.log" \
    && ok "the synth's voices were full: $(grep -o 'synth voices [0-9]*' "$OUT/load.log" | head -1) of 8" \
    || bad "the load script did not fill the synth's voices"
quiet load
cpu load 80 "$OUT/pm_load.txt"

echo "determinism"
"$EMU" --headless --script tools/emu/scripts/pm_slice.txt --wav "$OUT/again/slice.wav" --shot "$OUT/again/end.ppm" >/dev/null 2>&1
"$EMU" --headless --script tools/emu/scripts/pm_slice.txt --wav "$OUT/again/slice2.wav" --shot "$OUT/again/end2.ppm" >/dev/null 2>&1
cmp -s "$OUT/again/slice.wav" "$OUT/again/slice2.wav" && cmp -s "$OUT/slice.wav" "$OUT/again/slice.wav" \
    && ok "the same audio on every run" || bad "the audio differs between runs"
cmp -s "$OUT/again/end.ppm" "$OUT/again/end2.ppm" && ok "the same LCD on every run" || bad "the LCD differs between runs"

[ $fail -eq 0 ] && echo "PASS" || echo "FAIL"
exit $fail
