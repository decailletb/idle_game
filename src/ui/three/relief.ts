import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  MathUtils,
  Mesh,
  NoColorSpace,
  PerspectiveCamera,
  ShaderMaterial,
  Vector2,
  type Texture,
} from 'three';
import type { CamSpec } from './geom';
import type { Plate } from './plate';

/** Extra border (in uv) stretched from the edge pixels, hidden at rest. */
const SKIRT = 0.07;

const geometries = new Map<string, BufferGeometry>();

function grid(nx: number, ny: number): BufferGeometry {
  const key = `${nx}x${ny}`;
  const hit = geometries.get(key);
  if (hit) return hit;
  const pos = new Float32Array((nx + 1) * (ny + 1) * 3);
  const idx = new Uint32Array(nx * ny * 6);
  let p = 0;
  let k = 0;
  for (let j = 0; j <= ny; j++)
    for (let i = 0; i <= nx; i++) {
      pos[p++] = -SKIRT + ((1 + 2 * SKIRT) * i) / nx;
      pos[p++] = -SKIRT + ((1 + 2 * SKIRT) * j) / ny;
      pos[p++] = 0;
      if (i < nx && j < ny) {
        const a = j * (nx + 1) + i;
        idx.set([a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1], k);
        k += 6;
      }
    }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(pos, 3));
  g.setIndex(new BufferAttribute(idx, 1));
  geometries.set(key, g);
  return g;
}

const VERT = /* glsl */ `
uniform sampler2D uDepth;
uniform vec2 uRange;
uniform vec2 uTan;
varying vec2 vUv;
varying vec3 vWorld;
void main() {
  vUv = clamp(position.xy, 0.0, 1.0);
  float d = uRange.x + texture2D(uDepth, vUv).r * (uRange.y - uRange.x);
  vec4 w = modelMatrix * vec4((position.xy * 2.0 - 1.0) * uTan * d, -d, 1.0);
  vWorld = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

const FRAG = /* glsl */ `
uniform sampler2D uColor;
uniform sampler2D uWater;
uniform float uTime;
uniform float uHasWater;
varying vec2 vUv;
varying vec3 vWorld;
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec4 c = texture2D(uColor, vUv);
  if (uHasWater > 0.5) {
    float m = smoothstep(0.35, 0.8, texture2D(uWater, vUv).r);
    if (m > 0.0) {
      vec2 p = vWorld.xz * vec2(1.6, 3.4);
      float n = noise(p + vec2(uTime * 0.5, uTime * 0.22)) * noise(p * 1.9 - vec2(uTime * 0.42, 0.0));
      float lum = dot(c.rgb, vec3(0.3, 0.59, 0.11));
      c.rgb += m * (smoothstep(0.42, 0.72, n) * 0.30 * (0.35 + lum) + (n - 0.25) * 0.05);
    }
  }
  gl_FragColor = vec4(c.rgb, 1.0);
}`;

function tex(source: HTMLCanvasElement, mip: boolean): CanvasTexture {
  const t = new CanvasTexture(source);
  t.colorSpace = NoColorSpace;
  t.minFilter = mip ? LinearMipmapLinearFilter : LinearFilter;
  t.magFilter = LinearFilter;
  t.generateMipmaps = mip;
  t.anisotropy = mip ? 4 : 1;
  return t;
}

/** The plate turned back into geometry: exact at rest, true parallax when the camera moves. */
export class Relief {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>;

  constructor(cam: CamSpec, aspect: number, range: [number, number], nx: number) {
    const t = Math.tan(MathUtils.degToRad(cam.fov / 2));
    const material = new ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: FRAG,
      uniforms: {
        uColor: { value: null },
        uDepth: { value: null },
        uWater: { value: null },
        uHasWater: { value: 0 },
        uTime: { value: 0 },
        uRange: { value: new Vector2(...range) },
        uTan: { value: new Vector2(t * aspect, t) },
      },
    });
    this.mesh = new Mesh(grid(nx, Math.round(nx / aspect)), material);
    const eye = new PerspectiveCamera();
    eye.position.set(...cam.pos);
    eye.lookAt(...cam.target);
    eye.updateMatrixWorld();
    this.mesh.matrixAutoUpdate = false;
    this.mesh.matrix.copy(eye.matrixWorld);
    this.mesh.matrixWorldNeedsUpdate = true;
    this.mesh.frustumCulled = false;
  }

  set(plate: Plate): void {
    this.clear();
    const u = this.mesh.material.uniforms;
    u.uColor.value = tex(plate.color, true);
    u.uDepth.value = tex(plate.depth, false);
    u.uWater.value = plate.water ? tex(plate.water, false) : null;
    u.uHasWater.value = plate.water ? 1 : 0;
  }

  time(t: number): void {
    this.mesh.material.uniforms.uTime.value = t;
  }

  private clear(): void {
    const u = this.mesh.material.uniforms;
    for (const k of ['uColor', 'uDepth', 'uWater']) (u[k].value as Texture | null)?.dispose();
  }

  dispose(): void {
    this.clear();
    this.mesh.material.dispose();
  }
}
