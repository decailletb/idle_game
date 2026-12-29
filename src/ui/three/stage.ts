import {
  NeutralToneMapping,
  PMREMGenerator,
  Scene,
  SRGBColorSpace,
  WebGLRenderer,
  type Camera,
  type Texture,
} from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

/**
 * One WebGL context for the whole game. Each on-screen scene owns a plain 2D
 * canvas; the shared renderer draws it off-screen and copies the pixels.
 */
let renderer: WebGLRenderer | null = null;
let env: Texture | null = null;
let failed = false;

export function getRenderer(): WebGLRenderer | null {
  if (renderer || failed) return renderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  } catch {
    failed = true;
    return null;
  }
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = 1;
  renderer.setPixelRatio(1);
  renderer.setClearColor(0, 0);
  renderer.autoClear = false;
  return renderer;
}

export function environment(): Texture | null {
  const r = getRenderer();
  if (!r) return null;
  if (!env) {
    const pm = new PMREMGenerator(r);
    env = pm.fromScene(new RoomEnvironment(), 0.03).texture;
    pm.dispose();
  }
  return env;
}

let bw = 0;
let bh = 0;

/** Render `scene` and copy it to the 2D canvas `out` (whole surface). */
export function paint(scene: Scene, camera: Camera, out: HTMLCanvasElement): boolean {
  const r = getRenderer();
  if (!r || r.getContext().isContextLost()) return false;
  const { width: w, height: h } = out;
  if (!w || !h) return false;
  if (w > bw || h > bh) {
    bw = Math.max(bw, w);
    bh = Math.max(bh, h);
    r.setSize(bw, bh, false);
  }
  r.setViewport(0, 0, w, h);
  r.setScissor(0, 0, w, h);
  r.setScissorTest(true);
  r.clear();
  r.render(scene, camera);
  const g = out.getContext('2d')!;
  g.clearRect(0, 0, w, h);
  g.drawImage(r.domElement, 0, bh - h, w, h, 0, 0, w, h);
  return true;
}
