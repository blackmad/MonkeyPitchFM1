// SPDX-License-Identifier: GPL-3.0-only
// MonkeyPitch FM-1 (fork of PurpleMonkey FM-1) in the browser: what differs from keymap.js (loaded before this).
// Drums is Pet #10 (Octopus) on the PET knob, so FX and SEL are unused and stay dark.
// ENV = KEYS, LFO = TUNE, EDIT = TALK, GLO = STRUM, HOME = HOME, SEQ = 12-TONE, PLAY = BEAT.
// On Octopus (DRUMS) PLAY is a click track: with the beat on, KNOB 2 its pattern (Steady, Rock, Latin,
// Folk, Break, Deep, Eight) and KNOB 4 the kit (Vintage..Toybox, also on SOUND); with the beat off, KNOB 2 the click
// voice (Metronome..Rim) and KNOB 4 SQUISH. In SYNTH, while the beat plays, the groove keeps playing and
// the KNOBs are its controls: K1 tempo, K2 the groove's PATTERN (three grooves per pet), K3 swing, K4 BUSY density;
// with the beat off they are the sound's (TONE, WOBBLE, SPACE, LENGTH).
Object.assign(globalThis.FM1, {
  BTN_ROLE: ["", "", "KEYS", "TUNE", "TALK", "STRUM", "HOME", "", "", "12-TONE", "BEAT", "", "OCT\u2212", "OCT+"],
  ENC_ROLE: ["PET", "WORLD", "SOUND", "TONE\u00b7SPEED", "WOBBLE\u00b7GROOVE\u00b7PAT", "SPACE\u00b7BOUNCE", "LENGTH\u00b7BUSY\u00b7KIT", "VOLUME"],
  CHORD: {},
  APP: { wasm: "monkeypitch.wasm", db: "monkeypitch-fm1", block: "", running: "Press any key. Turn PET for 10 animals (Octopus plays drums!)." },
});
