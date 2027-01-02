# PurpleMonkey FM-1: design, architecture, status

A firmware for the M-VAVE FM-1 for a small child (about one year and up) who likes pressing the membrane keys,
turning knobs and playing drums. FM6 synthesis, synthesised drums, four animal friends, a screen that answers the
music. The brief is [`CLAUDE_HANDOFF.md`](../CLAUDE_HANDOFF.md); this file says what was built from it, where it
differs, and what has and has not been checked.

**On hardware:** the 0.10 package was installed on the owner's FM-1 on 2026-10-09 and runs there; the sounds and
the voice were judged by ear by the owner. Everything else below was verified on the Mac emulator (the same
firmware sources with a host HAL); nothing has been measured on the device (see "Not verified"). 0.12 (the newer
flash chip 0xB36014, and the flash driver's erase wait: `docs/INSTALL-COMPAT.md`, "A second flash chip") has not
been installed on a unit; no unit with the newer chip has been available.

**2026-12-21, first flash of current main:** the unit was found running PurpleMonkey 0.12 (FM-1_927). Built from
the clean tree at `b92a91f` (`PYTHON=/usr/local/bin/python3 ./build.sh`, Docker + the JieLi toolchain; XIP 64.0 %,
RAM 41.4 %, POOL 76.8 %, all build checks ok; `tests/run_pm_tests.sh` 452,469 checks, 0 failed) and installed
with `tools/fm1_install.py build/purplemonkey.fwsc --yes`. The first attempt stalled after "switching to update
mode": the loader (`Felucca Update`, USB 1209:0002) sat on the bus but macOS never bound its interfaces, so the
installer timed out (exit 5). A USB replug fixed enumeration; the re-run found the unit in update mode, finished
the write (~25 min for 610 KB) and verified `done: the FM-1 runs FM-1_927`; an independent `--info` reads
`FM-1_927 [running] port: Felucca version: PurpleMonkey 0.1-dev`. Lesson recorded: keep the GUI emulator's
virtual MIDI ports (also named "ChoralRoot FM-1") stopped during a flash. The new sounds have not been judged by
ear on the device yet. A second package (the stork and bird pixel rigs + the VA group, 2026-12-21) is built and
ready at `build/purplemonkey.fwsc`; the owner deferred that flash.

## What it does now (stages 2 and 3 of the brief, with parts of 4 and 5)

| Control (printed name) | PurpleMonkey | |
| --- | --- | --- |
| the 27 keys | play: notes in SYNTH, drum sounds in DRUMS | the only things that play |
| FX | DRUMS | lit in DRUMS, a glow otherwise |
| SEL | SYNTH | lit in SYNTH, a glow otherwise |
| PLAY | BEAT: the backing on / off (the pet's groove in SYNTH, the click track in DRUMS) | orange LED lit while it plays, the green one on each beat |
| HOME | every knob but WORLD back to its familiar setting; **held 2 s: the hidden dad** (see below) | pet, mode, beat and world stay |
| SELECT | PET: Monkey, Cat, Dog, Llama, Bird, Stork, Frog, Owl, Turtle, round and round | its name shows for a second |
| ENV | KEYS | the keys play the scale (the bloom's bass, the repeat): lit when so |
| LFO | TUNE | any key plays the next note of a nursery tune; lit when so. Pressed again: the next of the three tunes the pet has in this world |
| PRESETS | SOUND | the synth's sound: a bank of 70 — nine groups of four (nine pets; each pet plays only its own four — the SOUND knob wraps within the group), then the hidden dad's thirty-four; its name shows; HOME and a pet change go to the pet's own |
| ALGORITHM | WORLD | the environment: night, sea, balloons, space, meadow, snow, canyon, candy, jungle, storm, spooky, circus, radio, round and round; neither HOME nor a pet change touches it |
| KNOB 1 | SPEED in DRUMS, in TUNE and while the beat plays, TONE in SYNTH keys with the beat off | 72 .. 136 BPM, 104 at HOME; the sound's own morph (soft .. bright, dry .. wide ..), 17 steps |
| KNOB 2 | PATTERN in DRUMS while the beat plays, CLICK in DRUMS with it off, the groove's PATTERN in SYNTH while the beat plays, WOBBLE otherwise | the click rhythm: STEADY, ROCK, LATIN, FOLK, BREAK, DEEP, EIGHT; the click voice: METRONOME, BEEP, CLAVE, COWBELL, RIM; the pet's three grooves (their names on the gauge); vibrato, none .. a lot |
| KNOB 3 | BOUNCE in DRUMS and while the beat plays, SPACE otherwise | straight .. a 2 : 1 shuffle; dry .. reverb and delay |
| KNOB 4 | the KITS in DRUMS while the beat plays (also on SOUND), the groove's BUSY in SYNTH while the beat plays, SQUISH in DRUMS with it off, LENGTH in SYNTH with the beat off | VINTAGE, LATIN, 808, JAZZ, JUNGLE, DARBUKA, TOYBOX; the groove's density, 7 levels; the drums: woody and short .. round and rubbery; the notes' decay and release |
| MASTER | volume | |
| EDIT | TALK | a key says its letter (A .. Z, the 27th "yay") in a synthesized voice and shows it big; lit when so |
| GLO | STRUM | the white keys are the strings of the pet's chord harp: each press plucks the chord tone nearest the key's own pitch, so a finger running across the keys strums it upward; lit when so |
| SAVE ARP SEQ REC OCT- OCT+ | nothing | dark |
| OCT- + OCT+ + HOME held 5 s | the platform's update mode | three buttons, not upstream's two; a countdown shows from 2 s, letting go cancels |
| a MIDI keyboard on USB or the TRS jack | plays the pet's synth voice chromatically; channel 10 plays its kit (GM map) | changes nothing else; CC 120 / 123 let go |
| USB audio to a computer | records the master (channels 1-2) and the synth alone (3-4) | upstream's recording device, still named "ChoralRoot In" |

It powers on as the Cat in SYNTH with the beat stopped (never the hidden dad — he is only summoned). There is no menu, nothing to save, nothing to erase.

**SYNTH.** The white keys climb C major pentatonic from C3 to C6 (16 notes, three octaves); a black key plays the
note of the white key on its left. A press is a note at once — with the beat on, a press within 50 ms before a
sixteenth waits for that sixteenth (a light snap to the grid); every other press sounds at once. Two or more keys
held for half a second open a bass
an octave under the lowest held note (the bloom: a drone under the fingers that stays until the keys go and does
not chase them); nothing plays itself over the held notes. When the playing stops for two seconds, the pet sings
back what it just heard — the last phrase, softly, with its own timing (the repeat; it yields at once to any new
press, and sings once) — or, while the beat plays, on the grid: a phrase played with the beat on starts on the
same beat of the two-bar pattern it was played on (the next boundary at that position, within two bars) and keeps
its exact grid rhythm, riding the clock (BOUNCE's swing included); a phrase played with the beat off starts on the next
sixteenth, each note snapped to its nearest. At most five notes sound from
held keys (a sixth releases the oldest; its key stays
lit); each further note is a little softer. Five keys and the bass are six of the eight FM6 voices.

**SONG.** With the beat on, a chord a bar goes round, four bars long and the pet's own (Monkey I IV I V, Cat I vi
IV V, Dog I V vi IV, Llama I IV vi IV in C), and a bass note plays the chord's root on beats 1 and 3 (C2 .. A2).
Every note of the pentatonic scale fits every one of those chords, so whatever bar a key lands in, it belongs.

**TALK (EDIT).** Each key says the name of its letter, A to Z from the lowest key up, the 27th says "yay"; the
letter shows big for a moment and the pet mouths it. The voice is linear predictive speech, the way the talking
toys of 1978 spoke: each word was said once and analysed by `tools/gen_pm_speech.py` into a frame of numbers every
12.5 ms (how loud, the pitch or "no pitch: a hiss", ten reflection coefficients for the shape of the mouth), and
`pm_speech.c` plays the frames back at 8 kHz: a chirp once a pitch period (or noise) through a ten-stage lattice
filter, the numbers moving in straight lines between frames, the pitch in 31 steps. That is where the sound of
those toys comes from: the buzz, the stepped pitch, nothing above 4 kHz. The 33 words (the 26 letters, YAY,
MONKEY, CAT, DOG, LLAMA, HELLO, BYE) are 6.7 KB in `firmware/src/pm_speech_data.h`; the voice costs about a tenth
of an FM voice and goes into the mix dry (no reverb: a word in a room is harder to make out). The toys' frames
were 25 ms; at half that the consonants of a short word stay apart from its vowels, and the words are spoken
slower than the letters (`--word-rate`). The same voice says the pet's name when a pet is chosen (a quarter
second after the turning stops); power-on stays silent — the name only shows on the screen. A new word is a line in the tool's `WORDS`; `--pitch`, `--bend`
(how much of the spoken rise and fall is kept) and `--preemph` (brightness) change the voice; `--src DIR` takes
your own recordings instead. `tests/pm_speech_test.c` renders every word on the host to `build/host/pm_speech.wav`
(bounded, ending in silence, no step when one word cuts another, any bits at all a word that ends).

**Where the spoken words came from.** The header in the tree was analysed from macOS's `say` (the voice Reed, US
English; the letters at 150 words a minute, the words at 80). What ships is the analysis (pitch, loudness and
filter numbers every 12.5 ms, re-pitched and played through a chirp at 8 kHz), not Apple's audio, and it does not
sound like that voice; the project's owner's judgement is that this raises no licensing issue, and 0.10 ships
with it. To use another voice, record the 33 words and run `tools/gen_pm_speech.py --src DIR`. Nothing from a Speak &
Spell is in here: no ROM, no table of its chip; the frame layout follows the TMS5100's, the numbers are the tool's.

**TUNE (LFO).** Any key plays the next note of a nursery tune, so mashing one key plays the whole melody; a held
key plays it on by itself at SPEED (KNOB 1 in TUNE); the high half of the keyboard an octave up. The tune's
name takes the mode word's place; at its end it comes round. Each pet has three tunes in each world (24
combinations, drawn from a library of twelve: Twinkle, Mary Had a Little Lamb, Row Your Boat, Frère Jacques,
Old MacDonald, London Bridge, Hot Cross Buns, Itsy Bitsy Spider, Three Blind Mice, Ode to Joy, Jingle Bells,
Skip to My Lou); TUNE again steps to the next, a new world starts at its first. The song's bass follows the
tune's own chords. KEYS (ENV) brings the scale back. There is no repeat and no bloom in TUNE.

**STRUM (GLO).** The white keys are the strings of a chord harp: each press plucks the chord tone nearest the
key's own pitch (a black key plucks the string of the white key on its left, as everywhere else), so a finger
running across the keys strums the pet's chord upward. The chord is the pet's own, picked consonant (Monkey C
major, Cat A minor, Dog F major, Llama D add9, Bird G major, Stork D major — inside its Hicaz); a
one-year-old cannot hold a chord key while swiping, so nothing needs holding. The voicing is ported from FoMni
(charlesvestal/fm1-fomni, GPL-3.0-only: its `fold()` and chord-tone table verbatim, the window scheme adapted
to these 16 white keys; FoMni itself after Chordian, CC0, and the OM-84/OM-108 strumplate layout — facts).
The bloom and the repeat work in STRUM as in KEYS: held strings open the bass drone, and after two seconds of
quiet the pet sings the strum back. At most five strings sound from held keys, as in KEYS.

**DRUMS.** Nine sounds three times over (kick, hat, snare, low tom, rim, high tom, conga, shaker, cowbell; the second
and third groups vary them and tune the toms and congas higher). A press is a hit at once — with the beat on, a
press within 50 ms before a sixteenth waits for it (the same light snap as the synth's).
A key held past 280 ms repeats on the clock with its sound's own rhythm (kick on the beats, snare on 2 and 4, hats
between, clave on the rim ..), so several held keys make a groove. A sound hits at most once a step and at most five
hits share a step (the beat's click sits outside those caps, so it never drops out). The repeats run whether or not
the beat does.

**BEAT.** From its first step the moment PLAY is pressed; the clock is never restarted by a mode or pet change. In
SYNTH it is one of the pet's three two-bar grooves (KNOB 2 while the beat plays picks the groove, its name on the
gauge; BUSY on KNOB 4 sets how much of it plays): BUSY's lowest level is the anchor (kick and backbeat), each
level adds hits and removes none, and a change waits for the next beat. In DRUMS it is a click track instead — a
metronome, not a
groove: one voice (KNOB 2 with the beat off: METRONOME, BEEP, CLAVE, COWBELL, RIM — fixed sounds of their own,
centred and untouched by SQUISH) playing a rhythm (KNOB 2 while the beat plays: STEADY's quarters with the bar's
first accented an octave up, ROCK's eighths with the backbeat accented, LATIN's son clave, FOLK's low-high
boom-chick), or BREAK, DEEP, EIGHT — the octopus's three grooves at full density — on the kit KNOB 4 selects while
the beat plays
(VINTAGE .. TOYBOX, also on SOUND). A voice or pattern change waits for the next beat; kit and SQUISH changes are
heard at once. While the beat plays, the four KNOBs are its controls (the table above); with the beat off they are
the sound's again. The three grooves, in KNOB 2's order: Monkey CLAVE / BOUNCE / CALL, Cat NIGHT / PURR / POUNCE,
Dog CHIP / WALKIES / ZOOM, Llama RIDE / ORBIT / SPIT, Bird TOYBOX / CHIRP / NEST, Stork DARBUKA / MAKAM / ZILS,
Frog SWAMP / LILY / CROAK, Owl LULLABY / HOOT / NIGHT, Turtle PLOD / BRUSHES / SWIM (ambient sticks and brushes),
Octopus BREAK / DEEP / EIGHT.

**Pets and sounds.** Each pet has a drum kit and three grooves: Monkey the LATIN kit, Cat the VINTAGE (rhythm box) kit,
Dog the 808 kit, Llama the JAZZ kit, Frog the JUNGLE kit, Owl the VINTAGE kit, Turtle the JAZZ kit; Octopus takes
any of the seven kits on SOUND or on KNOB 4 while the beat plays, and its beat is the click track above (BREAK, DEEP, EIGHT are its three grooves). The synth's
sound is one of a bank of 36 (`tools/gen_pm_patches.py`), nine
groups of four — nine pets, each playing only its own four (the SOUND knob wraps within the group):
Monkey a
kalimba, marimba, toy piano, steel pan; Cat a warm saw lead, an accordion musette, a pluck, a sine key (ANALOG);
Dog chip leads, a sync lead, a chip flute, a chip bass (TRIO); Llama a singing bowl, a gong, a koto, a
sympathetic drone (PHYS); Bird blorp, coo, peep, warble (the chirp-marimba family); Stork its three makam leads
and the bowed leylek drone; Frog the ladder group (FMini-1's Minimoog ladder filter, engine 14) — LADDER, BASS,
SOLO, ACID; Owl the VA group (engine 13) — CLOUDPAD, BELLS, SOFTAAH, HOLLOW (soft virtual-analog night sounds); Turtle the
drones mined from GR!MM — MONK (ANALOG), DEEPWELL (FM6), IRONLUNG and BOWBELL (PHYS). Each pet's SOUND steps
through its own four, round and round; a pet change and HOME go to the pet's own. In SYNTH the four
KNOBs are the sound's: TONE is one knob per sound with its own recipe of FM6's bounded macros (modulator level,
ratio and envelope, feedback, detune spread, decay and release), so at either end the sound is still the sound;
WOBBLE adds vibrato; SPACE moves the reverb around the pet's own and adds a delay past the middle; LENGTH shortens
or lengthens every note. While the beat plays, the four KNOBs are the backing's — in DRUMS (SPEED, PATTERN, BOUNCE,
the KITS on KNOB 4), in SYNTH the groove's (SPEED, PATTERN, BOUNCE, BUSY; the groove and the song's bass
keep playing) — and with the beat off they are the sound's again (TONE, WOBBLE, SPACE, LENGTH; in DRUMS SPEED,
CLICK, BOUNCE, SQUISH; in TUNE KNOB 1 is SPEED), the GROOVE/BUSY/CLICK/PATTERN settings kept.

**Worlds (ALGORITHM).** Thirteen environments, round and round, each the pet's: NIGHT (hills, a moon and stars,
fireflies; a note is a bubble), SEA (a sandy floor, seaweed swaying, fish crossing; a note an air bubble),
BALLOONS (green hills under a sun, clouds; a note a balloon on a string), SPACE (the moon's cratered surface, a
ringed planet, shooting stars; a note a twinkling star), MEADOW (hills under a sun, butterflies; a note a flower
growing by the pet), SNOW (snowy hills, falling flakes; a note a puff), CANYON (desert hills, a cactus, dust;
big dry echoes), CANDY (pink hills, lollipops, sprinkles), JUNGLE (green hills, vines, pentatonic critters —
bird chirps, water drops, insect tremolo, all on the C-major-pentatonic scale, only while the toy is played —
with a tape delay and glue compressor on the whole mix, after X0X: the dub echo and pump of jungle/DnB), STORM
(dark hills, lightning, musical thunder — a low sine sweep, no noise beds), SPOOKY (a green moon, ghosts), CIRCUS (red-and-cream tent stripes, confetti, fireworks) and RADIO
(1947: sepia hills under a low sun, dust motes in the lamplight; the whole mix through a valve amplifier and a
loudspeaker cabinet — the Clavioline's output color, ported from MammothCheese/clavioline, GPL-3.0-only). Each
world also changes the effect chain (docs/WORLD_EFFECTS.md): sends, the shared buses' own parameters, and a
master insert. In SPACE a note also sends a shooting star
across, and a snare or clap is a firework; in BALLOONS confetti, in MEADOW a burst of petals, in SEA bubbles up
from the floor, in SNOW puffs. The sky of each drifts slowly towards an accent colour. The Cat's own is NIGHT, the
Dog's BALLOONS, the Llama's SPACE, the Monkey's MEADOW.

**Screen.** The pet stands in its world and is never still. Its face is exactly what the Face editor makes it
(the firmware swaps nothing of its own: no ear flick on a note, no nose scrunch on a snare). Its three drawn poses are key frames: HELLO
at rest; PLAY while anything sounds, with TOGETHER as a flourish every fourth accent; TOGETHER and PLAY in turn,
turning round every four accents, with three keys held or the repeat singing. Between the key frames it is moved, not
redrawn: every hit squashes it into its knees and a spring throws it back up past its height; it leans to the other
side on each beat; a ripple runs up its body while it plays; at rest it breathes and waves every six seconds. It also
hops on every hit (highest for a snare); a bubble rises for each synth
note; a ripple under its feet for a kick; a star twinkles for a hat; a coloured pop for the other drums; four dots
count the beat; a knob shows its name and position for 1.3 s (SOUND: the sound's name, WORLD: the world's). Behind
it the world: its sky drifts a tile row at a time, and its movers (clouds, fish, shooting stars, butterflies, snow,
fireflies) drift in a few particle slots the sounds' notes and pops never take.

**LEDs.** White, three levels as the hardware has them (off, glow, lit): every key glows and is lit while it is held
and playing; the mode's button is lit; PLAY as above; unassigned buttons are dark.

## The hidden dad (easter egg, added 0.23)

Hold **HOME for 2 seconds** (the press itself still resets the knobs at once, as ever) and a secret eleventh
pet appears: **the dad** — a millennial dad in a sage polo shirt, khaki cargo shorts, cream crew socks worn
with brown leather sandals, a BBQ spatula in his right hand (`assets/purplemonkey/rig/dad/`, 18 parts, drawn
procedurally by `tools/make_rig_dad.py` on `tools/rig_art_lib.py`; his title sprite is the eleventh name in
`tools/gen_pm_sprites.py`). He is `PM_DAD` in `firmware/src/pm_engine.h`, last in the append-only pet enum.

- **Summoning** (`pm_ui.c` `pm_dad_summon`): posts PET PM_DAD, CHROM 1 and WORLD night (0) — **dry**: NIGHT
  has no insert and no offsets, and his own reverb send is 0 (`pm_sound.c` REV), so he starts with no echo,
  reverb or chorus at all; his SOUND goes to his own first preset. **Leaving** (`pm_dad_gone`): hold HOME 2 s
  again, or turn PET at all — he goes back to the pet, the 12-TONE setting and the world he came from
  (remembered in `pu.dad_prev_*`).
- **No auto-repeat** (0.24): he never sings a phrase back — the repeat's trigger and its recording are gated
  on `!pm_is_dad_pet` (`pm_engine.c`), and entering him clears any stale phrase (`pm_set_pet` calls
  `pm_repeat_stop`). He plays only what you play.
- **Never picked**: the PET wheel cycles `PM_NPET - 1` pets (he is last, so he is skipped), and the power-on
  pick is `seed % (PM_NPET - 1)`. Only an emulator `PM_STARTUP_PET_OVERRIDE` can boot him.
- **Silent**: his name shows as a title sprite but is never *said* — `PM_W_MONKEY + PM_DAD` would be
  `PM_W_HELLO`, so the name-say is guarded (`pm_ui.c`) and no word of his is generated.
- **His defaults**: a real grand piano (FM6, preset 36 = `PM_DAD_PRESET_HOME`), 12-TONE chromatic, the dry
  night world, chord C major, progression I–V–vi–IV, grooves COOKOUT / DADBOP / SLIPPY, tunes automatic.
- **His stash**: SOUND wraps within his own thirty-four presets (`PM_NDAD_PRESETS`, bank indices 36..69) — his
  piano, then thirty-three synthesized homages of classic timbres: CHIME, WINDOW, KIDS, ELECFEEL, ROYGBIV,
  SLIPPERY, ONDES, PROPHET, AXEL, CARS, CLOUDS, BLADER, RDYFLOOR (the ladder engine's fifth patch), DPIPAMH,
  CAFEMAR, TAKONME (0.23), then JUSTCANT, ITSASIN, RESPECT, ENOLAGAY, WANTME, EUROEXP, ROBOTS, ONEMORE,
  DANCE, NITECALL, REMINDME, FEMME, PRETEND, FRIENDS, HALCYON, BLUEMON, FEELLOVE (0.25: the 80s synthpop,
  French touch and reserves packs). BLUEMON and FEELLOVE approximate the Blue Monday / I Feel Love basses on
  the LOFI chip arpeggiator (ARP OCT = root-octave-root; the arp runs at its own chip rate, not synced to the
  beat), NITECALL cycles a minor triad (ARP MIN), and ROBOTS plays the Robots melody as a plain chip pulse —
  no vocoder. The gauge draws smaller dots past twenty presets so the dense stash still reads. Timbres only
  — no sample of any record (the Orb's interview voice, Lansky's "Mild und
  Leise" and the like stay out; a timbre is not copyrightable, a recording is). Grit is baked into the
  patches (ANALOG's in-engine DRV), so no world changes sound for him.
- **Deliberately off the GitHub Pages site**: the landing page, its labels and the web emulator's legend do
  not mention him (the wheel still honestly says ten animals); this section, `docs/releases/0.23.md` and the
  AGENTS.md deviation note are the documentation. The web emulator bundle builds from the same firmware, so
  the gesture works there too — unlabeled.

## Architecture

One compilation unit as upstream: [`firmware/src/purplemonkey.c`](../firmware/src/purplemonkey.c).

```
keys, buttons, knobs ─ pm_ui.c (main loop) ── pm_post ──▶ ring ──▶ pm_out.c (audio ISR, every 32 samples)
                          ▲    │                                    │  pm_engine.c: keys, clock, pattern,
                 pm_snap  │    └─ pm_sound.c: pet's patch,          │              repeats, phrase
              (IRQ off)   │       SOUND, TONE .. ─▶ FM6 part 0     ├─ notes ─▶ voice.c ─▶ FM6 (eng_fm6.c)
                          └────────────────────────────────────────┤
   LCD ◀─ pm_ui.c scene, 16 px tiles, ≤ 44 a frame                   └─ hits ──▶ pm_drum_synth.c, 6 voices
   LEDs ◀─ pm_ui.c                                                     both ─▶ fx.c mix, reverb, limiter ─▶ I2S
```

| File | What | From |
| --- | --- | --- |
| `pm_engine.c/.h` | the musical rules; plain C, no hardware | new |
| `pm_out.c` | the engine in the audio ISR; the drum voices and their mix; `events_block` | new, after ChoralRoot's `cr_out.c` |
| `pm_drum_synth.c` | the drum models | SLOOP's `drum_synth.c`, three marked changes |
| `pm_sound.c` | the bank of FM6 patches (SOUND), TONE, WOBBLE, SPACE, LENGTH | new |
| `pm_speech.c`, `pm_speech_data.h` | the voice (TALK, the pets' names): an LPC-10 player and its 33 words as frames, generated by `tools/gen_pm_speech.py` | new |
| `pm_ui.c` | input, LEDs, the scene and its tile renderer | new |
| `pm_shim.c` | the names `main.c` expects | new, after `cr_shim.c` |
| everything else in `firmware/` | boot, boot guard, LCD, input scan, audio ISR, voices, FM6, FX, USB, flash driver, update loader | ChoralRoot at `44453d0`, unchanged except `main.c` (one `#if` for the splash) |

ChoralRoot's instrument files (`cr_*.c`), its other engines' stores and its settings are still in the tree (the
ChoralRoot emulator and `FM1_UNIT=choralroot ./build.sh` still build, as the baseline) but are not in PurpleMonkey's
unit. See [`UPSTREAM.md`](UPSTREAM.md).

The drums are not a Felucca part: `fx.c` calls `events_block()` after clearing its mix buffers and before rendering
the parts, and PurpleMonkey's `events_block` adds the drum voices to the dry mix and the reverb send there. No
upstream DSP file was edited for it.

## Where this differs from the brief, and why

| Brief | Built | Why |
| --- | --- | --- |
| Speech cues "Monkey!" etc., with a 250 ms settle and coalescing | Not built. The name appears at once on every pet change and fades after 1.0 s | The recordings do not exist, and there is no sample path in the image (the SAMPLE engine is not built). The visual half needs no settle time: the last pet turned to is simply the one shown |
| "Start with a few carefully voiced sounds" | Four FM6 patches written for this (`tools/gen_pm_patches.py`), tuned by measuring attack, decay, release and level in the emulator, **not by ear** | Nobody has listened to them yet. Expect to revoice |
| "Layered animal animation" | Three drawn poses per animal as key frames, with procedural motion between them (squash and stretch, lean, ripple, turn, breathing). **No new frames were drawn**: there is no blink, no separate arm or tail, no in-between drawing | The approved sheet has three poses per animal and I cannot draw more. More poses in the same style would drop straight into `tools/gen_pm_sprites.py` (a box per pose) and the key-frame table |
| Holding several keys "brings friends / the full band into the scene" | The pet dances and turns; no other animals appear | One animated pet already repaints most of what a frame can send (see Budgets); friends need smaller sprites or a faster LCD path |
| Environments "change slowly through musical phrases"; snare "bounces scenery"; held notes "grow ribbons / flowers" | Fixed colours per pet; the snare is a bigger hop | Stage 5 |
| "Exact note / octave assignment remains to design" | White keys rising pentatonic C3..C6, black key = the white key to its left | Any flat hand lands on consonant notes; neighbouring keys never clash |
| "open voicing or a gentle phrase" | Both: a bass an octave under the lowest held note, and the phrase | |
| "With drums off, prefer a sustained evolving texture" | Long, soft, overlapping phrase notes at a quarter-note pace | It evolves by walking the held notes, not by changing timbre |
| Mode change: old voices released, held keys must be pressed again | As proposed | |
| "Decide and document sound-transition behavior" on a pet change | The new pet's patch replaces the old one **under** the sounding notes (an FM6 edit, not a program change): held notes carry on in the new voice, no cut. Drum voices already sounding finish in the old kit | Measured: loading as a program change cut the notes with a step three times the signal's own; the edit has none |
| Pattern changes "at musically appropriate boundaries" | BUSY, CLICK, PATTERN and GROOVE at the next beat; a pet's pattern at the next step; BOUNCE and SPEED at once (the clock position is kept) | |
| "Retain reliable platform ... USB/update ... behavior" | Boot, boot guard, update entry and loader are upstream's. USB audio recording and TRS MIDI in are kept. PurpleMonkey answers the installers' "which firmware is this?" (`pm_info.c`) and both installers know its name. Removed from the unit: settings and all stores, SAFE MODE's screen (the guard still counts and still falls back to the ROM loader after four failed boots), backup / restore (there is nothing to back up), the USB serial console, the panel calibration. The update gesture is OCT- + OCT+ + HOME | Nothing is stored, so there is nothing for SAFE MODE to protect or a backup to carry |
| "Use existing regression infrastructure" | ChoralRoot's emulator, script runner and CPU estimate are reused as they are; PurpleMonkey has its own firmware side for the emulator (`tools/emu/pm_*`) and its own tests | |
| MIDI | In: notes play the sounds (above); clock, program changes and other controllers are ignored. Out: nothing | A bigger keyboard can join in without being able to change the toy's state |

## Verified, and how

`sh tests/run_pm_tests.sh` (about two minutes):

- **Engine** (`tests/pm_engine_test.c`, built with `-Werror` and the address / undefined sanitizers; 452,419 checks):
  every key gives a note or hit on the press; notes are pentatonic and in range; six-note bound; softer with more
  notes; the bloom opens only its bass; the repeat fires after the pause, keeps the phrase's timing (on the grid
  while the beat plays: the same beat of the two-bar pattern it was played on, its exact grid rhythm kept; a phrase
  played with the beat off snaps to the nearest sixteenths), sings once and
  yields to a press; a press within 50 ms before a sixteenth waits for it while the beat plays, the rest sound at
  once; drum repeats only on their lane's steps; at most five hits and one per
  sound in a step; BEAT starts on its first kick; the step sequence is unbroken through 40 mode changes and 30 pet
  changes; each pet has three grooves and each BUSY level contains the one below; BUSY and GROOVE wait for the beat;
  in DRUMS the beat is the click track —
  one voice playing the pattern's rhythm, STEADY's accented bar starts, each pattern its own count over two bars,
  BREAK .. EIGHT the octopus's three grooves, a voice or pattern change waiting for the beat, no click with the beat
  off or in SYNTH;
  every knob clamps; tempo and step counts at
  both ends; 50 stop / starts; 400,000 random actions followed by hands off leave no note on, no repeat running and
  no key held; a key held past its age counter's limit (6.8 hours).
- **Emulator** (`tools/emu/test_pm.sh`, headless, simulated time, bit-identical between runs):
  the first slice end to end with LED expectations and ten screenshots; all 27 keys in both modes with the beat off
  (each must light its LED and produce sound) and on; 60 s of scripted random playing on every key, button and knob,
  then silence; the heaviest load. After each: no voice sounding, no input event lost, no sample at full scale,
  last second silent. The backing takes the four KNOBs while PLAY is on (`pm_beatknobs.txt`: in SYNTH+beat K1/K2/K4
  are tempo/the groove's PATTERN/BUSY with WOBBLE/LENGTH/SQUISH untouched, beat off they are WOBBLE/LENGTH again
  with GROOVE/BUSY kept,
  in DRUMS+beat K2/K4 are the PATTERN/KITS). Upstream's `tools/emu/wavclicks.py` finds no jump above half scale and no dropped block in
  any of the four recordings (its third check, "clicks", fires on every drum attack and is not used).
- **Upstream's own emulator suite** (`sh tools/emu/test.sh`, ChoralRoot) still passes in this tree.

Not verified: measurements on hardware (the audio block's real cost, LED brightness, LCD tearing, battery), the
browser installer over real USB, an install over each of the other firmwares. Whether a child likes it.

## Budgets

Device build, JieLi toolchain, `./build.sh`, 2026-12-21 (the VA engine enabled for the seventh sound group;
the ChoralRoot column is the older 2026-10-08 reference):

| | PurpleMonkey | ChoralRoot `44453d0` (same tree, `FM1_UNIT=choralroot`) | Limit |
| --- | --- | --- | --- |
| Flash (XIP: `.text` + `.ram_text` + `.data`) | 400,116 B (68.8 %) | 354,692 B (61.0 %) | 581,564 B |
| RAM (`.data` + `.bss`) | 40,712 B (41.4 %) | 79,420 B (80.8 %) | 98,304 B |
| POOL (big buffers) | 266,424 B (77.4 %) | 317,536 B (92.3 %) | 344,064 B |

Of the flash, the sprites are 121 KB (twelve poses at up to 120 x 120 and four names, one byte a pixel, spans).
Felucca's other engines (ANALOG, PHASE, LOFI, VOICE, TRIO, WHEEL, PHYS, NOISE) are still compiled in and mostly
unused — ANALOG, TRIO, PHYS and FM6 carry the pets, and the VA engine (eng_va.c, +20.8 KB XIP, +2.1 KB POOL)
joined them on 2026-12-21 for the seventh sound group; removing the rest would free flash and POOL for speech
samples.

Audio: the emulator's estimate of the device's cost per 128-frame block (host instructions scaled by upstream's
calibration, `tools/emu/README.md`; budget 2,902 us). **An estimate, calibrated by upstream for ChoralRoot's code,
not a measurement of this firmware on the device.**

| Script | Average | Worst block |
| --- | --- | --- |
| first slice | 10 % | 31 % |
| every key, both modes | 12 % | 29 % |
| 60 s random playing | 23 % | 36 % |
| heaviest: FM6 voices at their cap, keys held with the bloom's bass, busiest beat at the fastest tempo, then 13 drum keys repeating | 31 % | 49 % |

The worst-block figure moves by a few points between runs (the host's instruction counter); ChoralRoot's own
worst-case scripts, run in the same emulator from this tree, peak at 20 to 49 % (eight scripts, recorded in
[`baseline/`](baseline/)): PurpleMonkey's heaviest case costs about what ChoralRoot's does.

FM6 is capped at 8 voices (`FM6_POLY`, ChoralRoot's cap) and the drums at 6 (`PM_NDRUM`). The screen sends at most
84 of its 225 tiles a frame (21,504 pixels, about 29 ms of SPI at the panel's 12 MHz): enough for the whole pet,
which is repainted on each of its 20 animation frames a second while it moves. So while music plays the main loop
spends more than half its time feeding the LCD; the keys are scanned between tile runs and the audio is an
interrupt, but **this is the number most in need of a hardware measurement**: the 29 ms is computed from the SPI
clock, not measured, and if the real panel is slower the animation rate or the pet's size has to come down.

## Install, rollback

`./build.sh` writes `build/purplemonkey.fwsc`, identity `FM-1_927`. It has been installed on one FM-1 (the owner's,
2026-10-09). **Read this before installing it on another.**

- **The installers' safety check.** Every Felucca-based firmware reports an `FM-1_9xx` identity, which does not tell
  them apart, so upstream's installers ask the running firmware for its version text and refuse to install over one
  they cannot name (an FM-1 was bricked by an install over SLOOP). PurpleMonkey answers that query
  (`firmware/src/pm_info.c`: "PurpleMonkey <version>"), and `tools/fm1_install.py` and `web/fm1ota.js` in this tree
  accept it; they refuse the same firmwares upstream refuses. Tested on the host: the reply byte for byte, and the
  classifier on ten identities. **Not tested: the browser installer over real USB.** An installer from another tree
  (ChoralRoot's released web page, Felucca's) does not know the name and will refuse to install over PurpleMonkey
  unless forced; returning to the official V15 is never refused by any of them.
- Kept from upstream and unchanged: the boot guard (two crashes within 30 s of boot are counted; four enter the ROM
  loader), the build's own checks (image fits the slot, RAM and POOL limits, no ROM calls, the entry stub), the
  update loader, the installers' resume after an interrupted write.
- Upstream's warnings apply unchanged: [`INSTALL-COMPAT.md`](INSTALL-COMPAT.md) (units have been bricked by installs
  over some firmwares; charge fully; no hub; do not unplug), [`BOOT-SAFETY.md`](BOOT-SAFETY.md),
  [`UNBRICK-HANDOFF.md`](UNBRICK-HANDOFF.md).
- OCT- + OCT+ + HOME held for 5 s enters the ROM update mode (a countdown shows from 2 s; letting go cancels; a power
  cycle leaves it). OCT- + OCT+ held at power-on no longer runs a panel calibration.
- The USB device still enumerates under upstream's names ("ChoralRoot FM-1", recording device "ChoralRoot In"):
  the installers find the FM-1 by its port name, so the strings were left alone until that can be tried on a unit.

## Rigged pets

All five pets are rigs: body parts turned about joints by the firmware (`firmware/src/pm_rig.c`), built from the
articulated set `assets/purplemonkey/rig-64-modular/` (its README has the art's own notes). Monkey and cat have 21
parts, the dog 20, the llama 22: upper and lower limbs, hands, feet, and a head made of a blank shape with separate
ears, eyes, nose and mouth. The bird (added 2026-12-20) got its real art on 2026-12-21: a chunky flat pixel rig
`assets/purplemonkey/rig/bird/` from `tools/make_rig_bird_pixel.py`, cut from the nano banana sheet
`parts-source-pixel-v2.png` (identity ref the midnight concept, style ref the 80 px downsample), downsampled to a
96 px assembled chick and mapped through a curated 12-colour palette — seven parts (body, head, two wings, two
legs, tail), the chick facing viewer-right with the big back-left wing reading as its tail. The ellipse stand-in
(`tools/make_rig_bird_placeholder.py`) still regenerates the old rig. The cat's head comes from `assets/purplemonkey/rig-64-cat-v4/` (the cute face-only
revision: new head shape, ears, eyes, nose and mouth on the same body, tail, limbs and xylophone; `OVERRIDES` in
`tools/gen_pm_rig.py` looks there before the sets), and its choreography is still `rig-64-modular/moves.json`,
the two having the same parts. The earlier sets (`rig-64/`, `rig/`, the placeholder doll, the rejected
`rig-64-cat-v2/`) stay in the repository and still export when named on the generator's command line; they are not
in the image.

- **Capacity.** 24 parts a rig (`MAXP` in `tools/gen_pm_rig.py`, `PM_RIG_MAXP`); a key pose is 24 angles and an
  offset (28 bytes). A pose on the stack is about 130 bytes; the renderer holds one and builds one.
- **Mapping** is by folder name, each pet from the newest set that has it, in a fixed order; the generator stops
  if a pet has no rig (there is no other picture of it in the image any more).
- **Independent face layers.** Eyes (open, blink, happy, surprised), mouth (smile, sing, happy, sleepy), nose
  (neutral, scrunch, tilt) and each ear (relaxed, perk, droop, flick) are parts with their own pictures; the pose
  picks one per layer, separately. Only the pixels change: joint, parent and place in the order stay, and a swap
  repaints just that part. `face-variants.json`'s six combinations give the expressions (surprised on arrival,
  happy with three keys or the repeat singing, sing on a held note, sleepy after 20 s, a blink every 3.9 s, neutral; a face
  holds 350 ms before a lesser one replaces it), and on top of them single layers answer on their own: the ear on
  the side that just struck flicked and the nose scrunched at a snare, until the Face editor made those its own: the
  firmware now shows only what the face animations say.
- **One palette a pet**, parts and every variant reduced together (index 0 clear, at most 31 colours);
  `palette.json` is not read. A part's pictures are cropped together to the box their opaque pixels share (the
  ears arrive on 64 x 64 canvases) and its pivot and its children's pins move with the crop.
- **Planted feet with knees** (`moves.json` "planted": the cat and the monkey). Each foot stays flat on its spot;
  the firmware bends the knee to keep it there (two-bone inverse kinematics from the hip to the ankle's place at
  rest). So the body can sway, lean and sink without the feet moving: a hit now dips a planted pet into its knees
  instead of hopping it. The dog and the llama keep free legs (they breakdance).
- **The cat plays its xylophone**: elbows out, both mallets laid in across the bars, the xylophone a prop that
  stands still on the ground in front of it. A note lifts one forearm a little at the elbow and whips its mallet
  up 35 degrees at the wrist, then both fall back on the bar; the low half of the keyboard is the left hand's,
  the high half the right's, and the upper arm reaches along the bars for the note.
- **The face has its own animations**, apart from the body's (`moves.json` "faces"): each expression (neutral,
  blink, happy, sing, surprised, sleepy) is a loop of keys, each a picture per layer shown for its time and the
  ears' angles blended to the next; it runs on its own clock from when the expression comes on. Not given: one
  key, the expression as the art has it. A pet whose neutral face has several keys does its own blinking.
- **Reactions have timing**: each comes on over `rise`, stays for `hold` and dies away over `fade` ms. A
  reaction can also slide a part off its joint (`"t"` in a reaction: the head pushed forward at a snare).
- **The head's bob is per animation** (`moves.json` "reactions" `bob` {idle, play, dance}): a sine each beat and
  one over the bar, scaled into the head's turn, the neck's turn, and the head pushed sideways and up and down;
  on or off per animation (the older three-number bob is still read).
- **A key can slide a part off its joint** (`"t"` in a key: the head pushed forward or sunk into the shoulders);
  what hangs from the part goes with it. A prop on the ground (the cat's xylophone) is moved from its spot
  the same way, by a key or by a reaction's push, and turned only as the key or reaction says.
- **A key can move a planted foot** from its rest spot (`"feet"` in a key of `moves.json`: a step, a kick) and
  turn it; the knee follows. **Reactions are data** (`moves.json` "reactions"): what a note by the left hand, by
  the right, and a snare add on top of the animation (parts turned, the body dipped or hopped), and how far the
  head tips with each beat and turns over the bar, per pet; the built-in ones apply where a pet has none.
- **Other motion** as before: play and dance loops locked to the beat (`moves.json`, `beats`), heads tipping
  with each beat and turning over the bar, the dog's and llama's bar-long breakdance.
- **Cost.** 88,040 B of part pixels and 23,946 B of variants for the nine pets (emulator build 2026-12-22; the
  bird's and stork's pixel rigs added about 7,000 B over their ellipse stand-ins, seven parts each, no face
  variants yet).
- **LCD.** Only the parts that moved, turned or changed picture are repainted, at most 112 tiles (about 38 ms of
  SPI by calculation) a frame. Still the first number to measure on a unit.

The choreography is meant to be made by hand: `python3 tools/rig_editor/serve.py` serves an editor for the key
poses of every pet and animation (BUILDING.md, "Animating the pets by hand"), which saves `moves.json`.

Not done: the monkey, dog and llama still have the earlier, simpler choreography carried over by renaming parts
(their elbows and knees barely used; the monkey's sticks are not aimed at its drum); squash and mirroring.

## Open questions for you

1. **The other three pets** still use the earlier motion (whole-arm strikes, hops, the body turning). Say when the cat is right and I will carry it over.
2. **Speech.** Needs recordings (four words, one voice) and a decision on where they live: about 0.5 s each at
   22 kHz 8-bit is roughly 45 KB for all four, which fits the flash as it is.
3. **The sounds** need ears. `build/host/pm_emu --front` plays them.
4. **USB names.** Rename the device to "PurpleMonkey FM-1" once an install has been tried, or keep upstream's?
5. **The artwork's licence** before anything is distributed (see LICENSING.md).

## Next (the owner's order, 2026-12-20)

1. **Per-pet engines (M4) — done 2026-12-20.** The engine follows the preset, not the pet: Monkey and Bird play
   FM6, Cat ANALOG, Dog TRIO, Llama PHYS. Cat's four: MOOG (warm saw lead), MUSETTE (detuned-saw accordion),
   PLUCK, SINEKEY; Dog's: CHIPLEAD, SYNCLEAD, TRIFLUTE, CHIPBASS; Llama's: BOWL (singing bowl, hums while
   held), GONG, KOTO (plucked string), DRONE (sympathetic strings). Their values are adapted from Felucca's
   factory presets (GPL-3.0, the same codebase), attacks quickened for small hands; TONE moves each engine's
   own parameters (clamped against its edit[] ranges), WOBBLE opens the track LFO, LENGTH stretches the ADSR.
   Stepping SOUND across pets switches engine through voice.c's fade (held notes end; within one engine the
   change is live). **Caveat: PHYS sounds at most 3 notes at once** (its poly) — big chords on the llama steal
   voices; put to the owner, who tunes by ear. DX7 patches can still be loaded as FM6 presets
   over SysEx. Verified by tools/emu/scripts/pm_engines.txt (test_pm.sh: each pet lands on its engine).
2. **The VA group (M4b) — done 2026-12-21.** The bank grew 24 → 28: a seventh group of four on the VA engine
   (eng_va.c, enabled in purplemonkey.c / pm_firmware.h for it — PM previously built with FELUCCA_VA 0,
   "no other engine is offered"; the measured cost: +20.8 KB XIP → 68.8 %, +2.1 KB POOL, RAM unchanged, CPU
   35 % worst block of the 70 % test limit). The four — SUPSAW (four saws spread ±16/±6 ct with DTN 70), SAWORCH
   (an octave stack detuned behind filter SPREAD 90), PWMPAD (two pulse widths over a sine sub), UNIBASS (the
   voice mode's UNISON stack on a saw + sub square, P_VOICE written per preset) — load their patches from
   eng_va.c's factory presets 25..28 through the engine vtable's blob_preset (pm_sound.c; TONE's deltas defer
   until the engine switch's load path has run, or its equality check would fall back to the init patch).
   Inspired by Baud Girl's closed-source FM-1+VA (baudgirl.com/work/FM-1+VA, detuned-oscillator '90s VAs) —
   facts and ideas only, no code taken; credit: Baud Girl. **2026-12-22: the owner found the saw stacks too
   annoying, so the owl's group became four soft factory presets — CLOUDPAD (factory 23, CLOUD PAD), BELLS
   (12), SOFTAAH (14, SOFT AAH), HOLLOW (11)** — same engine, same load path; the '90s four (25..28) remain
   in eng_va.c's append-only factory bank, just no longer in any pet's group. The BLEP audit found every PM-reachable engine
   already band-limited (VA/TRIO polyBLEP, ANALOG's dsp.c oscillators), so no aliasing fixes were needed.
   Verified by tools/emu/scripts/pm_va.txt (test_pm.sh: the group on engine 13, the wrap to FM6, quiet, CPU).
2b. **The upstream survey, phase 1 — done 2026-12-21.** Five repos surveyed (clones in `build/upstream-survey/`,
   git-ignored; full findings in the owner's scratchpad): fmini-1 (ruppert, the Minimoog ladder filter), FoMni
   (charlesvestal, the strumplate), GR!MM (GRiMMBIENT, drones and effects), X0X (charlesvestal, jungle/DnB),
   Clavioline (MammothCheese, the 1947 circuit). All verified GPL-3.0-only per repo; the owner approved "all, in
   order". Phase 1 (the cheap wins) landed:
   - **STRUM (GLO)**: a new keys style — the white keys are the strings of the pet's chord harp, each press
     plucking the chord tone nearest the key's own pitch (pm_strum.c, ~60 lines, integer-only; `fold()` and the
     chord-tone table ported verbatim from FoMni's omni.c, the window scheme adapted to PM's 16 white keys;
     FoMni after Chordian CC0 and the OM-84/OM-108 layout, facts). The chord is per pet (PM_STRUM_CHORD);
     the bloom and the repeat work in STRUM as in KEYS. Verified by tests/pm_engine_test.c (test_strum) and
     tools/emu/scripts/pm_strum.txt.
   - **RADIO world (13th)**: the whole mix through the Clavioline's output color — pm_fx.c's new PMFX_Radio
     insert stage ports valve() and speaker() verbatim with their SPEAKER coefficients (MammothCheese/clavioline,
     GPL-3.0-only), adapted to the mix's scale; a ~100 Hz high-pass, +4 dB at 2.2 kHz, a ~5.5 kHz low-pass and
     the valve's 2nd harmonic. Sepia sky, low sun, dust motes; a small warm room. Verified by
     tools/emu/scripts/pm_radio.txt.
   - **GR!MM's DSP fixes**: dsp.c's tsvf_coef gained the reso clamp (rc9: past 127 the damping went negative,
     the filter unstable) and tsvf_lp the rounded products (+4096 before >>13 — a floor piled up a DC offset at
     low cutoffs); pm_fx.c gained the at-rest skip (GR!MM's hall_idle/tape_idle "off costs nothing" pattern:
     a silent block with every state zero passes through bit-identical).
   - **The drones (8th bank group, 28 → 32)**: MONK (ANALOG saw drone), DEEPWELL (FM6 organ), IRONLUNG and
     BOWBELL (PHYS bowed) — PM-native values mined from GR!MM's SND_FACTORY (MONK DRONE, DEEP WELL, IRON LUNG,
     BOWED BELL; four engine knobs + ADSR each, mapped by hand). Verified by tools/emu/scripts/pm_drones.txt.
   Phase 1 cost +1.8 KB XIP (68.8 → 69.1 %), RAM and POOL unchanged. **Excluded everywhere** (owner's rules):
   all samples, OFL fonts, art, every autonomous sequencer/arp/generator, X0X's BB Gen break generator
   (permission-only provenance), GR!MM's CC BY 4.0 choir tables, "MOOG" trademarked preset names.
2c. **The upstream survey, phase 2 — done 2026-12-22.** The ladder engine (engine 14, `eng_moog.c` +
   `eng_moog_filter.h`): FMini-1's Minimoog ladder filter ported verbatim (ruppert, GPL-3.0-only; the filter
   tables in `eng_moog_filter.h` after the CA-72/idlefoundry analysis). Four presets — LADDER, BASS, SOLO,
   ACID — as the frog's own group, poly cap 3, CPU 20 % of the 70 % test limit (1 voice 13 %).
   The host test (`tests/pm_moog_test.c`) checks the ladder stays bounded at every knob extreme, is exactly
   silent with a silent mixer and no emphasis, sings a sine with the mixer silent and the emphasis full
   (FMini-1's own host test's core claim), and tracks the keyboard 1 V/oct. The port needed UBSan fixes the
   JieLi clang never flags: left shifts of negative values cast through `uint32_t` (the drift walk, the
   modulation noise, the filter's internal Q8 shifts and the output shift). Verified by
   `tools/emu/scripts/pm_moog.txt` (test_pm.sh: the group on engine 14, a three-key chord at the poly cap,
   the bank wrap, quiet, CPU) and `sh tests/run_pm_tests.sh`. Device build: XIP 69.1 → 70.5 %, RAM 41.5 →
   42.5 %, POOL unchanged 77.4 %.
2d. **The upstream survey, phase 3a — done 2026-12-22.** The JUNGLE world gained the jungle FEEL: a tape
   delay (`PMFX_Tape`) and a glue compressor (`PMFX_Pump`) as new master-insert stages in `pm_fx.c`, after
   X0X (charlesvestal/fm1-x0x, GPL-3.0-only; fixed-point ports of its fxbus.c TAPE and master.c compressor).
   The tape: a mono line (280 ms) with wow (0.5 Hz) and flutter (6.1 Hz) on the read (linearly interpolated),
   a darker feedback loop (one-pole LP), softclip saturation and a 30 Hz DC block; the echoes fade with the
   bed's activity gate (the toy sleeps). The compressor: a feed-forward peak follower, ~4:1 above -12 dBFS,
   fast attack (~5 ms), slow release (~120 ms). Verified by `tools/emu/scripts/pm_jungle.txt` (test_pm.sh:
   the world on ALGORITHM +8, the wrap to NIGHT, quiet, CPU 19 %). Device build: XIP 70.5 → 70.6 %, POOL
   77.4 → 84.6 % (the 24.7 KB tape line), RAM unchanged. **Phase 3b (next)**: the X0X drum voices (808/909
   kicks, clap, rim) and the 303 bass.
2e. **The noise beds become music — done 2026-12-22.** The owner found JUNGLE's and STORM's noise beds
   hissy, so both lost them (option C: replace the noise with musical sounds). JUNGLE keeps only the
   critters, now tuned: every bird chirp, water drop and insect lands on a note of one C-major-pentatonic
   table (`PMFX_PENT`, C4..A6) — the chirps glide to the next scale note, the drops fall three scale steps,
   the insect is a soft pentatonic sine with a gentle 5..9 Hz tremolo instead of a noise shimmer. STORM
   gains `PMFX_NZ_THUNDER`: a low sine sweeping 160→70 Hz over 2..3.5 s with a slow attack and long decay
   (high enough for the pocket speaker), every 4..10 s while played; once started it rolls to its own end
   instead of fading with the activity gate. Verified by `tools/emu/scripts/pm_storm.txt` (new in
   test_pm.sh: the world on ALGORITHM +9, quiet, CPU 23 %, and a WAV check that low-band energy sounds in
   the gaps between presses). Device build: XIP 79.2 %, RAM 42.6 %, POOL 84.6 % (unchanged).
2f. **Each pet's four, truly — done 2026-12-22.** The owner heard UNIBASS and asked why the animals were
   not limited to their own instruments. The audio always was (the engine's `pm_set_knob` wraps SOUND into
   the pet's group of four), but the UI's `pm_knob_turn` wrapped the knob across all 36 and kept that value
   for the gauge and the preset name — the screen scrolled through every instrument while only four
   sounded. Fixed: the UI wraps within the pet's four too (same result the engine always computed — 36 is a
   multiple of 4, so no scripted expectation changes), and the gauge draws four dots. The owl's group also
   changed at the owner's pick: SUPSAW, SAWORCH, PWMPAD, UNIBASS → CLOUDPAD, BELLS, SOFTAAH, HOLLOW (soft
   VA factory presets 23, 12, 14, 11; the two slow pads' attacks capped at 64 so a press answers). All
   suites pass (emu, PM host 462,695 checks, CR).
3. **New friends.** Three more new pets to go, each with its own music (sprite art through the rig pipeline is
   the long pole, not code): the **raccoon** with klezmer
   (Freygish — the same intervals as Hicaz, so one scale table serves both; clarinet-ish 1:2 FM ratio, oom-pah
   root-fifth bass), a joke **Atatürk** (owner's call; kalpak and moustache read at 240x240; kept
   affectionate-absurd, never a caricature), and an original **adventurer** (cap-and-overalls *ish*, never
   Nintendo's own characters) whose sounds are 8-bit NES-ish: ANALOG's pulse (SQR/PWM duty), triangle bass and
   noise — the NES APU's ingredients — with a bitcrusher world for grit. The animal never carries the culture;
   the music does.
   Done 2026-12-20: the **chirpy songbird** is wired as the fifth pet (PM_BIRD, appended last in the enum so
   saved settings keep their values). Its voice is four FM6 presets in the marimba/bell family — BLORP (a warm
   wooden note with a chirp at the attack), COO (a soft round held coo with a delayed wobble), PEEP (a small
   quick chirp), WARBLE (a wooden note whose wobble blooms) — chosen after the owner heard realistic 2-4 kHz
   chirp demos and found them annoying (their real cat agreed): the chirp works as an articulation on a musical
   tone, not as a sound effect. It shares the monkey's chord progression, the cat's backing pattern and the
   LATIN kit, and its home world is MEADOW (shared). Done 2026-12-21: its body is the real pixel-art rig (see
   above), wired and verified in the emulator; the stand-in generator still reproduces the old ellipse rig. Its spoken name was spliced into the checked-in speech header by `tools/gen_pm_speech_word.py`
   (quantised against the header's existing tables, so no other word's bytes changed).
   Done 2026-12-21: the **stork** (leylek) is the sixth pet (PM_STORK, appended last), carrying the Turkish
   makams — HICAZ, RAST and USSAK presets (ANALOG lead) plus LEYLEK, a PHYS bowed drone on the Hicaz scale.
   Each preset now owns a **scale with per-degree cents**: voice.c gained a `voice_fine_map[]` hook (a per-track
   const cents map, 1 cent ≈ 2.367 fine units, added in voice_start and the mono legato branch; FM6 hears it
   via m->plog, the inc engines via m->inc), and the SOUND-knob change in the ISR applies `pm_set_scale` plus
   the map, so the same keys play differently-tuned notes per preset. The makam values are Arel-Ezgi-Uzdilek
   commas (tonic D) in the CENTS dict of tools/gen_pm_patches.py — editable; Rast's 17-comma third is
   corroborated by two sources, Uşşak is least certain, and the owner's wife is the final judge. A stuck-note
   bug (scale change while a key is held strands the voice) was fixed with `knote[PM_NKEY]` in pm_t, and
   eng_analog.c's osc2 was dropping fine (half-strength cents on detuned presets) — both fixed and verified by
   A/B render + autocorrelation pitch measurement (Uşşak E3 = 163.03 Hz vs 163.01 target; Hicaz F#3 within
   measurement resolution). Done 2026-12-21, later the same day: the stork's body is the real pixel-art rig —
   `tools/make_rig_stork_pixel.py` cuts the nano banana sheet `parts-source-pixel-v1.png` (style ref the bird's
   flat pixels) into seven parts, a 110 px assembled leylek facing viewer-right with the back wing sweeping
   down-back and the near wing tucked at the body's right side; the ellipse stand-in
   (`tools/make_rig_stork_placeholder.py`) still regenerates the old rig. Its spoken name is spliced in
   (35 words). Caveats: PHYS sympathetic strings and eng_phase inc2 recompute pitch without fine (inert today —
   no preset combines them with a nonzero map); PHYS poly=3 is shared by the llama and the stork drone.
4. **Later, if wanted:** per-degree cents microtonality for the makams — **done 2026-12-21** (see New friends:
   the stork); studying or pulling from AISLING (stephencummins/fm1-aisling, GPL-3.0-only, license-compatible)
   which does makam tunings and darbuka rhythms; and the joke version of JUNGLE that drops a drum-and-bass
   breakbeat (needs tempo past the current 136 BPM cap and a DnB pattern row).
