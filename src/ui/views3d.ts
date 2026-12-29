import type { PlayerLook, Specialization } from '../game/types';
import { CITY, cityCam, deskRect, OFFICE, project, rectStyle, siteRect, type Vec3 } from './three/geom';
import { assetUrl } from './three/assets';
import { hashSeed, personaLook, resolvePlayer } from './persona';
import { PLAYER_ACCESSORIES, TIER_ACCESSORY } from './portraits';
import { sceneHtml } from './scene3d';
import type { CharSpec } from './three/chars';
import type { Occupant } from './three/scenes';
import type { SiteState } from './three/plate';

/**
 * Game state -> 3D scenes. Pure string building (like the rest of the UI):
 * each function returns the scene element plus its HTML overlay, laid out
 * with the camera the picture was rendered with.
 */

const esc = (s: string): string =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const at = (p: Vec3): string => `data-at="${p.map((n) => +n.toFixed(2)).join()}"`;

// ---------------------------------------------------------------------------
// City
// ---------------------------------------------------------------------------

export interface SiteView {
  id: string;
  status: 'free' | 'works' | 'owned' | 'active';
  /** Company name when owned, site name otherwise. */
  label: string;
}

/** Height of the name tag above the lot. */
const TAG_Y: Record<string, number> = {
  garage: 2.4, loft: 4.3, paloalto: 3.6, campus: 2.9, seattle: 6.4, nyc: 10.6, tower: 13.4, orbital: 7,
};

export function cityView(themeId: string, countryId: string, sites: SiteView[], label: string): string {
  const cam = cityCam(themeId);
  const flat = themeId === 'satellite';
  const states: Record<string, SiteState> = {};
  for (const s of sites) states[s.id] = s.status === 'free' ? 'free' : s.status === 'works' ? 'works' : 'built';
  // nearer lots last, so they win overlapping taps
  const ordered = [...sites].sort((a, b) => CITY.slots[a.id][1] - CITY.slots[b.id][1]);
  const hits = ordered
    .map(
      (s) => `<button class="site-hit" data-action="site:${s.id}" aria-label="${esc(s.label)}"
        style="${rectStyle(siteRect(themeId, s.id, s.status === 'owned' || s.status === 'active'))}"></button>`,
    )
    .join('');
  const tags = ordered
    .map((s) => {
      const [x, z] = CITY.slots[s.id];
      const done = s.status === 'owned' || s.status === 'active';
      const p: Vec3 = [x, flat ? 0 : done ? TAG_Y[s.id] : 2.6, flat ? z + 2.6 : z];
      const [l, t] = project(cam, CITY.aspect, p);
      const mark = { free: '＋', works: '🏗️', owned: '🏢', active: '⭐' }[s.status];
      return `<span class="site-tag site-${s.status}" ${at(p)}
        style="left:${Math.min(86, Math.max(14, l)).toFixed(2)}%;top:${Math.max(4, t).toFixed(2)}%"><i>${mark}</i><b>${esc(s.label)}</b></span>`;
    })
    .join('');
  return sceneHtml(
    'city',
    'scene-city scene-lean',
    { kind: 'city', country: countryId, theme: themeId, sites: states },
    label,
    hits + tags,
  );
}

// ---------------------------------------------------------------------------
// Offices
// ---------------------------------------------------------------------------

export interface FloorWorker {
  id: number;
  name: string;
  specialization: Specialization;
  tierId: string;
}

export interface FloorDesk {
  defId: string;
  title: string;
  mult: number;
  worker: FloorWorker | null;
}

const OUTFITS = new Set(['mid', 'senior', 'architect', 'principal']);

export function workerSpec(seed: string, specialization: Specialization, tierId: string): CharSpec {
  return {
    look: personaLook(seed, specialization, tierId),
    accessory: TIER_ACCESSORY[tierId] ?? 'none',
    outfit: OUTFITS.has(tierId) ? tierId : null,
  };
}

export function playerSpec(look: PlayerLook): CharSpec {
  const r = resolvePlayer(look);
  return { look: r.look, accessory: PLAYER_ACCESSORIES[r.accessoryIdx] ?? 'none', outfit: null };
}

export interface FloorText {
  empty: string;
  free: string;
  freeTitle: string;
}

export function floorView(opts: {
  floor: number;
  theme: string;
  desks: (FloorDesk | null)[];
  /** Bought upgrades on the ground floor, null on the others. */
  perks: string[] | null;
  label: string;
  text: FloorText;
  zoom: boolean;
  extra?: string;
}): string {
  const { desks, text } = opts;
  const people: Occupant[] = [];
  const tiles = desks
    .map((d, i) => {
      const [x, z] = OFFICE.slots[i];
      // back row: tag over the head (the front row stands in the way below)
      const foot: Vec3 = i < 2 && d ? [x, d.defId === 'standing' ? 2.12 : 1.86, z] : [x, 0.02, z + 0.72];
      const [l, t] = project(OFFICE.cam, OFFICE.aspect, foot);
      const rect = deskRect(i);
      const style = rectStyle(rect);
      const tag = (inner: string): string =>
        `<span class="desk-tag" ${at(foot)} style="left:${((l - rect.left) / rect.width) * 100}%;top:${((t - rect.top) / rect.height) * 100}%">${inner}</span>`;
      if (!d)
        return `<div class="desk-spot free" style="${style}" title="${esc(text.freeTitle)}">
          ${tag(`<span class="free-slot">＋</span>${text.free}`).replace('desk-tag', 'desk-tag free-tag')}</div>`;
      const mult = `<span class="desk-info">×${d.mult}</span>`;
      if (!d.worker)
        return `<div class="desk-spot empty" style="${style}" title="${esc(d.title)}">
          ${tag(`<span class="desk-name muted">${text.empty}</span>${mult}`)}</div>`;
      const w = d.worker;
      const seed = `w:${w.id}:${w.name}`;
      people.push({
        ...workerSpec(seed, w.specialization, w.tierId),
        id: w.id,
        slot: i,
        pose: d.defId === 'standing' ? 'stand' : 'sit',
        seed: hashSeed(seed) % 9973,
      });
      return `<button class="desk-spot occupied" style="${style}" data-action="poke:${w.id}" title="${esc(d.title)}">
          ${tag(`<span class="desk-name">${esc(w.name.split(' ')[0])}</span>${mult}`)}</button>`;
    })
    .join('');
  return sceneHtml(
    `floor${opts.floor}`,
    `scene-floor${opts.zoom ? ' scene-lean' : ''}`,
    { kind: 'floor', theme: opts.theme, desks: desks.map((d) => d?.defId ?? null), perks: opts.perks, people },
    opts.label,
    tiles + (opts.extra ?? ''),
  );
}

export function founderView(look: PlayerLook, stage: number, label: string): string {
  return sceneHtml('founder', 'scene-founder scene-lean', { kind: 'founder', stage, person: playerSpec(look) }, label);
}

/** Static path-traced strips of the building. */
const strip = (name: string): string => assetUrl(`office/${name}.webp`);
export const roofStrip = (night: boolean): string => strip(night ? 'roof-night' : 'roof-day');
export const lobbyStrip = (theme: string): string => strip(`lobby-${theme}`);
export const staffStrip = (theme: string): string => strip(`staff-${theme}`);
export const worksStrip = (): string => strip('construction');
export const roomPicture = (theme: string): string => strip(theme);

