import { DirectionalLight, Group, HemisphereLight, PerspectiveCamera, Scene } from 'three';
import { Character, loadKit, type CharSpec } from './chars';
import { environment, paint } from './stage';

/** Head-and-shoulders studio shots of kit characters. */
let scene: Scene | null = null;
let camera: PerspectiveCamera;
const turntable = new Group();

function studio(): Scene {
  if (scene) return scene;
  scene = new Scene();
  scene.environment = environment();
  scene.environmentIntensity = 0.3;
  scene.add(new HemisphereLight('#fff6ea', '#8c7f9a', 0.55));
  const key = new DirectionalLight('#fff0dc', 1.7);
  key.position.set(-1.4, 1.6, 2.2);
  const rim = new DirectionalLight('#cfe0ff', 1.6);
  rim.position.set(1.8, 1.2, -1.6);
  scene.add(key, rim, turntable);
  camera = new PerspectiveCamera(22, 1, 0.1, 10);
  camera.position.set(0, 0.72, 1.62);
  camera.lookAt(0, 0.628, 0);
  return scene;
}

export async function shootPortrait(spec: CharSpec, size: number): Promise<string | null> {
  await loadKit();
  const s = studio();
  const c = new Character(spec, 'idle', 1);
  c.root.rotation.y = 0.3;
  c.update(0, false);
  turntable.add(c.root);
  const out = document.createElement('canvas');
  out.width = out.height = size;
  const ok = paint(s, camera, out);
  turntable.remove(c.root);
  c.dispose();
  return ok ? out.toDataURL('image/webp', 0.9) : null;
}
