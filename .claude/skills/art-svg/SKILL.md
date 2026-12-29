---
name: art-svg
description: Conventions for the 3D art of Idle Silicon Valley - Blender plates for cities and offices, the live character kit, the pictogram font, deterministic employee looks. Read before creating or editing any art in art/, src/ui/three/ or src/ui/icons.ts.
---

# 3D art conventions

(The skill keeps its old name; hand-drawn SVG scenes are gone.) Full spec:
`docs/design-system.md`. Commands and credits: `art/README.md`.

- **Scenes** are Cycles plates plus depth maps. Never edit the `.webp` or `.json`
  files by hand: change `art/blender/*.py` and re-render. Cameras and slots are
  exported to `layout.json`; geometry in `art/blender` and the numbers in
  `src/ui/three/traffic.ts` (roads) must stay in step.
  The dense urban fabric (blocks, cafes, pedestrians) is `art/blender/urban.py`;
  each country has its own building style there.
- **Characters**: `art/blender/chars.py` -> `kit.glb`. Part names are the contract
  with `src/ui/three/chars.ts`.
- **Employee looks** are deterministic: `src/ui/persona.ts`, FNV-1a hash + `>>>`
  shifts. Extend with **new** shifts, never change existing ones. The player's
  avatar is explicit state (`state.player.look`).
- **Pictograms** are glyphs of the generated font. A new emoji in the UI needs
  `art/build_emoji_font.py`; without it the system emoji shows.
- **Portraits**: `docs/portraits.md`. The SVG painters remain as no-WebGL and test
  fallback: no SVG filters, memoised, unique gradient ids.
- Only free assets: CC0 (Poly Haven) or MIT, credited in `art/README.md`.
