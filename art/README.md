# Art pipeline

Everything visible in the game is rendered from the scripts in this folder.

| Output | Command |
|---|---|
| City plates `src/assets/city/<country>-<theme>*` | `python art/blender/city.py` |
| Cars, boats, clouds | `python art/blender/sprites.py` |
| Office rooms, desks, perks, roof, lobby, founder offices | `python art/blender/office.py` |
| City blocks, shops, pedestrians | `art/blender/urban.py`, used by `city.py plates` |
| Character kit `src/assets/chars/kit.glb` | `python art/blender/chars.py glb`, then `gltf-transform weld`, `simplify --ratio 0.45 --error 0.0006`, `meshopt --level medium` |
| Item icons, Gabriel, player cards, app icon | `python art/blender/icons.py` |
| Pictogram font | `python art/build_emoji_font.py <fluent assets> <icon renders>` |

Environment: Python 3.13 with `bpy` 5.x, `pillow`, `numpy`, `fonttools`, `brotli`,
`imagequant`. `ISV_TMP` = scratch folder, `ISV_FONT` = a TTF of Baloo 2.
Textures, HDRIs and models are downloaded on demand from Poly Haven.

## Credits

- [Poly Haven](https://polyhaven.com): textures, HDRIs and prop models, CC0.
- [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) 3D by Microsoft, MIT
  (through the npm package `@lobehub/fluent-emoji-3d`).
- [three.js](https://threejs.org), MIT.
- Blender and Cycles for modelling and rendering.
