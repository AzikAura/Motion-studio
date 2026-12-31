# Upstream audit notes (2026-12-31)

All three candidates MIT, commercial use allowed. Decisions after
security/license audit; do not re-litigate without new evidence.

## Haoming9527/realistic — installed via bootstrap

- Pinned audit commit `783c077a52aa1f14b682fb8d588e2deea53e00af`.
- Installed part is `skills/realistic/` only (repo root has ~94 MB of
  benchmark media; never vendor the root).
- No network calls in scripts; subprocess is local ffmpeg/ffprobe only.
- Role here: closed-loop visual QA — repeatable views, blind review,
  fix weakest visible flaws, re-check same views. If no fresh reviewer
  is available, review stays pending with Aura; never fake approval.

## capybala18/capybala-bpy-skill — selective ideas only, not installed

- Audit commit `adf82478d3766da94ecdc6c01dabcca82cb4cc4d`.
- Not installed: 1333-line Chinese SKILL.md without frontmatter (token
  cost, Antigravity discovery risk), calibrated to Blender 5.1.2.
- Ideas absorbed into this skill: component anatomy list, real wall
  thickness/bevel/revolve profiles, geometry QA (floating and
  interpenetration audit), exposure pass/fail gate, Poly Haven CC0 fetch.
- Forbidden from that repo: `fetch_reference_image(url)` arbitrary-URL
  logo/decal fetching (conflicts with Aura's no-invented-logo rule) and
  the Windows-only `find_blender.ps1`.

## Jowitt13/blender-programmatic-studio — selective ideas only, not installed

- Audit commit `b392a85f48e98d5315113c1e4b675ab87faa59e3`. Very new,
  low adoption; half is game-asset pipeline (ORM/LOD/UCX) we do not need.
- Ideas absorbed: macro->meso->micro geometry order, clay QC before
  materials, five-axis self-critique, scene auditor + visual QC kit
  concept, delivery audit.
- Forbidden: `install/install.sh` (unconditional `rm -rf` of target).
  Never run it; copy files manually from a pinned commit if ever needed.
