import {
  DoubleSide,
  Group,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Texture,
  type BufferAttribute,
} from 'three';
import { loadImage } from './assets';
import { cityCam } from './geom';

/**
 * Life in the streets: pre-rendered vehicles on camera-facing cards that are
 * depth-tested against the relief, so they pass behind towers and trees.
 * Roads mirror art/blender/city.py (`ave`, STREETS).
 */
const TILE = 3.4; // world units per atlas tile
const ROWS = 10;
const [CARS, SAIL, STEAM] = [8, 8, 9];
const STREETS = [10.05, -9.0]; // z
const avenue = (z: number): number => -0.55 * Math.sin(z * 0.24);
const street = (s: number, x: number): number => s - Math.sign(-s) * 0.012 * Math.max(0, Math.abs(x) - 15) ** 1.8;

/** Heading = atlas column. */
const [EAST, NORTH, WEST, SOUTH] = [0, 1, 2, 3];

interface Mover {
  card: Mesh<PlaneGeometry, MeshBasicMaterial>;
  s: number; // distance along the lane
  speed: number;
  len: number;
}

interface Lane {
  heading: number;
  length: number;
  at: (s: number) => [number, number]; // x, z
  /** Stop-line distances and which axis they belong to. */
  stops: number[];
  movers: Mover[];
  boat: boolean;
}

const CYCLE = 18; // seconds of a full traffic-light cycle

function coastLimits(country: string): [number, number] {
  return [country === 'it' ? -11.6 : -21, country === 'ca' ? 11.6 : 21];
}

export class Traffic {
  readonly group = new Group();
  private readonly lanes: Lane[] = [];
  private readonly clouds: Mesh<PlaneGeometry, MeshBasicMaterial>[] = [];
  private last = -1;
  private disposed = false;

  constructor(country: string, theme: string) {
    const eye = new PerspectiveCamera();
    const cam = cityCam(theme);
    eye.position.set(...cam.pos);
    eye.lookAt(...cam.target);
    const [x0, x1] = coastLimits(country);
    const north = country === 'us' ? -15.6 : -25.5;
    const south = 20;
    this.lane(NORTH, south - north, (s) => [avenue(south - s) + 0.48, south - s], [south - STREETS[0] - 1.9, south - STREETS[1] - 1.9]);
    this.lane(SOUTH, south - north, (s) => [avenue(north + s) - 0.48, north + s], [STREETS[1] - north - 1.9, STREETS[0] - north - 1.9]);
    for (const z of STREETS) {
      this.lane(EAST, x1 - x0, (s) => [x0 + s, street(z, x0 + s) + 0.42], [avenue(z) - x0 - 2.1]);
      this.lane(WEST, x1 - x0, (s) => [x1 - s, street(z, x1 - s) - 0.42], [x1 - avenue(z) - 2.1]);
    }
    if (country === 'us') {
      this.lane(EAST, 46, (s) => [-23 + s, -19.6], [], true);
      this.lane(WEST, 46, (s) => [23 - s, -23.4], [], true);
    } else if (country === 'ca' || country === 'it') {
      const sx = country === 'ca' ? 1 : -1;
      this.lane(NORTH, 46, (s) => [sx * 15.6, 20 - s], [], true);
      this.lane(SOUTH, 46, (s) => [sx * 14.3, -26 + s], [], true);
    }
    void this.load(theme, eye);
  }

  private lane(heading: number, length: number, at: Lane['at'], stops: number[], boat = false): void {
    this.lanes.push({ heading, length, at, stops, movers: [], boat });
  }

  private async load(theme: string, eye: PerspectiveCamera): Promise<void> {
    const [atlas, ...clouds] = await Promise.all([
      loadImage(`city/traffic-${theme}.webp`),
      ...(theme === 'satellite' ? [] : [loadImage('city/cloud0.webp'), loadImage('city/cloud1.webp')]),
    ]).catch(() => []);
    if (!atlas || this.disposed) return;
    // plates store display-ready pixels: keep three.js from converting again
    const raw = (img: HTMLImageElement): Texture => {
      const t = new Texture(img);
      t.minFilter = LinearMipmapLinearFilter;
      t.magFilter = LinearFilter;
      t.needsUpdate = true;
      return t;
    };
    const map = raw(atlas);
    const card = (t: Texture, w: number, h: number): Mesh<PlaneGeometry, MeshBasicMaterial> => {
      const m = new Mesh(
        new PlaneGeometry(w, h),
        new MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false, side: DoubleSide }),
      );
      m.material.onBeforeCompile = (s) => {
        s.fragmentShader = s.fragmentShader.replace('#include <colorspace_fragment>', '');
      };
      m.quaternion.copy(eye.quaternion);
      this.group.add(m);
      return m;
    };
    let n = 0;
    this.lanes.forEach((lane, li) => {
      const count = lane.boat ? 2 : lane.heading === NORTH || lane.heading === SOUTH ? 5 : 4;
      for (let i = 0; i < count; i++) {
        n++;
        const row = lane.boat ? (i % 2 ? STEAM : SAIL) : (n * 5 + li) % CARS;
        const m = card(map, TILE, TILE);
        const uv = m.geometry.getAttribute('uv') as BufferAttribute;
        for (let k = 0; k < 4; k++) uv.setXY(k, (lane.heading + uv.getX(k)) / 4, 1 - (row + 1 - uv.getY(k)) / ROWS);
        lane.movers.push({
          card: m,
          s: ((i + 0.4 + 0.23 * ((n * 7) % 4)) / count) * lane.length,
          speed: lane.boat ? 0.35 + 0.12 * i : 1.5 + 0.35 * ((n * 3) % 4),
          len: row >= 6 && !lane.boat ? 2.9 : 1.6,
        });
      }
      lane.movers.sort((a, b) => a.s - b.s);
    });
    clouds.forEach((img, i) => {
      const m = card(raw(img), 13 - i * 2, 7.6 - i * 1.2);
      m.renderOrder = 5;
      m.material.opacity = theme === 'dusk' ? 0.34 : 0.72;
      if (theme === 'dusk') m.material.color.set('#c9a0b8');
      m.material.depthTest = false;
      this.clouds.push(m);
    });
    this.towards = [eye.position.x, eye.position.y, eye.position.z];
    this.place();
  }

  private towards: [number, number, number] = [0, 0, 0];

  update(t: number, animate: boolean): void {
    const dt = this.last < 0 || !animate ? 0 : Math.min(0.1, t - this.last);
    this.last = t;
    this.clouds.forEach((c, i) => {
      const x = ((t * (0.32 + 0.14 * i) + i * 23) % 46) - 23;
      c.position.set(x, 15, i ? -21 : 9);
    });
    if (!dt) return;
    const phase = (t % CYCLE) / CYCLE;
    for (const lane of this.lanes) {
      const ns = lane.heading === NORTH || lane.heading === SOUTH;
      const green = ns ? phase < 0.5 : phase > 0.58 && phase < 0.92;
      const { movers } = lane;
      movers.forEach((m, i) => {
        const ahead = movers[(i + 1) % movers.length];
        let free = movers.length > 1 ? (ahead.s - m.s + lane.length) % lane.length : lane.length;
        free -= (ahead.len + m.len) / 2 + 0.25;
        if (!green && !lane.boat)
          for (const s of lane.stops) if (m.s <= s + 0.05) free = Math.min(free, s - m.s);
        const v = lane.boat ? m.speed : Math.max(0, Math.min(m.speed, free * 1.8));
        m.s += v * dt;
        if (m.s >= lane.length) m.s -= lane.length;
      });
      movers.sort((a, b) => a.s - b.s);
    }
    this.place();
  }

  private place(): void {
    const [ex, ey, ez] = this.towards;
    for (const lane of this.lanes)
      for (const m of lane.movers) {
        const [x, z] = lane.at(m.s);
        // slide the card along its own sight line: same picture, no z-fighting with the road
        const k = 1.7 / Math.hypot(ex - x, ey, ez - z);
        m.card.position.set(x + (ex - x) * k, ey * k, z + (ez - z) * k);
        m.card.scale.setScalar(1 - k);
        m.card.material.opacity = Math.min(1, m.s / 1.6, (lane.length - m.s) / 1.6);
      }
  }

  dispose(): void {
    this.disposed = true;
    this.group.removeFromParent();
    this.group.traverse((o) => {
      if (o instanceof Mesh) {
        (o.geometry as PlaneGeometry).dispose();
        const mat = o.material as MeshBasicMaterial;
        mat.map?.dispose();
        mat.dispose();
      }
    });
  }
}
