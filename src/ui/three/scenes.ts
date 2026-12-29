import {
  CanvasTexture,
  DirectionalLight,
  HemisphereLight,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  Spherical,
  SRGBColorSpace,
  Vector3,
} from 'three';
import { Character, loadKit, type CharSpec, type Pose } from './chars';
import { CITY, cityCam, OFFICE, project, type CamSpec, type Vec3 } from './geom';
import { cityPlate, floorPlate, founderPlate, type FloorState, type Plate, type SiteState } from './plate';
import { Relief } from './relief';
import { environment, paint } from './stage';
import { Traffic } from './traffic';

export interface CitySceneState {
  kind: 'city';
  country: string;
  theme: string;
  sites: Record<string, SiteState>;
}

export interface Occupant extends CharSpec {
  id: number | string;
  slot: number;
  pose: Pose;
  seed: number;
}

export interface FloorSceneState extends FloorState {
  kind: 'floor';
  people: Occupant[];
}

export interface FounderSceneState {
  kind: 'founder';
  stage: number;
  person: CharSpec;
}

export type SceneState = CitySceneState | FloorSceneState | FounderSceneState;

/** Light rig matching each room's path-traced mood. */
const MOODS: Record<string, { sky: string; ground: string; hemi: number; key: string; sun: number; env: number; fill?: string }> = {
  concrete: { sky: '#fff4e6', ground: '#77746f', hemi: 1.0, key: '#ffe9cc', sun: 1.7, env: 0.4 },
  startup: { sky: '#ffffff', ground: '#c9ab84', hemi: 1.25, key: '#fff4e4', sun: 1.8, env: 0.5 },
  jungle: { sky: '#fffbe8', ground: '#a8724e', hemi: 1.15, key: '#fff0cf', sun: 1.7, env: 0.4 },
  sunset: { sky: '#ffd9b0', ground: '#7a4030', hemi: 0.95, key: '#ffc07a', sun: 1.8, env: 0.3 },
  neon: { sky: '#a58cff', ground: '#2a1c4a', hemi: 0.75, key: '#ff7ad0', sun: 1.2, env: 0.22, fill: '#38c8ff' },
  zen: { sky: '#fff3dc', ground: '#b09468', hemi: 1.15, key: '#ffecc8', sun: 1.8, env: 0.45 },
  gold: { sky: '#ffdca4', ground: '#4a2f1c', hemi: 0.9, key: '#ffcf86', sun: 1.7, env: 0.32 },
  diamond: { sky: '#eef5ff', ground: '#b4c2d4', hemi: 1.25, key: '#f4f8ff', sun: 1.8, env: 0.55 },
};
const FOUNDER_MOODS = ['concrete', 'sunset', 'diamond', 'diamond'];

let blobTex: CanvasTexture | null = null;
function blob(): CanvasTexture {
  if (blobTex) return blobTex;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  const r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  r.addColorStop(0, 'rgba(0,0,0,.55)');
  r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  blobTex = new CanvasTexture(c);
  blobTex.colorSpace = SRGBColorSpace;
  return blobTex;
}

/** A plate, its live actors and a camera that can lean a few degrees. */
export class PlateScene {
  readonly canvas = document.createElement('canvas');
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera();
  private relief: Relief | null = null;
  private cam: CamSpec = OFFICE.cam;
  private aspect = OFFICE.aspect;
  private readonly people = new Map<string, Character>();
  private readonly shadows: Mesh[] = [];
  private traffic: Traffic | null = null;
  private lights: { hemi: HemisphereLight; key: DirectionalLight; fill: DirectionalLight } | null = null;
  private plateKey = '';
  private stateKey = '';
  private job = 0;
  /** Requested / eased camera lean, radians. */
  readonly lean = { x: 0, y: 0, tx: 0, ty: 0 };
  ready = false;
  /** Set when a frame must be drawn even if nothing animates. */
  dirty = true;
  onReady: (() => void) | null = null;

  constructor(readonly maxLean: number) {
    this.canvas.className = 'scene-canvas';
    this.canvas.setAttribute('aria-hidden', 'true');
  }

  get live(): boolean {
    return this.people.size > 0 || this.traffic !== null;
  }

  async set(state: SceneState): Promise<void> {
    const key = JSON.stringify(state);
    if (key === this.stateKey) return;
    this.stateKey = key;
    const job = ++this.job;
    const pk =
      state.kind === 'city'
        ? `${state.country}|${state.theme}|${JSON.stringify(state.sites)}`
        : state.kind === 'floor'
          ? `${state.theme}|${state.desks.join()}|${state.perks?.join() ?? '-'}`
          : `founder${state.stage}`;
    if (pk !== this.plateKey) {
      const plate = await (state.kind === 'city'
        ? cityPlate(state.country, state.theme, state.sites)
        : state.kind === 'floor'
          ? floorPlate(state)
          : founderPlate(state.stage)
      ).catch(() => null);
      if (job !== this.job) return;
      if (!plate) {
        this.stateKey = '';
        return;
      }
      this.plateKey = pk;
      this.setPlate(state, plate);
    }
    if (state.kind !== 'city') {
      await loadKit().catch(() => undefined);
      if (job !== this.job) return;
      this.populate(state);
    } else {
      this.traffic?.dispose();
      this.traffic = new Traffic(state.country, state.theme);
      this.scene.add(this.traffic.group);
    }
    this.dirty = true;
    this.ready = true;
    this.onReady?.();
  }

  private setPlate(state: SceneState, plate: Plate): void {
    const spec =
      state.kind === 'city'
        ? { cam: cityCam(state.theme), aspect: CITY.aspect, depth: CITY.depth, n: 240 }
        : state.kind === 'floor'
          ? { cam: OFFICE.cam, aspect: OFFICE.aspect, depth: OFFICE.depth, n: 220 }
          : { cam: OFFICE.founder.cam, aspect: OFFICE.founder.aspect, depth: OFFICE.depth, n: 220 };
    if (!this.relief || this.cam !== spec.cam) {
      if (this.relief) {
        this.scene.remove(this.relief.mesh);
        this.relief.dispose();
      }
      this.cam = spec.cam;
      this.aspect = spec.aspect;
      this.relief = new Relief(spec.cam, spec.aspect, spec.depth, spec.n);
      this.scene.add(this.relief.mesh);
      this.camera.fov = spec.cam.fov;
      this.camera.aspect = spec.aspect;
      this.camera.near = state.kind === 'city' ? 10 : 1;
      this.camera.far = state.kind === 'city' ? 400 : 60;
      this.camera.updateProjectionMatrix();
    }
    this.relief.set(plate);
    // First paint without waiting for WebGL; also the no-WebGL rendering.
    if (!this.ready) {
      const { canvas } = this;
      if (!canvas.width || canvas.width < 2) {
        canvas.width = plate.color.width;
        canvas.height = plate.color.height;
      }
      canvas.getContext('2d')!.drawImage(plate.color, 0, 0, canvas.width, canvas.height);
    }
    if (state.kind !== 'city') this.mood(state.kind === 'floor' ? state.theme : FOUNDER_MOODS[state.stage]);
  }

  private mood(id: string): void {
    const m = MOODS[id] ?? MOODS.startup;
    if (!this.lights) {
      const hemi = new HemisphereLight();
      const key = new DirectionalLight();
      const fill = new DirectionalLight();
      key.position.set(-2, 4, 5);
      fill.position.set(4, 2.5, 1);
      this.lights = { hemi, key, fill };
      this.scene.add(hemi, key, fill);
      this.scene.environment = environment();
    }
    const { hemi, key, fill } = this.lights;
    hemi.color.set(m.sky);
    hemi.groundColor.set(m.ground);
    hemi.intensity = m.hemi * 0.6;
    key.color.set(m.key);
    key.intensity = m.sun * 0.78;
    fill.color.set(m.fill ?? m.sky);
    fill.intensity = m.fill ? 1.6 : 0.5;
    this.scene.environmentIntensity = m.env * 0.6;
  }

  private populate(state: FloorSceneState | FounderSceneState): void {
    const list: (Occupant & { at: Vec3 })[] =
      state.kind === 'floor'
        ? state.people.map((p) => ({ ...p, at: OFFICE.slots[p.slot] }))
        : [{ ...state.person, id: 'founder', slot: 0, pose: 'sit', seed: 3, at: OFFICE.founder.slot }];
    const keep = new Set<string>();
    for (const s of this.shadows) this.scene.remove(s);
    this.shadows.length = 0;
    for (const p of list) {
      const key = JSON.stringify([p.id, p.slot, p.pose, p.accessory, p.outfit, p.look]);
      keep.add(key);
      if (!this.people.has(key)) {
        const c = new Character(p, p.pose, p.seed);
        c.root.userData.id = String(p.id);
        c.root.position.set(p.at[0], c.root.userData.hip as number, p.at[1]);
        c.root.rotation.y = MathUtils.degToRad(p.at[2]);
        this.people.set(key, c);
        this.scene.add(c.root);
      }
      if (p.pose !== 'sit') {
        const m = new Mesh(
          new PlaneGeometry(0.7, 0.5),
          new MeshBasicMaterial({ map: blob(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -40 }),
        );
        m.rotation.x = -Math.PI / 2;
        m.position.set(p.at[0], 0.03, p.at[1]);
        this.shadows.push(m);
        this.scene.add(m);
      }
    }
    for (const [key, c] of this.people)
      if (!keep.has(key)) {
        this.scene.remove(c.root);
        c.dispose();
        this.people.delete(key);
      }
  }

  greet(id: string, t: number): void {
    for (const c of this.people.values()) if (c.root.userData.id === id) c.greet(t);
    this.dirty = true;
  }

  /** Where a world point is now, in % of the box (follows the lean). */
  locate(p: Vec3): [number, number] {
    const v = new Vector3(...p).project(this.camera);
    return [50 + v.x * 50, 50 - v.y * 50];
  }

  rest(p: Vec3): [number, number] {
    return project(this.cam, this.aspect, p);
  }

  /** Returns true when the camera is still moving. */
  private aim(dt: number): boolean {
    const l = this.lean;
    const k = 1 - Math.exp(-dt * 9);
    l.x += (l.tx - l.x) * k;
    l.y += (l.ty - l.y) * k;
    const target = new Vector3(...this.cam.target);
    const s = new Spherical().setFromVector3(new Vector3(...this.cam.pos).sub(target));
    s.theta += l.x;
    s.phi += l.y;
    this.camera.position.setFromSpherical(s).add(target);
    this.camera.lookAt(target);
    // lean in a little: the frame never runs past the edge of the plate
    this.camera.zoom = 1 + 1.35 * Math.abs(l.x) + 1.2 * Math.abs(l.y);
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
    return Math.abs(l.tx - l.x) + Math.abs(l.ty - l.y) > 0.0004;
  }

  resize(w: number, dpr: number): void {
    const px = Math.round(Math.min(w * dpr, this.aspect < 1 ? 1100 : 1080));
    const py = Math.round(px / this.aspect);
    if (this.canvas.width === px && this.canvas.height === py) return;
    const old = this.ready || this.relief ? this.canvas : null;
    let copy: HTMLCanvasElement | null = null;
    if (old && old.width > 1) {
      copy = document.createElement('canvas');
      copy.width = old.width;
      copy.height = old.height;
      copy.getContext('2d')!.drawImage(old, 0, 0);
    }
    this.canvas.width = px;
    this.canvas.height = py;
    if (copy) this.canvas.getContext('2d')!.drawImage(copy, 0, 0, px, py);
    this.dirty = true;
  }

  frame(t: number, dt: number, animate: boolean): void {
    if (!this.ready || !this.relief) return;
    const moving = this.aim(dt);
    if (!animate && !moving && !this.dirty) return;
    this.relief.time(animate ? t : 0);
    for (const c of this.people.values()) c.update(t, animate);
    this.traffic?.update(t, animate);
    this.dirty = moving;
    paint(this.scene, this.camera, this.canvas);
  }

  dispose(): void {
    this.job++;
    this.relief?.dispose();
    this.traffic?.dispose();
    for (const c of this.people.values()) c.dispose();
    this.people.clear();
  }
}

