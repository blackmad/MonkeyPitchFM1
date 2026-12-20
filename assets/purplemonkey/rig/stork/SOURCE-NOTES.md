# Stork — pixel-art rig source (nano banana + flat post-process)

Generated 2026-12-21, the same day as the bird's pixel rig, with the same pipeline
(`tools/make_rig_bird_pixel.py` is the template; this folder's is
`tools/make_rig_stork_pixel.py`).

## Sheet

- `parts-source-pixel-v1.png` — one nano banana pass, style reference the bird's
  `flat-v2-native.png` (the flat chunky pixel look the owner picked). Identity: the
  Istanbul leylek — white body, black wingtip and tail feathers, long orange-red
  beak, long thin orange legs. Layout came out right first try: 7 disjoint parts
  (head with beak, body, two wings, two legs, tail) + assembled reference, actual
  alpha transparency. Like every nano banana output it still paints soft shading,
  so the flat look comes from the post-process.

## Post-process (all in tools/make_rig_stork_pixel.py, deterministic)

- Segment the 8 blobs, classify by expected centre, downsample all by one common
  factor (assembled stork -> 110 px tall), map through a curated 10-colour flat
  palette sampled from the sheet's dominant colours, binary alpha.
- Keep each part's largest 8-connected component (drops the body's detached specks
  and a wing speck), crop to the opaque bbox.
- No orientation bakes were needed: the head's beak points right, both wings hang
  root-up, the legs hang straight down, the tail's root stump is at its lower right.

## Rig

Pivots measured on grid renders and iterated with a paper-doll compositor against
the firmware's transform semantics. The stork faces viewer-right: the back-left
wing sweeps down-back like the assembled reference, the near wing tucks at the
body's right side (pin pulled in to (47,25) after the first render stuck out too
far), the small black tail hides behind the body and shows when the wings swing.
feet=43 (long legs). idle/play/dance carried over from the ellipse stand-in, which
`tools/make_rig_stork_placeholder.py` still regenerates.

Verified in the emulator (hello/idle/sing/happy/play shots — the happy pose throws
both black-tipped wings up) and `tests/run_pm_tests.sh` green (452,469 checks).
Rig part pixels 69,351 -> 74,336 B with both pixel rigs in.
