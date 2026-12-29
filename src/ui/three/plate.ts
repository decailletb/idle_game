import { assetMeta, loadImage, type CityMeta, type Crop, type RoomMeta } from './assets';

/**
 * A plate = the path-traced picture of a scene + its depth map. Whatever can
 * change (HQs, desks, upgrades) is a feathered crop drawn over the base, in
 * colour and in depth, so any combination keeps ray-traced light and shadows.
 */
export interface Plate {
  color: HTMLCanvasElement;
  depth: HTMLCanvasElement;
  water: HTMLCanvasElement | null;
}

export interface Layer {
  sheet: string;
  crop: Crop;
}

const canvas = (w: number, h: number, read = false): [HTMLCanvasElement, CanvasRenderingContext2D] => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return [c, c.getContext('2d', { willReadFrequently: read })!];
};

/**
 * Cut from a crop whatever lies behind the things already in the picture: its
 * soft shadow would otherwise paint over a neighbour standing in front.
 */
function behind(crop: CanvasRenderingContext2D, z: CanvasRenderingContext2D, now: ImageData): void {
  const { width: hw, height: hh } = now;
  const { width: w, height: h } = crop.canvas;
  const c = crop.getImageData(0, 0, w, h);
  const d = z.getImageData(0, 0, hw, hh);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = (Math.min(hh - 1, y >> 1) * hw + Math.min(hw - 1, x >> 1)) * 4;
      if (d.data[i + 3] > 8 && d.data[i] > now.data[i] + 5) c.data[(y * w + x) * 4 + 3] = 0;
    }
  for (let i = 0; i < d.data.length; i += 4) if (d.data[i] > now.data[i] + 5) d.data[i + 3] = 0;
  crop.putImageData(c, 0, 0);
  z.putImageData(d, 0, 0);
}

async function compose(base: string, w: number, h: number, layers: Layer[], water: boolean): Promise<Plate> {
  const sheets = [...new Set(layers.map((l) => l.sheet))];
  const [img, zimg, ...rest] = await Promise.all([
    loadImage(`${base}.webp`),
    loadImage(`${base}-z.webp`),
    ...sheets.flatMap((s) => [loadImage(`${s}.webp`), loadImage(`${s}-z.webp`)]),
  ]);
  const hw = w >> 1;
  const hh = h >> 1;
  const [color, cg] = canvas(w, h);
  const [depth, dg] = canvas(hw, hh, !water);
  cg.drawImage(img, 0, 0, w, h);
  dg.drawImage(zimg, 0, 0, hw, hh, 0, 0, hw, hh);
  let wat: HTMLCanvasElement | null = null;
  let wg: CanvasRenderingContext2D | null = null;
  if (water) {
    [wat, wg] = canvas(hw, hh);
    wg.drawImage(zimg, 0, hh, hw, hh, 0, 0, hw, hh);
  }
  for (const { sheet, crop } of layers) {
    const i = sheets.indexOf(sheet) * 2;
    const [sx, sy, cw, ch, x, y] = crop;
    if (water) {
      // city lots never hide each other's ground: back-to-front is enough
      cg.drawImage(rest[i], sx, sy, cw, ch, x, y, cw, ch);
      dg.drawImage(rest[i + 1], sx >> 1, sy >> 1, cw >> 1, ch >> 1, x >> 1, y >> 1, cw >> 1, ch >> 1);
      continue;
    }
    const [zw, zh] = [cw >> 1, ch >> 1];
    const [c, tc] = canvas(cw, ch, true);
    const [z, tz] = canvas(zw, zh, true);
    tc.drawImage(rest[i], sx, sy, cw, ch, 0, 0, cw, ch);
    tz.drawImage(rest[i + 1], sx >> 1, sy >> 1, zw, zh, 0, 0, zw, zh);
    behind(tc, tz, dg.getImageData(x >> 1, y >> 1, zw, zh));
    cg.drawImage(c, x, y);
    dg.drawImage(z, x >> 1, y >> 1);
  }
  return { color, depth, water: wat };
}

export type SiteState = 'free' | 'built' | 'works';

/** Sites from the back of the scene to the front, so nearer ones cover. */
const SITE_ORDER = ['tower', 'orbital', 'seattle', 'nyc', 'paloalto', 'campus', 'garage', 'loft'];

export function cityPlate(country: string, theme: string, sites: Record<string, SiteState>): Promise<Plate> {
  const name = `city/${country}-${theme}`;
  const meta = assetMeta<CityMeta>(name);
  if (!meta) return Promise.reject(new Error(`no plate ${name}`));
  const layers = SITE_ORDER.flatMap((id) => {
    const st = sites[id];
    return st === 'built' || st === 'works' ? [{ sheet: `${name}-${st}`, crop: meta.sites[id][st] }] : [];
  });
  return compose(name, meta.w, meta.h, layers, true);
}

export interface FloorState {
  theme: string;
  /** Station def id per slot, null = free. */
  desks: (string | null)[];
  /** Bought upgrades shown as props; null = regular upper floor. */
  perks: string[] | null;
}

/** Paint order of the ground-floor props: big dark ones last, they own their edges. */
const PERK_ORDER = ['hr', 'aura', 'agile', 'synergy', 'talent', 'moonshot', 'mentorship', 'chairs', 'coffee', 'fiber'];

/** Back wall first, then the two back desks, then the front ones. */
export function floorPlate({ theme, desks, perks }: FloorState): Promise<Plate> {
  const meta = assetMeta<RoomMeta>(`office/${theme}`);
  if (!meta) return Promise.reject(new Error(`no room ${theme}`));
  const layers: Layer[] = [];
  for (const p of PERK_ORDER) if (perks?.includes(p) && meta.perks[p]) layers.push({ sheet: `office/${theme}-perks`, crop: meta.perks[p] });
  desks.forEach((d, i) => {
    const crop = d ? meta.desks[`${d}${i}`] : undefined;
    if (crop) layers.push({ sheet: `office/${theme}-desks`, crop });
  });
  return compose(`office/${theme}${perks ? '-ground' : ''}`, meta.w, meta.h, layers, false);
}

export async function founderPlate(stage: number): Promise<Plate> {
  const img = await loadImage(`office/founder${stage}.webp`);
  return compose(`office/founder${stage}`, img.naturalWidth, img.naturalHeight, [], false);
}
