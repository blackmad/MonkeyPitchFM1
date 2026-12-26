# MonkeyPitch FM-1

An expanded fork of [PurpleMonkey FM-1](https://github.com/Quixotic7/PurpleMonkeyFM1) by Quixotic7 for the **M-VAVE FM-1** (package identity `FM-1_938`): press any key and something nice happens — or tap **SEQ** to unlock a full 12-tone chromatic keyboard.

Nine animal friends (**Monkey**, **Cat**, **Dog**, **Llama**, **Bird**, **Stork**, **Frog**, **Owl**, **Turtle**), 36 presets across 9 real synth engines, 7 synthesised drum kits, 13 illustrated worlds with live audio FX, STRUM chord harp, microtonal Turkish makams on Stork, LPC talking alphabet, and a 12-tone chromatic toggle. No menus, nothing to save, nothing to break.

> **Status: community beta.** Tested on real M-VAVE FM-1 hardware and full host/emulator suites. Before installing, read
> [docs/PURPLEMONKEY.md, "Install, rollback"](docs/PURPLEMONKEY.md#install-rollback).
> Installing firmware is at your own risk. Update mode is **OCT− + OCT+ + HOME** held 5 s.

## Try it in the browser & install

**<https://blackmad.github.io/MonkeyPitchFM1/>** — full feature guide, side-by-side comparison with stock PurpleMonkey 0.12, the live WebAssembly emulator (*Play it right now*), and the Chrome/Edge Web MIDI installer.

## Try it locally (Mac, no FM-1 needed)

```sh
pip3 install Pillow fonttools
brew install libraqm sdl2
sh tools/emu/build_pm.sh
build/host/pm_emu --front
```

| Computer key | FM-1 | MonkeyPitch |
| --- | --- | --- |
| `A S D F G H J K L ; ' ]` and `W E T Y U O P`, `2 3 4 5`, `F1`..`F4`, Tab | note keys | play |
| `F5` / `F6` | FX / SEL | DRUMS / SYNTH |
| `F7` / `F8` / `F9` / `F10` | ENV / LFO / EDIT / GLO | KEYS / TUNE / TALK / STRUM |
| `0` | SEQ | 12-TONE chromatic toggle |
| `-` | PLAY | BEAT on / off |
| `7` | HOME | knobs back to normal |
| Page Up / Page Down, then Up / Down | SELECT, KNOB 1..4 | PET, TONE/SPEED, WOBBLE/BUSY, SPACE/BOUNCE, LENGTH/SQUISH |
| mouse wheel over a knob | any knob, PRESETS and ALGORITHM too | SOUND, WORLD |

## Build and test

See [BUILDING.md](BUILDING.md).

```sh
sh tests/run_pm_tests.sh     # host engine, ladder, speech, flash, classifier & emulator tests
./build.sh                   # builds build/monkeypitch.fwsc (needs Docker + JieLi toolchain)
```

## Licence & attribution

GPL-3.0-only ([LICENSE](LICENSE)), as its upstream sources. Forked from
[PurpleMonkey FM-1](https://github.com/Quixotic7/PurpleMonkeyFM1) and
[ChoralRoot FM-1](https://github.com/Quixotic7/ChoralRootFM1) by Quixotic7, built on
[Felucca](https://github.com/hugelton/Felucca) by Leo Kuroshita (Hügelton Instruments), with synth engines and DSP
from [Melodee](https://github.com/keremimo/melodee), [SLOOP](https://github.com/isod89/sloop-fm1),
[FMini-1](https://github.com/ruppert/fmini-1), [FoMni](https://github.com/charlesvestal/fm1-fomni),
[X0X](https://github.com/charlesvestal/fm1-x0x), [Clavioline](https://github.com/MammothCheese/clavioline),
[GR!MM](https://github.com/GRiMMBIENT/grimm), DaisySP, Rings, and [felucca-bsp](https://github.com/hugelton/felucca-bsp).
See [LICENSING.md](LICENSING.md) for the complete list and licence texts.

Independent of and unaffiliated with M-VAVE; M-VAVE and FM-1 are trademarks of their owners. Installing firmware is at your own risk.
