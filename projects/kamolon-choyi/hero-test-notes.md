# Kamolon Choyi — photoreal hero test notes (2026-12-31)

Package installed by Aura's decision: photoreal mode in AGENTS.md,
`blender-photoreal-product` custom skill (pipeline, kit presets, QA
rubric, CC0 asset guide), `realistic` upstream skill via bootstrap
(closed-loop blind review; audit notes in the custom skill references).

Hero scene: `blender/hero_photoreal_test.py` — strawberry puree pour,
open glass teapot with wall thickness, cafe set, backlit steam rig,
condensation, lid on counter. Local CPU lookdev only (Blender 4.2.22);
final hero belongs on Colab T4 at 1080x1920, 192-256 samples.

## Iteration log (same camera family, rubric in skill references)

- v1 360x640/32: framing cropped (jigger/spout/handle cut), stream read
  as pink straw, steam gray curtain, condensation white beads. ~8/20.
- v2: pulled back too far, stream detached from jigger, steam gray oval,
  counter pale, mint counter leaves as green cones. ~9/20.
- v3: stream connected to jigger lip, steam subtle, shelf depth visible.
  Still: stream ribbon-like, white card reflection on glass, orange rims
  banana-like, tea murky, dark background band. ~11/20.
- v4: thinner stream, smaller jigger puree surface, dimmer fill card,
  lighter amber tea, practicals lowered into frame, 540x960/48.

## Honest status

Rubric pass is >=16/20 with no zero in framing/glass/flow/light.
Local lookdev has NOT passed yet; do not present it as photoreal.
Next step for Neon (Antigravity, after `bash scripts/update.sh`):
rebuild/continue this hero on Colab with CC0 Poly Haven/ambientCG
counter+HDRI assets, FLIP or kit stream at final framing, blind review
with `realistic`, iterate top-3 flaws, stop for Aura hero approval.
No Gate/full render before that approval. Gate 2 v3 stays rejected.
