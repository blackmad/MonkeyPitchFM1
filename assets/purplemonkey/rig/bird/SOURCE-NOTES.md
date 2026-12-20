# Bird — pixel-art rig source (nano banana + flat post-process)

Generated 2026-12-21. The owner liked the super-downsampled look of
`assets/purplemonkey/concept/bird-pixel-sizes.png` (programmatic downsample of
the midnight concept, `tools/make_pixel_concept.py`) and asked for the real
parts sheet in that style via nano banana.

## Sheets

- `parts-source-pixel-v1.png` — first nano pass (identity reference:
  `concept/bird-friend-midnight.png`). Layout and parts correct, but softly
  shaded: 52,695 unique colors. Rejected for rendering, kept for reference.
- `parts-source-pixel-v2.png` — correction pass with BOTH the identity
  reference and `concept/bird-pixel-80px.png` as style reference. Chunkier,
  same 7-parts + assembled layout, but still 120,866 unique colors: nano
  banana cannot emit flat limited-palette art, it always paints shading.
- `flat-v2-native.png` / `flat-v2-preview3x.png` — v2 post-processed by
  `tools/flat_pixel_sheet.py`: blobs segmented (8-connected), all downsampled
  by one common factor (assembled chick -> 96 px tall), mapped through one
  curated 12-color flat palette, binary alpha. This is the candidate art.

## Prompts (verbatim, abridged to the art direction)

v1: "CHUNKY RETRO PIXEL-ART CHARACTER PARTS SHEET / PAPER-DOLL PUPPET ART...
super-downsampled 16-bit-era pixel art — LARGE visible square pixels, hard
nearest-neighbour edges, absolutely NO antialiasing, NO gradients... at most
16 colors... EXACTLY 7 disjoint complete parts (head with face; round body
with orange breast and cream belly, NO head/wings/legs/tail; far wing; near
wing; far leg including foot; near leg including foot; whole curling tail
feather)... right ~25%: ONE assembled neutral standing reference..."

v2: same direction plus "Render it EXACTLY in the style of the attached style
reference... ZERO shading... every shape filled with ONE flat color... It must
look like it was drawn natively on a tiny pixel grid and enlarged with
nearest-neighbour, NOT like a smooth painting with a pixel filter."

## Known quirks in v2 (to fix at extraction/rigging)

- The round thigh stumps float slightly disconnected from the leg shins.
- The tail part reads as a small wing; the thin curling tip is missing.
- The torso has a small tail-base point on the left.

## Next step

Extraction into rig parts (crop coordinates, pivots, rig.json per
`docs/RIG-ART-SPEC.md`), then `tools/gen_pm_rig.py` and the emulator, replacing
the ellipse stand-in (`tools/make_rig_bird_placeholder.py`). Assembled target
96 px tall (the other pets assemble around 80 px; the bird is deliberately
bigger per the owner). Owner approves art before wiring.
