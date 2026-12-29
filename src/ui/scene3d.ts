import type { PlateScene, SceneState } from './three/scenes';

/**
 * <isv-scene key="…" state="{…}"> — a live 3D picture inside string-rendered
 * HTML. The UI rebuilds its markup twice a second; scenes are kept by key and
 * simply re-adopt their canvas, so nothing flickers or restarts. three.js is
 * a lazy chunk; until it is in (or without WebGL) the flat plate shows.
 */

interface Entry {
  scene: PlateScene;
  host: HTMLElement | null;
  seen: boolean;
  usedAt: number;
}

const entries = new Map<string, Entry>();
const KEEP = 10;
let lib: Promise<typeof import('./three/scenes')> | null = null;
let raf = 0;
let last = 0;
let io: IntersectionObserver | null = null;
let turn = 0;

const reduced = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;
const animated = (): boolean =>
  !document.body.classList.contains('anim-off') && !document.body.classList.contains('scene-paused') && !reduced?.matches;

const attr = (s: string): string => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

/** Markup of a scene; `overlay` is ordinary HTML positioned in % over it. */
export function sceneHtml(key: string, cls: string, state: SceneState, label: string, overlay = ''): string {
  return `<isv-scene class="scene ${cls}" key="${attr(key)}" state="${attr(JSON.stringify(state))}" role="group" aria-label="${attr(label)}">${overlay}</isv-scene>`;
}

/** Poked characters wave back. */
export function greet(id: string | number): void {
  for (const e of entries.values()) if (e.host?.isConnected) e.scene.greet(String(id), performance.now() / 1000);
}

function loop(now: number): void {
  raf = requestAnimationFrame(loop);
  const live = [...entries.values()].filter((e) => e.host?.isConnected && e.seen);
  if (!live.length) return;
  const dt = Math.min(0.1, (now - last) / 1000);
  // 30 fps is plenty for these scenes and halves the battery cost; several
  // visible floors take turns.
  if (now - last < 1000 / 31) return;
  last = now;
  const anim = animated();
  const t = now / 1000;
  const dragging = live.find((e) => drag?.scene === e.scene || Math.abs(e.scene.lean.tx - e.scene.lean.x) > 0.001);
  if (dragging) {
    dragging.scene.frame(t, dt, anim);
    follow(dragging);
    return;
  }
  const batch = live.length > 2 ? 2 : live.length;
  for (let i = 0; i < batch; i++) {
    const e = live[turn++ % live.length];
    e.scene.frame(t, dt * Math.max(1, live.length / batch), anim);
    follow(e);
  }
}

/** Keep the HTML overlay glued to the scene while the camera leans. */
function follow(e: Entry): void {
  const moved = Math.abs(e.scene.lean.x) + Math.abs(e.scene.lean.y) > 0.0005;
  if (!moved && !e.host?.dataset.lean) return;
  for (const el of e.host?.querySelectorAll<HTMLElement>('[data-at]') ?? []) {
    const p = el.dataset.at!.split(',').map(Number) as [number, number, number];
    const [x, y] = e.scene.locate(p);
    const [x0, y0] = e.scene.rest(p);
    el.style.translate = moved
      ? `${(((x - x0) * e.host!.clientWidth) / 100).toFixed(1)}px ${(((y - y0) * e.host!.clientHeight) / 100).toFixed(1)}px`
      : '';
  }
  if (moved) e.host!.dataset.lean = '1';
  else delete e.host!.dataset.lean;
}

let drag: { scene: PlateScene; id: number; x: number; y: number; moved: boolean } | null = null;
let swallowClick = false;

function installGestures(): void {
  document.addEventListener('pointerdown', (ev) => {
    const host = (ev.target as Element | null)?.closest?.('isv-scene');
    const e = host && entries.get(host.getAttribute('key') ?? '');
    swallowClick = false;
    if (e && e.scene.maxLean > 0) drag = { scene: e.scene, id: ev.pointerId, x: ev.clientX, y: ev.clientY, moved: false };
  });
  document.addEventListener('pointermove', (ev) => {
    if (!drag || ev.pointerId !== drag.id) return;
    const dx = ev.clientX - drag.x;
    const dy = ev.clientY - drag.y;
    if (!drag.moved && Math.abs(dx) < 8) return;
    drag.moved = true;
    const m = drag.scene.maxLean;
    drag.scene.lean.tx = m * Math.tanh((-dx / 160) * 1.2);
    drag.scene.lean.ty = m * 0.5 * Math.tanh((-dy / 200) * 1.2);
  });
  const end = (ev: PointerEvent): void => {
    if (!drag || ev.pointerId !== drag.id) return;
    drag.scene.lean.tx = drag.scene.lean.ty = 0;
    swallowClick = drag.moved && ev.type === 'pointerup';
    drag = null;
  };
  document.addEventListener('pointerup', end);
  document.addEventListener('pointercancel', end);
  // a look-around is not a tap
  document.addEventListener(
    'click',
    (ev) => {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopPropagation();
      ev.preventDefault();
    },
    true,
  );
}

function prune(): void {
  if (entries.size <= KEEP) return;
  const idle = [...entries].filter(([, e]) => !e.host?.isConnected).sort((a, b) => a[1].usedAt - b[1].usedAt);
  for (const [k, e] of idle.slice(0, entries.size - KEEP)) {
    e.scene.dispose();
    entries.delete(k);
  }
}

export function installScenes(): void {
  if (typeof customElements === 'undefined' || customElements.get('isv-scene')) return;
  io = new IntersectionObserver((list) => {
    for (const it of list)
      for (const e of entries.values())
        if (e.host === it.target) {
          e.seen = it.isIntersecting;
          e.scene.dirty = true;
        }
  });
  installGestures();
  customElements.define(
    'isv-scene',
    class extends HTMLElement {
      static observedAttributes = ['state'];

      connectedCallback(): void {
        void this.adopt();
      }

      disconnectedCallback(): void {
        io?.unobserve(this);
        const e = entries.get(this.getAttribute('key') ?? '');
        if (e?.host === this) {
          e.host = null;
          e.usedAt = performance.now();
        }
      }

      attributeChangedCallback(): void {
        if (this.isConnected) void this.adopt();
      }

      private async adopt(): Promise<void> {
        const key = this.getAttribute('key') ?? '';
        let e = entries.get(key);
        if (!e) {
          lib ??= import('./three/scenes').catch((err: unknown) => {
            lib = null;
            throw err;
          });
          const mod = await lib.catch(() => null);
          if (!mod || !this.isConnected) return;
          e = entries.get(key);
          if (!e) {
            e = {
              scene: new mod.PlateScene(this.classList.contains('scene-lean') ? 0.058 : 0),
              host: null,
              seen: true,
              usedAt: 0,
            };
            entries.set(key, e);
          }
        }
        const { scene } = e;
        e.host = this;
        if (scene.canvas.parentElement !== this) this.prepend(scene.canvas);
        io?.observe(this);
        prune();
        if (!raf) raf = requestAnimationFrame(loop);
        const mark = (): void => {
          this.classList.toggle('scene-ready', scene.ready);
        };
        scene.onReady = mark;
        scene.resize(this.clientWidth || 360, Math.min(3, devicePixelRatio || 1));
        await scene.set(JSON.parse(this.getAttribute('state') ?? '{}') as SceneState);
        mark();
      }
    },
  );
}
