# MonkeyPitch FM-1 — Agent Instructions

## Mandatory GitHub Pages Rule
**Whenever you make user-facing changes** (new or edited pets, synth engines, drum kits, worlds, controls, buttons/knobs, play styles, package identity, or installer behavior), **you MUST update the GitHub Pages site** so **https://blackmad.github.io/MonkeyPitchFM1/** stays accurate and in sync:
- Landing page & layout: `web/pm_site/index.html`, `web/pm_site/site.css`
- Pet portraits & 240×240 emulator screenshots: `web/pm_site/img/pet-*.png`, `web/pm_site/img/screen-*.png`
- Web installer template (if identity/upgrade behavior changes): `web/pm_index_pkg.html`
- Browser emulator labels/legend (if controls change): `tools/emu/web/pm_keymap.js`, `tools/emu/web/pm_index.html`
- Release notes (when releasing): `docs/releases/<version>.md`
- Always keep the page concise, straightforward, and 100% GPL-3.0 / third-party attribution compliant (`LICENSING.md`, `LICENSE`, `LICENSES/`).
- **Deliberate exception (0.23, the owner's explicit call)**: the hidden dad easter egg (`PM_DAD`, hold HOME 2 s) is documented only in repo docs (`docs/PURPLEMONKEY.md` "The hidden dad", `docs/releases/0.23.md`) and is **not** added to the Pages site or the web emulator's labels — don't "fix" that by listing him in `web/pm_site/`; the PET wheel honestly still has ten animals.

## Repository & Build Facts
- **Repo**: `blackmad/MonkeyPitchFM1` (expanded fork of `Quixotic7/PurpleMonkeyFM1`, GPL-3.0-only)
- **Package identity**: `FM-1_92742` (`monkeypitch-<ver>.fwsc`, version `"MonkeyPitch <ver>"`)
- **CI / Firmware Hub**: `.github/workflows/release.yml` calls `zvenson/fm1-build/.github/workflows/build.yml@v2` (signed SLSA provenance attestations for `thefirmwarehub.com`) and dispatches `.github/workflows/pages.yml` on `v*` tags.
- **Local Python**: use `PYTHON=/usr/local/bin/python3` (has Pillow + numpy + fonttools + mido/python-rtmidi for the flasher).
- **Art style**: match Cat (`rig-64-cat-v4`) and Dog (`rig-64-modular`) — flat muted storybook gouache colors, tufted/organic silhouettes, close-set small eyes, dainty mouths, no bright pink blush circles or plastic gradients (`tools/rig_art_lib.py`).
- **Knob rule** (pm_ui.c `ENC_KNOB`): while PLAY (the beat) is on, KNOB 1–4 are the backing's — DRUMS: tempo/PATTERN/swing/KITS (KNOB 4 drives SOUND; the click voice stays on KNOB 2 with the beat off); SYNTH: tempo/the groove's PATTERN (PM_K_GROOVE, the pet's three grooves)/swing/BUSY density on KNOB 4 (the groove keeps playing). With the beat off they are the sound's (TONE/WOBBLE/SPACE/LENGTH; DRUMS: tempo/CLICK/swing/SQUISH). ALGORITHM/WORLD never changes; PRESETS/SOUND always selects sound/kit. The engine needs no change for mapping edits — BUSY/SQUISH/SPEED/BOUNCE/SOUND already work in every mode; cover mapping changes with `tools/emu/scripts/pm_beatknobs.txt` (dumps assert the knob ids).

## Verification Commands
```sh
PYTHON=/usr/local/bin/python3 sh tests/run_pm_tests.sh
node web/test_installer.mjs
node web/test_pm_installer.mjs
/usr/local/bin/python3 tests/install_test.py
PYTHON=/usr/local/bin/python3 ./build.sh
/usr/local/bin/python3 web/make_site.py build/monkeypitch.fwsc <ver> build/site
```

## Flashing the FM-1 (USB-MIDI)
Flasher: `tools/fm1_install.py` over **USB-MIDI** (mido + python-rtmidi). The unit shows up as a MIDI port named **"Felucca"** (auto-detected; `--port NAME` to pick one). While the running firmware answers, **no button gesture is needed** — the installer enters update mode itself over SysEx; the OCT- + OCT+ + HOME hold is only for an unresponsive unit (docs/INSTALL-COMPAT.md).

```sh
PYTHON=/usr/local/bin/python3 ./build.sh [--release X.Y]                   # build the package
(cd build/release-X.Y && sha256sum -c SHA256SUMS)                         # verify a release package first (optional)
/usr/local/bin/python3 tools/fm1_install.py --info                         # what is on the unit (read-only)
/usr/local/bin/python3 tools/fm1_install.py build/monkeypitch.fwsc --yes    # flash (use build/monkeypitch-X.Y.fwsc for a release)
/usr/local/bin/python3 tools/fm1_install.py --info                         # verify: FM-1_92742 [running] ... MonkeyPitch X.Y
```

Gotchas: a flash takes **minutes** (610 KB over USB-MIDI) — run it as a **background process** so no timeout kills it mid-write; a cut-off install resumes if the unit is left in update mode (`ota-FM-1_...`). The classifier allows installing over any running "MonkeyPitch ..." (even old `FM-1_938` dev builds → `FM-1_92742` packages) without `--force`; a refuse verdict means stop and ask a human, not `--force`. MonkeyPitch stores nothing on the unit, so no `--backup`. Exit codes: 3 not found, 4 connection lost, 5 timeout, 6 wrong identity after. Ask before flashing — it writes hardware.
