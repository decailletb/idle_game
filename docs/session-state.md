# Session state — 2026-12-29 (3D graphics rework)

Contract: `.claude/skills/session-handoff/SKILL.md`.

## Phase list

1. done — Blender pipeline for cities, offices, characters, icons (`art/`).
2. done — runtime: plates + depth relief, character kit, traffic
   (`src/ui/three/`, `scene3d.ts`, `views3d.ts`).
3. done — pictogram font, UI skin, app icon, portraits.
4. done — old SVG scenes removed (`cityMap.ts`, `officeScene.ts`,
   `itemArt.ts`, `gabriel.ts`); docs and skills updated.
5. done — second round after feedback: denser cities (`art/blender/urban.py`),
   more realistic characters (hair strands, cloth, smaller heads), compact
   layout with edge-to-edge scenes, dark theme (`src/ui/theme.ts`).

## Decisions & assumptions

- decisions.md #49, #50. `settings.theme` is additive and repaired in
  `migrate()`; SAVE_VERSION stays 10.
- Camera lean is capped at ~3.5°: plates have no pixels beyond that.
- Plates are not precached (size): each is cached on first view. A
  country never opened online shows an empty scene offline.

## Next action

`npm test` 876/876, build and smoke test green on 2026-12-29.

Performance on a real phone is untested by the user. Collect the user's feedback on the new look and iterate.
Backlog otherwise unchanged: external infra (push/ads/IAP/analytics) and
the beta exit checklist.
