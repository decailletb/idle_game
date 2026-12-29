import cityLayout from '../../assets/city/layout.json';
import officeLayout from '../../assets/office/layout.json';

/**
 * Pure camera math shared by the HTML overlays (tap targets, name tags) and
 * the WebGL scenes. Every scene is a Cycles-rendered plate; its camera is
 * exported next to it, so world points can be placed on the image exactly.
 * World axes are three.js': x right, y up, z towards the viewer.
 */

export type Vec3 = [number, number, number];

export interface CamSpec {
  pos: Vec3;
  target: Vec3;
  fov: number;
}

export interface Rect {
  /** Percentages of the scene box. */
  left: number;
  top: number;
  width: number;
  height: number;
}

export const CITY = cityLayout as unknown as {
  aspect: number;
  depth: [number, number];
  cams: Record<string, CamSpec>;
  slots: Record<string, [number, number]>;
};

export const OFFICE = officeLayout as unknown as {
  aspect: number;
  depth: [number, number];
  cam: CamSpec;
  /** x, z, rotation in degrees */
  slots: Vec3[];
  founder: { aspect: number; cam: CamSpec; slot: Vec3 };
};

const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: Vec3, b: Vec3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vec3, b: Vec3): Vec3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: Vec3): Vec3 => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};

/** World point -> [x%, y%] of the plate. */
export function project(cam: CamSpec, aspect: number, p: Vec3): [number, number] {
  const f = unit(sub(cam.target, cam.pos));
  const r = unit(cross(f, [0, 1, 0]));
  const u = cross(r, f);
  const d = sub(p, cam.pos);
  const z = dot(d, f);
  const t = Math.tan((cam.fov * Math.PI) / 360) * z;
  return [50 + (dot(d, r) / (t * aspect)) * 50, 50 - (dot(d, u) / t) * 50];
}

/** Screen box of a world-space box. */
export function boxRect(cam: CamSpec, aspect: number, lo: Vec3, hi: Vec3): Rect {
  let [x0, y0, x1, y1] = [1e9, 1e9, -1e9, -1e9];
  for (const x of [lo[0], hi[0]])
    for (const y of [lo[1], hi[1]])
      for (const z of [lo[2], hi[2]]) {
        const [a, b] = project(cam, aspect, [x, y, z]);
        x0 = Math.min(x0, a);
        x1 = Math.max(x1, a);
        y0 = Math.min(y0, b);
        y1 = Math.max(y1, b);
      }
  x0 = Math.max(0, x0);
  y0 = Math.max(0, y0);
  return { left: x0, top: y0, width: Math.min(100, x1) - x0, height: Math.min(100, y1) - y0 };
}

const SITE_HEIGHT: Record<string, number> = {
  garage: 1.6,
  loft: 3.6,
  paloalto: 3,
  campus: 2,
  seattle: 5.5,
  nyc: 9,
  tower: 12,
  orbital: 6,
};

export const cityCam = (themeId: string): CamSpec => CITY.cams[themeId] ?? CITY.cams.daylight;

/** Tap target of a site: its lot plus the volume of the finished building. */
export function siteRect(themeId: string, siteId: string, tall: boolean): Rect {
  const [x, z] = CITY.slots[siteId];
  const h = tall ? SITE_HEIGHT[siteId] : 1.4;
  return boxRect(cityCam(themeId), CITY.aspect, [x - 3.3, 0, z - 2], [x + 3.3, h, z + 2.9]);
}

/** Tap target of a desk slot (0..3), person included. */
export function deskRect(slot: number): Rect {
  const [x, z] = OFFICE.slots[slot];
  return boxRect(OFFICE.cam, OFFICE.aspect, [x - 0.62, 0.1, z - 0.1], [x + 0.62, 1.42, z + 0.75]);
}

export const rectStyle = (r: Rect): string =>
  `left:${r.left.toFixed(2)}%;top:${r.top.toFixed(2)}%;width:${r.width.toFixed(2)}%;height:${r.height.toFixed(2)}%`;
