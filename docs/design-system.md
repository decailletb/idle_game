# Idle Silicon Valley — design system (v3, 3D)

Direction artistique :

- **Décors** (villes, bureaux, toits, halls) : **photoréalistes**, modélisés et
  rendus en path tracing dans Blender/Cycles (`art/blender/`), matériaux PBR et
  ciels HDRI Poly Haven.
- **Personnages** : personnages 3D aux proportions naturelles (~5 têtes), mèches
  et tissus dessinés par le shader, **en temps réel** (three.js), assemblées
  depuis un kit. Chaque employé garde ses traits (graine déterministe).
- **Icônes, objets, emojis** : 3D glossy (Fluent Emoji 3D + rendus Blender), dans
  une police couleur.
- **Interface** : cartes blanches translucides, ombres douces, une seule lumière
  venant du haut à gauche. Pas de contour encre, pas d'ombre dure.

## Comment une scène s'affiche

1. Une **plaque** = image Cycles + carte de profondeur prise par la même caméra
   (`src/assets/city`, `src/assets/office`). Les éléments variables (sièges
   construits, chantiers, bureaux, améliorations) sont des découpes posées sur la
   base, en couleur et en profondeur (`src/ui/three/plate.ts`).
2. `relief.ts` retransforme la plaque en géométrie : exacte au repos, vraie
   parallaxe quand la caméra pivote (glisser sur la scène). L'angle est limité à
   ~3,5° : au-delà, on verrait ce que la caméra n'a pas photographié.
3. Personnages et véhicules sont de vrais objets, testés en profondeur contre ce
   relief : ils passent derrière un bureau, un arbre ou une tour.
4. Les zones tactiles et étiquettes sont du HTML placé avec la caméra du rendu
   (`geom.ts`, `views3d.ts`).

`<isv-scene>` (`src/ui/scene3d.ts`) garde le canvas en vie malgré la
reconstruction du HTML à 2 Hz. Un seul contexte WebGL, 30 i/s maximum, rien ne
tourne hors écran, onglet caché ou animations coupées. Sans WebGL, la plaque
plate s'affiche. three.js est un chunk chargé après l'interface.

## Palette

Les tokens vivent dans `:root` (`src/style.css`) : `--ink` (texte), `--surface`,
`--primary` (CTA orange), `--blue`, `--green` (argent), `--red`, `--gold`, et les
élévations `--lift-1/2/3`, `--gloss`, `--rim`.

Accents de spécialisation : adaptés au daltonisme (Okabe-Ito), ne pas les
modifier sans revérifier.

Thème sombre : `:root[data-theme='dark']` redéfinit les mêmes tokens (réglage
`settings.theme` : clair, sombre, comme l'appareil ; `src/ui/theme.ts`). Toute
nouvelle surface doit utiliser un token, sinon ajouter sa variante sombre dans le
bloc « Dark theme » de `src/style.css`.

## Mise en page

Le décor d'abord : ville et bureaux vont d'un bord à l'autre de l'écran, le HUD
tient sur deux lignes (les pastilles défilent) et le projet en cours se réduit à
une barre sur ces écrans (`body[data-view]`).

## Composants

- **Cartes** : `--surface`, bord `--rim`, rayon 20px, `--shadow-card`.
- **Boutons** : dégradé, reflet haut, ombre colorée douce ; pression = `scale(.97)`.
- **Icônes** : `icon()`, `stationArt()`, `upgradeArt()`, `projectArt()`
  (`src/ui/icons.ts`) ; ce sont des glyphes, jamais des `<img>`.
- **Emojis** : écrire l'emoji normal dans le texte, puis régénérer la police
  (`art/build_emoji_font.py`) s'il est nouveau.
- **Typo** : « Baloo 2 » partout, chiffres `tabular-nums`.

## Fichiers

- `art/` — scripts de rendu et crédits (`art/README.md`).
- `src/ui/three/` — moteur 3D ; `src/ui/views3d.ts` — état du jeu vers scènes.
- `src/style.css`, `src/ui/scene.css` — styles.
