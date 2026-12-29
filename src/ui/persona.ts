import type { Specialization } from '../game/types';

/**
 * Deterministic looks: every worker's face (skin, hair, eyes, beard, ...) is
 * derived from a seed, so the same person always looks the same. The 3D
 * character kit (three/chars.ts) assembles the result.
 *
 * Trait bit-map (all derived from the single 32-bit `hashSeed(seed)` value,
 * each trait reading a different shift so traits vary independently). All
 * shifts use `>>>` (unsigned) rather than `>>` — `h` can exceed 2^31, and a
 * signed shift would go negative for roughly half of all seeds:
 *   h         % SKIN.length        -> skin tone
 *   h >>> 1   % 4                  -> rare-eye roll (0 => one of the new eye styles)
 *   h >>> 2   % 110                -> seated head-bob phase (hundredths of a second)
 *   h >>> 3   % HAIR.length        -> hair color
 *   h >>> 4   % 2                  -> which new eye style (closed-content / wink)
 *   h >>> 5   % 2                  -> senior-tier grey-hair bias roll
 *   h >>> 6   % 4                  -> rare-mouth roll (0 => one of the new mouth styles)
 *   h >>> 7   % HAIRSTYLE_COUNT    -> hairstyle (8 styles)
 *   h >>> 8   % 2                  -> which new mouth style (tongue-smile / smirk)
 *   h >>> 9   % GREY_HAIR.length   -> which grey shade, when biased
 *   h >>> 10  % 68                 -> typing-arms phase (hundredths of a second)
 *   h >>> 11  % 3                  -> base eye style (dots / happy arcs / wide)
 *   h >>> 12  % 8                  -> desk micro-prop (mug/stickies/plant/duck, 4..7 = none)
 *   h >>> 13  % 40                 -> blink animation phase (tenths of a second)
 *   h >>> 14  % 3                  -> eyebrow style
 *   h >>> 15  % 34                 -> seated idle-bob phase (tenths of a second)
 *   h >>> 16  % pool               -> raster portrait slot (see portraits.ts)
 *   h >>> 17  % 4                  -> base mouth style
 *   h >>> 18  % 26                 -> standing-sway phase (tenths of a second)
 *   h >>> 20  % 4                  -> facial hair (none/moustache/beard/goatee)
 *   h >>> 21  % 23                 -> screen-glow phase (tenths of a second)
 *   h >>> 23  % 3                  -> cheek blemish (none/freckles/blush)
 *   h >>> 24  % 50                 -> founder drone-float phase (player hash, tenths)
 *   h >>> 26  % 2                  -> whether a shirt detail is present (~50%)
 *   h >>> 27  % 28                 -> founder core-pulse phase (player hash, tenths)
 *   h >>> 28  % 5                  -> which shirt detail (collar/tie/zip/pocket/hoodie)
 *
 * NOTE for future edits: never change an existing shift/modulo pair — that
 * would reshuffle every already-hired worker's face. Add NEW shifts instead
 * (like the >>>1/4/6/8/12/13 rows above did).
 */

const SKIN = [
  '#f9d5b3',
  '#eebc95',
  '#d19a6b',
  '#a9714b',
  '#8a5a3b',
  '#f7c8c0',
  '#c68642',
  '#7a4a2b',
  '#ffe0bd',
];
const HAIR = [
  '#2b2b2b',
  '#5b3a1e',
  '#a9741f',
  '#d9c087',
  '#b8442c',
  '#6b7280',
  '#7c3aed',
  '#0ea5e9',
  '#111827',
  '#e2b04a',
  '#be185d',
];
/** Extra grey/white shades used to flavor senior-tier hires. */
const GREY_HAIR = ['#9ca3af', '#c7ccd4', '#e5e7eb'];

const SHIRT: Record<Specialization, string> = {
  Frontend: '#ec4899',
  Backend: '#3b82f6',
  DevOps: '#10b981',
  'Data Science': '#f59e0b',
};

const HAIRSTYLE_COUNT = 8;
/** Total eye styles (0..2 base + 3 closed-content + 4 wink). */
const EYE_STYLE_COUNT = 5;
/** Total mouth styles (0..3 base + 4 tongue-smile + 5 smirk). */
const MOUTH_STYLE_COUNT = 6;

const SENIOR_TIERS = new Set(['senior', 'architect', 'principal']);

/** Small deterministic hash for seeding looks. */
export function hashSeed(seed: string): number {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) {
    h ^= seed.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/**
 * Which raster portrait file (0-based) a worker maps to, out of a pool of
 * `poolSize` interchangeable portraits. Rides its own hash shift (>>> 16)
 * so existing face traits keep their derivation — same worker, same
 * portrait, forever (see docs/portraits.md).
 */
export function portraitSlot(seed: string, poolSize: number): number {
  return (hashSeed(seed) >>> 16) % poolSize;
}

export interface PersonaLook {
  skin: string;
  hair: string;
  shirt: string;
  hairstyle: number; // 0..7
  eyeStyle: number; // 0..4 (3+ are the rare new styles)
  eyebrowStyle: number; // 0..2
  mouthStyle: number; // 0..5 (4+ are the rare new styles)
  facialHair: number; // 0..3 (0 = none)
  blemish: number; // 0..2 (0 = none, 1 = freckles, 2 = blush)
  shirtDetail: number; // 0..5 (0 = none, else pattern kind)
  deskProp: number; // 0 = none, 1 mug, 2 stickies, 3 plant, 4 duck
  blinkDelay: number; // seconds (0..3.9), staggers the CSS blink loop
}

/**
 * Derive a deterministic look from a seed. `tierId` is optional (backward
 * compatible) — when supplied, senior/architect/principal hires get a
 * chance at grey/white hair for a bit of seniority flavor.
 */
export function personaLook(
  seed: string,
  specialization: Specialization,
  tierId?: string,
): PersonaLook {
  const h = hashSeed(seed);

  // NOTE: use `>>>` (unsigned shift), not `>>` — `h` can exceed 2^31, and a
  // plain `>>` re-applies ToInt32 on every call, silently going negative
  // (and producing a negative, out-of-range array index) for about half of
  // all seeds.
  let hair = HAIR[(h >>> 3) % HAIR.length];
  if (tierId && SENIOR_TIERS.has(tierId) && (h >>> 5) % 2 === 0) {
    hair = GREY_HAIR[(h >>> 9) % GREY_HAIR.length];
  }

  const hasShirtDetail = (h >>> 26) % 2 === 0;

  // New-generation face traits ride on NEW shifts so pre-existing traits
  // keep their derivation: 1 in 4 workers rolls an extended eye style, and
  // (independently) 1 in 4 rolls an extended mouth style.
  let eyeStyle = (h >>> 11) % 3;
  if ((h >>> 1) % 4 === 0) eyeStyle = 3 + ((h >>> 4) % 2);
  let mouthStyle = (h >>> 17) % 4;
  if ((h >>> 6) % 4 === 0) mouthStyle = 4 + ((h >>> 8) % 2);

  // Desk micro-prop: half of all workers personalize their desk (values
  // 4..7 mean "tidy desk, nothing extra").
  const propRoll = (h >>> 12) % 8;

  return {
    skin: SKIN[h % SKIN.length],
    hair,
    shirt: SHIRT[specialization],
    hairstyle: (h >>> 7) % HAIRSTYLE_COUNT,
    eyeStyle,
    eyebrowStyle: (h >>> 14) % 3,
    mouthStyle,
    facialHair: (h >>> 20) % 4,
    blemish: (h >>> 23) % 3,
    shirtDetail: hasShirtDetail ? 1 + ((h >>> 28) % 5) : 0,
    deskProp: propRoll < 4 ? propRoll + 1 : 0,
    blinkDelay: ((h >>> 13) % 40) / 10,
  };
}

/** Explicit appearance — chosen by the player, not hash-derived. */
export interface PlayerLookInput {
  skin: number;
  hair: number;
  hairstyle: number;
  eyeStyle: number;
  mouthStyle: number;
  facialHair: number;
  outfit: number;
  accessory: number;
}

/** Outfit color palette for the player (8 distinct colors). */
export const OUTFIT_COLORS: string[] = [
  '#ec4899', // pink
  '#3b82f6', // blue
  '#10b981', // emerald
  '#f59e0b', // amber
  '#8b5cf6', // violet
  '#ef4444', // red
  '#14b8a6', // teal
  '#1f2937', // charcoal
];

/** Number of player accessory options (index 0 = none). */
export const PLAYER_ACCESSORY_COUNT = 8;

/** Safe modulo into [0, m): tolerates negative, fractional, non-finite. */
function safeIndex(n: number, m: number): number {
  if (!Number.isFinite(n)) return 0;
  const t = Math.trunc(n) % m;
  return t < 0 ? t + m : t;
}


/** Resolve raw player-chosen indexes into a concrete PersonaLook (all
 * indexes wrapped safely into range) + the resolved accessory index.
 * Exported so the portrait layer can paint the same resolved look. */
export function resolvePlayer(input: PlayerLookInput): {
  look: PersonaLook;
  accessoryIdx: number;
  key: string;
} {
  const skin = safeIndex(input.skin, SKIN.length);
  const hair = safeIndex(input.hair, HAIR.length);
  const hairstyle = safeIndex(input.hairstyle, HAIRSTYLE_COUNT);
  const eyeStyle = safeIndex(input.eyeStyle, EYE_STYLE_COUNT);
  const mouthStyle = safeIndex(input.mouthStyle, MOUTH_STYLE_COUNT);
  const facialHair = safeIndex(input.facialHair, 4);
  const outfit = safeIndex(input.outfit, OUTFIT_COLORS.length);
  const accessoryIdx = safeIndex(input.accessory, PLAYER_ACCESSORY_COUNT);
  return {
    look: {
      skin: SKIN[skin],
      hair: HAIR[hair],
      shirt: OUTFIT_COLORS[outfit],
      hairstyle,
      eyeStyle,
      eyebrowStyle: 0,
      mouthStyle,
      facialHair,
      blemish: 0,
      shirtDetail: 0,
      deskProp: 0,
      blinkDelay: ((skin * 7 + hair * 5 + hairstyle * 3 + eyeStyle) % 40) / 10,
    },
    accessoryIdx,
    key: `${skin}.${hair}.${hairstyle}.${eyeStyle}.${mouthStyle}.${facialHair}.${outfit}.${accessoryIdx}`,
  };
}
