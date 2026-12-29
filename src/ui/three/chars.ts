import {
  BufferAttribute,
  BufferGeometry,
  Color,
  Group,
  MathUtils,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Vector3,
  type Object3D,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { PersonaLook } from '../persona';
import { assetUrl } from './assets';

/** Everything needed to assemble one character from the kit. */
export interface CharSpec {
  look: PersonaLook;
  accessory: string; // 'none' | 'cap' | 'cap-back' | 'glasses' | ...
  /** Tier outfit: null | 'mid' | 'senior' | 'architect' | 'principal' */
  outfit: string | null;
}

export type Pose = 'sit' | 'stand' | 'idle';

/** Blender kit constants (art/blender/chars.py). */
const HEAD_Z = 0.642;
const HEAD_SCALE = 0.755; // vertical
const EYE: [number, number] = [0.37, 0.1];
const SHOULDER: [number, number] = [0.182, 0.375];
export const HIP = { sit: 0.5, stand: 0.73, idle: 0.73 } as const;

/** slot -> colour, roughness, metalness; null colour = taken from the look. */
const SLOTS: Record<string, [string | null, number, number]> = {
  skin: [null, 0.55, 0],
  lip: [null, 0.45, 0],
  hair: [null, 0.5, 0],
  shirt: [null, 0.85, 0],
  freckle: [null, 0.7, 0],
  blush: [null, 0.7, 0],
  pants: ['#2f3a4e', 0.9, 0],
  shoe: ['#f1f1ee', 0.6, 0],
  sole: ['#cfcfca', 0.8, 0],
  ink: ['#17181d', 0.35, 0],
  white: ['#f6f6f4', 0.3, 0],
  iris: ['#4a2f1d', 0.15, 0],
  shine: ['#ffffff', 0.1, 0],
  gold: ['#e9b23c', 0.25, 0.9],
  red: ['#d3423a', 0.75, 0],
  slate: ['#39465a', 0.8, 0],
  jacket: ['#20242e', 0.8, 0],
  cloth: ['#f3f2ee', 0.85, 0],
  steel: ['#c4c9d0', 0.3, 0.9],
  glass: ['#15171d', 0.05, 0.3],
  halo: ['#ffe9a3', 0.9, 0],
  tongue: ['#e2706b', 0.4, 0],
  mouth: ['#551c1c', 0.6, 0],
};

const CLOTH = new Set(['shirt', 'pants', 'slate', 'jacket', 'cloth', 'red']);

interface PartGeo {
  slot: string;
  pos: Float32Array;
  nor: Float32Array;
  idx: Uint32Array;
}

let kit: Map<string, PartGeo[]> | null = null;
let loading: Promise<void> | null = null;

export const kitReady = (): boolean => kit !== null;

export function loadKit(): Promise<void> {
  loading ??= new GLTFLoader()
    .setMeshoptDecoder(MeshoptDecoder)
    .loadAsync(assetUrl('chars/kit.glb'))
    .then((gltf) => {
      const parts = new Map<string, PartGeo[]>();
      gltf.scene.updateMatrixWorld(true);
      for (const node of gltf.scene.children) {
        const list: PartGeo[] = [];
        node.traverse((o: Object3D) => {
          if (!(o instanceof Mesh)) return;
          const g = o.geometry as BufferGeometry;
          const p = g.getAttribute('position');
          const n = g.getAttribute('normal');
          const pos = new Float32Array(p.count * 3);
          const nor = new Float32Array(p.count * 3);
          const v = new Vector3();
          for (let i = 0; i < p.count; i++) {
            v.fromBufferAttribute(p as BufferAttribute, i).applyMatrix4(o.matrixWorld).toArray(pos, i * 3);
            v.fromBufferAttribute(n as BufferAttribute, i).transformDirection(o.matrixWorld).toArray(nor, i * 3);
          }
          list.push({ slot: (o.material as MeshStandardMaterial).name, pos, nor, idx: Uint32Array.from(g.index!.array) });
        });
        parts.set(node.name, list);
      }
      kit = parts;
    })
    .catch((e: unknown) => {
      loading = null;
      throw e;
    });
  return loading;
}

let shared: MeshStandardMaterial | null = null;

/** One material for everybody: colour, roughness and metalness are per vertex. */
function material(): MeshStandardMaterial {
  if (shared) return shared;
  shared = new MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1 });
  shared.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aRm;\nvarying vec4 vRm;\nvarying vec3 vAt;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRm = aRm;\nvAt = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec4 vRm;
varying vec3 vAt;
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n2(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}`)
      // hair strands and cloth folds, drawn on the model itself
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        if (vRm.w > 1.5) {
          diffuseColor.rgb *= 0.86 + 0.2 * n2(vec2(vAt.y * 26.0 + n2(vAt.xz * 14.0) * 3.0, atan(vAt.x, vAt.z) * 5.0))
            + 0.05 * n2(vAt.xy * 420.0);
        } else if (vRm.w > 0.5) {
          float a = atan(vAt.x, vAt.z + 0.02);
          diffuseColor.rgb *= 0.70 + 0.34 * n2(vec2(a * 38.0 + n2(vAt.xy * 30.0) * 2.5, vAt.y * 9.0)) + 0.14 * n2(vec2(a * 90.0, vAt.y * 16.0));
        }`,
      )
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRm.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vRm.y;')
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
        totalEmissiveRadiance += diffuseColor.rgb * vRm.z;`,
      )
      // soft skin/cloth: light wraps a little past the terminator
      .replace(
        '#include <opaque_fragment>',
        `float rim = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.0);
        outgoingLight += diffuseColor.rgb * rim * 0.22 * (1.0 - vRm.y);
        #include <opaque_fragment>`,
      );
  };
  return shared;
}

function palette(look: PersonaLook): Record<string, Color> {
  const skin = new Color(look.skin);
  return {
    skin,
    lip: skin.clone().lerp(new Color('#a8433c'), 0.45),
    freckle: skin.clone().lerp(new Color('#7a3f1c'), 0.45),
    blush: skin.clone().lerp(new Color('#e8604f'), 0.38),
    hair: new Color(look.hair),
    shirt: new Color(look.shirt).lerp(new Color('#808080'), 0.12),
  };
}

function mesh(parts: [string, Matrix4?][], cols: Record<string, Color>): Mesh {
  const geos: { g: PartGeo; m?: Matrix4 }[] = [];
  for (const [name, m] of parts) for (const g of kit!.get(name) ?? []) geos.push({ g, m });
  const nv = geos.reduce((a, { g }) => a + g.pos.length / 3, 0);
  const ni = geos.reduce((a, { g }) => a + g.idx.length, 0);
  const pos = new Float32Array(nv * 3);
  const nor = new Float32Array(nv * 3);
  const col = new Float32Array(nv * 3);
  const rm = new Float32Array(nv * 4);
  const idx = new Uint32Array(ni);
  const v = new Vector3();
  let p = 0;
  let k = 0;
  for (const { g, m } of geos) {
    const [hex, ro, me] = SLOTS[g.slot] ?? ['#888888', 0.6, 0];
    const c = cols[g.slot] ?? new Color(hex ?? '#888888');
    const n = g.pos.length / 3;
    for (let i = 0; i < n; i++) {
      v.fromArray(g.pos, i * 3);
      if (m) v.applyMatrix4(m);
      v.toArray(pos, (p + i) * 3);
      c.toArray(col, (p + i) * 3);
      rm[(p + i) * 4] = ro;
      rm[(p + i) * 4 + 1] = me;
      rm[(p + i) * 4 + 2] = g.slot === 'halo' ? 1.2 : 0;
      rm[(p + i) * 4 + 3] = g.slot === 'hair' ? 1 : CLOTH.has(g.slot) ? 2 : 0;
    }
    nor.set(g.nor, p * 3);
    for (let i = 0; i < g.idx.length; i++) idx[k++] = g.idx[i] + p;
    p += n;
  }
  const geo = new BufferGeometry();
  geo.setAttribute('position', new BufferAttribute(pos, 3));
  geo.setAttribute('normal', new BufferAttribute(nor, 3));
  geo.setAttribute('color', new BufferAttribute(col, 3));
  geo.setAttribute('aRm', new BufferAttribute(rm, 4));
  geo.setIndex(new BufferAttribute(idx, 1));
  const out = new Mesh(geo, material());
  out.frustumCulled = false;
  return out;
}

const HATS = new Set(['cap', 'cap-back', 'beret']);
const OPEN_EYES = new Set([0, 2, 4]);

/** A live character: body, head, blinking eyes and two arms (5 draw calls). */
export class Character {
  readonly root = new Group();
  private readonly head = new Group();
  private readonly eyes: Mesh[] = [];
  private readonly arms: Mesh[] = [];
  private readonly wave: Mesh[] = [];
  private readonly phase: number;
  private waveUntil = 0;

  constructor(
    spec: CharSpec,
    private readonly pose: Pose,
    seed: number,
  ) {
    const { look } = spec;
    const cols = palette(look);
    this.phase = (seed % 997) / 7;
    const body: [string, Matrix4?][] = [['torso'], [pose === 'sit' ? 'legs-sit' : 'legs-stand']];
    if (spec.outfit) body.push([`fit-${spec.outfit}`]);
    else if (look.shirtDetail === 2) body.push(['fit-tie']);
    this.root.add(mesh(body, cols));

    const hat = HATS.has(spec.accessory) && look.hairstyle !== 4 && look.hairstyle !== 7;
    const head: [string, Matrix4?][] = [
      ['head'],
      [hat ? 'hair-hat' : `hair${look.hairstyle}`],
      [`brow${look.eyebrowStyle}`],
      [`mouth${look.mouthStyle}`],
    ];
    if (look.facialHair) head.push([`beard${look.facialHair}`]);
    if (look.blemish) head.push([`skin${look.blemish}`]);
    if (spec.accessory !== 'none') head.push([`acc-${spec.accessory}`]);
    this.head.add(mesh(head, cols));
    this.head.position.y = HEAD_Z;
    this.root.add(this.head);

    const e = look.eyeStyle;
    const open = OPEN_EYES.has(e);
    const y = 0.205 * EYE[1] * HEAD_SCALE;
    const lift = new Matrix4().makeTranslation(0, -y, 0);
    for (const k of ['l', 'r'] as const) {
      const style = e === 4 ? (k === 'l' ? 0 : 3) : e;
      const m = mesh([[`eye${style}-${k}`, lift]], cols);
      m.position.y = y;
      m.userData.blink = open && !(e === 4 && k === 'r');
      this.eyes.push(m);
      this.head.add(m);
    }
    const kind = pose === 'idle' ? 'idle' : 'type';
    (['l', 'r'] as const).forEach((k, i) => {
      const s = i ? 1 : -1;
      for (const [set, name] of [
        [this.arms, `arm-${kind}-${k}`],
        [this.wave, `arm-wave-${k}`],
      ] as const) {
        if (set === this.wave && !i) continue;
        const a = mesh([[name]], cols);
        a.position.set(s * SHOULDER[0], SHOULDER[1], 0);
        a.visible = set === this.arms;
        set.push(a);
        this.root.add(a);
      }
    });
    this.root.userData.hip = HIP[pose];
  }

  greet(t: number): void {
    this.waveUntil = t + 2;
  }

  /** `live` false = neutral still pose (portraits, animations off). */
  update(t: number, live: boolean): void {
    const p = this.phase;
    const greeting = t < this.waveUntil;
    this.wave[0].visible = greeting;
    this.arms[1].visible = !greeting;
    if (!live) return;
    const T = t + p;
    this.root.scale.y = 1 + 0.006 * Math.sin(T * 1.9);
    const glance = Math.sin(T * 0.31) + Math.sin(T * 0.83 + p);
    const typing = this.pose !== 'idle' && !greeting && Math.sin(T * 0.47 + p * 2) > -0.75;
    this.head.rotation.set(
      greeting ? -0.06 : (typing ? 0.1 : 0) + 0.025 * Math.sin(T * 1.3),
      greeting ? 0 : 0.16 * glance * (typing ? 0.45 : 1),
      0.03 * Math.sin(T * 0.7),
    );
    this.arms.forEach((a, i) => {
      if (typing) {
        const k = T * 11 + i * 2.1;
        a.rotation.x = 0.028 * Math.sin(k) * (0.5 + 0.5 * Math.sin(T * 1.7 + i));
        a.rotation.y = 0.03 * Math.sin(T * 2.3 + i * 3);
      } else {
        a.rotation.x = MathUtils.lerp(a.rotation.x, 0.03 * Math.sin(T * 1.9), 0.2);
      }
    });
    this.wave[0].rotation.z = greeting ? -0.12 + 0.2 * Math.sin(t * 11) : 0;
    const blink = (T * 0.27) % 1;
    const lid = blink < 0.035 ? Math.max(0.08, Math.abs(1 - blink / 0.0175)) : 1;
    for (const eye of this.eyes) if (eye.userData.blink) eye.scale.y = lid;
  }

  dispose(): void {
    this.root.traverse((o) => {
      if (o instanceof Mesh) (o.geometry as BufferGeometry).dispose();
    });
  }
}
