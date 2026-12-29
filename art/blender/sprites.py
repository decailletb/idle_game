"""Moving things of the city view, lit like the plates.

  sprites.py traffic <daylight|dusk|satellite>   atlas: rows = vehicles/boats, columns = headings +x, away, -x, towards
  sprites.py cloud                               two volumetric clouds
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real, city
from kit import *
import sites as S
from city_parts import boat
from PIL import Image
import numpy as np

SCR = os.environ.get('ISV_TMP', '/tmp')
OUT = os.path.join(ROOT, 'src/assets/city')
T, UNITS = 128, 3.4
KINDS = [('#c9ccd0', 'car'), ('#17181b', 'car'), ('#8c2f2a', 'car'), ('#22384f', 'car'), ('#d9a21f', 'taxi'), ('#e9e9e6', 'car'), ('#2f6fa8', 'bus'), ('#c8452f', 'truck')]


def shot(path, w, h, units, pitch, samples):
    s = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale = 'ORTHO', units
    o = bpy.data.objects.new('c', cam)
    p = R(pitch)
    o.location = (0, -math.cos(p) * 40, math.sin(p) * 40)
    o.rotation_euler = (math.pi / 2 - p, 0, 0)
    s.collection.objects.link(o)
    s.camera = o
    kit.render(path, w, h, samples, True, .75 if real.DUSK else .35)


def traffic(theme):
    reset()
    real.REAL, real.DUSK = True, theme == 'dusk'
    rows = len(KINDS) + 2
    # one big sheet: spread the vehicles so that the ortho camera sees a regular grid
    pitch = city.CAMS[theme]['pitch']
    k = 1 / math.sin(R(pitch))
    for r_ in range(rows):
        for c_ in range(4):
            x, y = (c_ - 1.5) * UNITS, ((rows - 1) / 2 - r_) * UNITS * k
            with at(x, y, 0, c_ * 90):
                if r_ < len(KINDS):
                    S.vehicle(*KINDS[r_])
                else:
                    boat('#f4f4f2', ('sail', 'steam')[r_ - len(KINDS)])
    take('cars')
    me = bpy.data.meshes.new('f')
    me.from_pydata([(-60, -99, 0), (60, -99, 0), (60, 99, 0), (-60, 99, 0)], [], [(0, 1, 2, 3)])
    f = bpy.data.objects.new('f', me)
    bpy.context.scene.collection.objects.link(f)
    f.is_shadow_catcher = True
    city.light('us', theme)
    p = f'{SCR}/traffic-{theme}.png'
    shot(p, T * 4, T * rows, UNITS * rows, pitch, 48)
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im).copy()
    q = np.minimum(np.arange(T), np.arange(T)[::-1]).astype('float32')
    f = np.clip(q / 14, 0, 1)
    a[..., 3] = (a[..., 3] * np.tile(np.minimum.outer(f, f), (rows, 4))).astype('uint8')      # no bleeding between tiles
    Image.fromarray(a).save(f'{OUT}/traffic-{theme}.webp', quality=86, method=6)


def cloud():
    for v in range(2):
        reset()
        real.REAL, real.DUSK = True, False
        rnd = random.Random(v + 3)
        bs = [(0, 0, 0, 1.5), (-1.7, .1, -.25, 1.05), (1.7, -.1, -.2, 1.15), (.7, .2, .75, 1.05), (-.8, -.1, .55, .95), (2.8, 0, -.5, .7), (-2.75, 0, -.55, .65)]
        mb = bpy.data.metaballs.new('m')
        mb.resolution = .12
        for x, y, z, r_ in bs:
            for _ in range(3):
                e = mb.elements.new()
                e.co = (x + rnd.uniform(-.5, .5) * r_, y + rnd.uniform(-.4, .4), z + rnd.uniform(-.2, .3) * r_)
                e.radius = r_ * rnd.uniform(.8, 1.15)
        o = bpy.data.objects.new('m', mb)
        bpy.context.scene.collection.objects.link(o)
        m = bpy.data.materials.new('cloud')
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.clear()
        out, vol, tc, n1, mr = (N.new('ShaderNode' + q) for q in ('OutputMaterial', 'VolumePrincipled', 'TexCoord', 'TexNoise', 'MapRange'))
        n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value, n1.inputs['Roughness'].default_value = 1.35, 8, .62
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .44, .62
        mr.inputs['To Max'].default_value = 3.2
        L.new(tc.outputs['Object'], n1.inputs['Vector'])
        L.new(n1.outputs[0], mr.inputs[0])
        L.new(mr.outputs[0], vol.inputs['Density'])
        vol.inputs['Color'].default_value = (.98, .98, 1, 1)
        L.new(vol.outputs[0], out.inputs['Volume'])
        mb.materials.append(m)
        real.sky('kloofendal_48d_partly_cloudy_puresky', .8, 200)
        l = bpy.data.lights.new('s', 'SUN')
        l.energy, l.angle = 9, .02
        so = bpy.data.objects.new('s', l)
        so.rotation_euler = (R(40), 0, R(-42))
        bpy.context.scene.collection.objects.link(so)
        bpy.context.scene.cycles.volume_bounces = 6
        p = f'{SCR}/cloud{v}.png'
        shot(p, 384, 224, 9.2, 40, 96)
        Image.open(p).save(f'{OUT}/cloud{v}.webp', quality=84, method=6)


if __name__ == '__main__':
    traffic(sys.argv[2]) if sys.argv[1] == 'traffic' else cloud()
