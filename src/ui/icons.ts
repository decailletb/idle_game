import glyphs from '../assets/emoji/glyphs.json';

/**
 * UI icons and item art. All of them are glyphs of the "Emoji 3D" colour font
 * (art/build_emoji_font.py): Fluent 3D emoji plus the game's own Blender
 * renders. Text, not <img>: nothing to load or flicker when the 2 Hz refresh
 * rebuilds the markup.
 */

const ICONS = {
  map: '🗺️',
  projects: '💼',
  team: '👥',
  office: '🏢',
  upgrades: '⚙️',
  stats: '📊',
  coin: glyphs.coin,
  boost: '🚀',
  salary: '💵',
  'income-up': '📈',
  'income-down': '📉',
  clock: '⏰',
  energy: '⚡',
  check: '✅',
  star: '⭐',
  hire: '🤝',
  'fire-worker': '👋',
  train: '🎓',
  dice: '🎲',
  megaphone: '📣',
  pencil: '✏️',
  'floor-up': '🏗️',
  lock: '🔒',
  'sound-on': '🔊',
  'sound-off': '🔇',
  sparkles: '✨',
  speed: '⏩',
  'save-export': '📤',
  'save-import': '📥',
  trash: '🗑️',
  missions: '🎯',
  vscoin: '💎',
} as const;

export type IconName = keyof typeof ICONS;

const PROJECTS: Record<string, string> = {
  landing: '🎨',
  todo: '📝',
  api: '🔌',
  payments: '💳',
  ci: '🔄',
  search: '🔍',
  feed: '📱',
  autoscale: '☁️',
  recsys: '🤖',
  wallet: '👛',
  metaverse: '🥽',
  agi: '🧠',
};

const glyph = (char: string, size: number, cls: string): string =>
  `<span class="icon ${cls}" style="--s:${size}px" aria-hidden="true">${char}</span>`;

export const icon = (name: IconName, size = 20): string => glyph(ICONS[name], size, `icon-${name}`);

const item = (id: string, size: number): string =>
  glyph((glyphs as Record<string, string>)[id] ?? '📦', size, 'item-art');

/** Workstations: basic | standing | dual | corner. */
export const stationArt = (id: string, size = 44): string => item(id, size);
export const upgradeArt = (id: string, size = 44): string => item(id, size);
export const projectArt = (id: string, size = 44): string => glyph(PROJECTS[id] ?? '📦', size, 'item-art');
