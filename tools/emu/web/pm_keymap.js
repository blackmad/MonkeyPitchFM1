// SPDX-License-Identifier: GPL-3.0-only
// MonkeyPitch FM-1 (fork of PurpleMonkey FM-1) in the browser: what differs from keymap.js (loaded before this).
// Drums is Pet #10 (Octopus) on the PET knob, so FX and SEL are unused and stay dark.
// ENV = KEYS, LFO = TUNE, EDIT = TALK, GLO = STRUM, HOME = HOME, SEQ = 12-TONE, PLAY = BEAT.
Object.assign(globalThis.FM1, {
  BTN_ROLE: ["", "", "KEYS", "TUNE", "TALK", "STRUM", "HOME", "", "", "12-TONE", "BEAT", "", "OCT\u2212", "OCT+"],
  ENC_ROLE: ["PET", "WORLD", "SOUND", "TONE\u00b7SPEED", "WOBBLE\u00b7BUSY", "SPACE\u00b7BOUNCE", "LENGTH\u00b7SQUISH", "VOLUME"],
  CHORD: {},
  APP: { wasm: "monkeypitch.wasm", db: "monkeypitch-fm1", block: "", running: "Press any key. Turn PET for 10 animals (Octopus plays drums!)." },
});
