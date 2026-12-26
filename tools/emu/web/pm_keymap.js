// SPDX-License-Identifier: GPL-3.0-only
// MonkeyPitch FM-1 (fork of PurpleMonkey FM-1) in the browser: what differs from keymap.js (loaded before this).
// The computer keys are the same; the stickers are MonkeyPitch's (FX = DRUMS, SEL = SYNTH, ENV = KEYS, LFO = TUNE,
// EDIT = TALK, GLO = STRUM, HOME = HOME, SEQ = 12-TONE, PLAY = BEAT), there is no chord block, nothing is stored.
Object.assign(globalThis.FM1, {
  BTN_ROLE: ["DRUMS", "SYNTH", "KEYS", "TUNE", "TALK", "STRUM", "HOME", "", "", "12-TONE", "BEAT", "", "OCT\u2212", "OCT+"],
  ENC_ROLE: ["PET", "WORLD", "SOUND", "TONE\u00b7SPEED", "WOBBLE\u00b7BUSY", "SPACE\u00b7BOUNCE", "LENGTH\u00b7SQUISH", "VOLUME"],
  CHORD: {},
  APP: { wasm: "monkeypitch.wasm", db: "monkeypitch-fm1", block: "", running: "Press any key. Turn PET for another friend." },
});
