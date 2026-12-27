# MonkeyPitch FM-1 — Agent Instructions

## Mandatory GitHub Pages Rule
**Whenever you make user-facing changes** (new or edited pets, synth engines, drum kits, worlds, controls, buttons/knobs, play styles, package identity, or installer behavior), **you MUST update the GitHub Pages site** so **https://blackmad.github.io/MonkeyPitchFM1/** stays accurate and in sync:
- Landing page & layout: `web/pm_site/index.html`, `web/pm_site/site.css`
- Pet portraits & 240×240 emulator screenshots: `web/pm_site/img/pet-*.png`, `web/pm_site/img/screen-*.png`
- Web installer template (if identity/upgrade behavior changes): `web/pm_index_pkg.html`
- Browser emulator labels/legend (if controls change): `tools/emu/web/pm_keymap.js`, `tools/emu/web/pm_index.html`
- Release notes (when releasing): `docs/releases/<version>.md`
- Always keep the page concise, straightforward, and 100% GPL-3.0 / third-party attribution compliant (`LICENSING.md`, `LICENSE`, `LICENSES/`).

## Repository & Build Facts
- **Repo**: `blackmad/MonkeyPitchFM1` (expanded fork of `Quixotic7/PurpleMonkeyFM1`, GPL-3.0-only)
- **Package identity**: `FM-1_92742` (`monkeypitch-<ver>.fwsc`, version `"MonkeyPitch <ver>"`)
- **CI / Firmware Hub**: `.github/workflows/release.yml` calls `zvenson/fm1-build/.github/workflows/build.yml@v2` (signed SLSA provenance attestations for `thefirmwarehub.com`) and dispatches `.github/workflows/pages.yml` on `v*` tags.
- **Local Python**: use `PYTHON=/usr/local/bin/python3` (has Pillow + numpy + fonttools).
- **Art style**: match Cat (`rig-64-cat-v4`) and Dog (`rig-64-modular`) — flat muted storybook gouache colors, tufted/organic silhouettes, close-set small eyes, dainty mouths, no bright pink blush circles or plastic gradients (`tools/rig_art_lib.py`).

## Verification Commands
```sh
PYTHON=/usr/local/bin/python3 sh tests/run_pm_tests.sh
node web/test_installer.mjs
node web/test_pm_installer.mjs
/usr/local/bin/python3 tests/install_test.py
PYTHON=/usr/local/bin/python3 ./build.sh
/usr/local/bin/python3 web/make_site.py build/monkeypitch.fwsc <ver> build/site
```
