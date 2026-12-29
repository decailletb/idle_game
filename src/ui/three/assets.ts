/** URLs and crop tables of the pre-rendered plates (see art/blender/). */

const URLS = import.meta.glob('../../assets/{city,office,chars}/*.{webp,glb}', {
  eager: true,
  query: '?url',
  import: 'default',
}) as Record<string, string>;

const METAS = import.meta.glob(['../../assets/{city,office}/*.json', '!**/layout.json'], {
  eager: true,
  import: 'default',
}) as Record<string, unknown>;

/** [sheetX, sheetY, w, h, plateX, plateY] in plate pixels. */
export type Crop = [number, number, number, number, number, number];

export interface CityMeta {
  w: number;
  h: number;
  sites: Record<string, { built: Crop; works: Crop }>;
}

export interface RoomMeta {
  w: number;
  h: number;
  desks: Record<string, Crop>;
  perks: Record<string, Crop>;
}

export const assetUrl = (path: string): string => URLS[`../../assets/${path}`] ?? '';
export const assetMeta = <T>(path: string): T | null =>
  (METAS[`../../assets/${path}.json`] as T | undefined) ?? null;

const images = new Map<string, Promise<HTMLImageElement>>();
const LIMIT = 14; // decoded plates are ~5 MB each

/** Decoded image, shared and lightly cached. */
export function loadImage(path: string): Promise<HTMLImageElement> {
  const hit = images.get(path);
  if (hit) return hit;
  const p = new Promise<HTMLImageElement>((resolve, reject) => {
    const url = assetUrl(path);
    if (!url) {
      reject(new Error(`missing asset ${path}`));
      return;
    }
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => resolve(img);
    img.onerror = () => {
      images.delete(path); // offline now, maybe not later
      reject(new Error(`cannot load ${path}`));
    };
    img.src = url;
  });
  images.set(path, p);
  if (images.size > LIMIT) images.delete(images.keys().next().value!);
  return p;
}
