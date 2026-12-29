"""Photoreal country dioramas.

  city.py plates <cc> <theme> <outdir> [scale samples]   Cycles plate + per-site crops
  city.py proxy  <cc>                                     light GLB the plate is projected on
  city.py sites                                           GLB with the 8 HQs + empty lot + works

The game (src/ui/three/city.ts) projects the plate back onto the proxy from the
very same camera, so the view keeps true parallax with path-traced lighting.
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real
from landmarks import *
import sites as S
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from mathutils import noise as mn
import numpy as np

SCR = os.environ.get('ISV_TMP', '/tmp')
OUT = os.path.join(ROOT, 'src/assets/city')
X0, X1, Y0, Y1 = -15.5, 15.5, -18.8, 24.6                    # built-up area
GX0, GX1, GY0, GY1 = -40.0, 40.0, -30.0, 84.0                # terrain
SLOTS = dict(garage=(-7.2, -14.2), loft=(7.2, -14.2), paloalto=(-7.2, -5.9), campus=(7.2, -5.9),
             seattle=(-7.2, 5.0), nyc=(7.2, 5.0), tower=(-7.2, 13.0), orbital=(7.2, 13.0))
STREETS = (-10.05, 9.0)
PXU = 34
TW, TH = int((GX1 - GX0) * PXU), int((GY1 - GY0) * PXU)
ASPECT, PW = .74, 960
DEPTH = (50.0, 180.0)
CAMS = {'daylight': dict(pitch=36.5, dist=88, fov=25.5, tgt=(0, 3.4, 1.2)),
        'dusk': dict(pitch=36.5, dist=88, fov=25.5, tgt=(0, 3.4, 1.2)),
        'satellite': dict(pitch=80, dist=96, fov=25.5, tgt=(0, 1.0, 0))}


def ave(y):
    return .55 * math.sin(y * .24)


def river(y0=-.75, w=1.75, amp=.45, k=.35, wl=0, wr=0):
    xs = [GX0 - 2 + (GX1 - GX0 + 4) * i / 120 for i in range(121)]
    ww = lambda x: w + wl * min(1.6, max(0, (-x - 11.4) / 6)) ** 1.2 + wr * min(1.6, max(0, (x - 11.4) / 6)) ** 1.2
    mid = lambda x: y0 + amp * math.sin(x * k) + .02 * max(0, abs(x) - 16) ** 1.5
    return [(x, mid(x) - ww(x)) for x in xs] + [(x, mid(x) + ww(x)) for x in xs][::-1]


def coast(side, x=12.6, amp=.55, top=90):
    ys = [-34 + (top + 34) * i / 120 for i in range(121)]
    c = [(side * (x + amp * math.sin(y * .55) + .3 * math.sin(y * 1.3) + .05 * max(0, y - 24)), y) for y in ys]
    return c + [(side * 60, top), (side * 60, -34)]


def blob(cx, cy, rx, ry, seed=1, n=48):
    return [(cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)) for a, k in
            ((2 * math.pi * i / n, 1 + .08 * math.sin(6 * math.pi * i / n + seed) + .05 * math.sin(10 * math.pi * i / n + seed * 2)) for i in range(n))]


BAY = [(-60, 17.4), (-20, 17.3), (-8, 17.0), (4, 17.5), (20, 17.2), (60, 16.5), (60, 27), (24, 26.4), (14, 24.4), (4, 25.6), (-8, 24.2), (-20, 26), (-60, 27)]
# relief: hills (amplitude beyond the city), peaks (x, y, height, radius)
SPEC = {
    'us': dict(grass=('#7c7f45', '#6c7a3c'), forest=.35, water=[river(wr=5), BAY], hills=5.5, dry=.55,
               peaks=[(-16, 36, 6, 13), (6, 38, 7, 14), (25, 34, 6, 12)], snow=99, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'ch': dict(grass=('#6d8a45', '#5b7838'), forest=.8, water=[river(wl=6), blob(-7.8, 20.0, 5.8, 2.2, 2)], hills=6, dry=.05,
               peaks=[(7.5, 37, 17, 12), (-6, 43, 12, 12), (22, 42, 13, 13), (-21, 38, 12, 13), (14, 53, 15, 16), (-10, 58, 16, 18), (33, 50, 14, 14), (-34, 50, 14, 15)], snow=6.2, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'ca': dict(grass=('#5d7d38', '#4b6c30'), forest=1.0, water=[river(wr=4), coast(1, 13.0)], hills=6, dry=.1,
               peaks=[(-15, 37, 13, 12), (-3, 41, 15, 13), (8, 46, 12, 12), (-27, 43, 14, 13), (-10, 57, 16, 17), (4, 62, 14, 16)], snow=6.0, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'it': dict(grass=('#8a8f48', '#76803c'), forest=.3, water=[river(wl=5), coast(-1, 12.9)], hills=4.5, dry=.45,
               peaks=[(15, 42, 11, 14), (30, 40, 6, 12), (2, 50, 6, 15), (18, 60, 8, 16)], snow=99, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'fr': dict(grass=('#6f8c3e', '#5e7d35'), forest=.45, water=[river(amp=.8, k=.28)], hills=2.4, dry=.2, peaks=[], fields=True, snow=99, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'de': dict(grass=('#64853a', '#527431'), forest=.95, water=[river(amp=.6, k=.3, wl=3)], hills=4.5, dry=.1,
               peaks=[(-9.5, 24.5, 3.2, 5.5), (-20, 44, 7, 14), (6, 50, 6, 15), (26, 42, 6, 13)], fields=True, snow=99, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
    'sa': dict(grass=('#cfa876', '#c29a68'), forest=.0, water=[blob(-1.2, -.5, 10.2, 1.5, 3)], hills=2.4, dry=1, sand=True,
               peaks=[(-22, 40, 6, 9), (20, 44, 7, 10), (0, 58, 5, 16)], snow=99, sky=('kloofendal_43d_clear_puresky', 200)),
    'cn': dict(grass=('#64893b', '#537833'), forest=.8, water=[river(amp=.7, k=.32, wr=3)], hills=5, dry=.1,
               peaks=[(-14, 32, 6.5, 9), (-3, 34, 6, 8), (9, 33, 7, 9), (22, 36, 8, 10), (-28, 38, 9, 11), (2, 48, 10, 14), (18, 54, 10, 14)], snow=99, sky=('kloofendal_48d_partly_cloudy_puresky', 200)),
}


def inside(p, poly):
    c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            c = not c
    return c


def smooth(a, b_, x):
    t = max(0, min(1, (x - a) / (b_ - a)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------ ground paint --

def px(x, y):
    return ((x - GX0) * PXU, (GY1 - y) * PXU)


def tile(slug, units):
    """Tiled photo texture covering the terrain; units = metres/4 per repeat."""
    im = Image.open(real.tex(slug)['diff']).convert('RGB')
    n = max(16, int(units * PXU))
    im = np.asarray(im.resize((n, n), Image.LANCZOS), dtype='float32') / 255
    return np.tile(im, (TH // n + 1, TW // n + 1, 1))[:TH, :TW]


def noise_img(cell, seed):
    rnd = np.random.default_rng(seed)
    a = Image.fromarray((rnd.random((max(2, TH // cell), max(2, TW // cell))) * 255).astype('uint8'))
    return np.asarray(a.resize((TW, TH), Image.BICUBIC), dtype='float32') / 255


_masks = {}


def masks(cc):
    if cc in _masks:
        return _masks[cc]
    sp = SPEC[cc]

    def mk(fn, blur=.9):
        m = Image.new('L', (TW, TH), 0)
        fn(ImageDraw.Draw(m))
        return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)) if blur else m, dtype='float32') / 255

    def line(d, pts, w):
        q = [px(*p) for p in pts]
        d.line(q, fill=255, width=round(w * PXU), joint='curve')
    top = 16.4 if cc == 'us' else 27
    yy = [GY0 - 2 + (top - GY0 + 2) * i / 90 for i in range(91)]
    avenue = [(ave(y), y) for y in yy]
    bend = lambda s: [(x, s + (.012 * max(0, abs(x) - 15) ** 1.8) * (1 if s > 0 else -1)) for x in range(-44, 45)]
    roads = [(avenue, 2.0)] + [(bend(s), 1.7) for s in STREETS]
    wat = mk(lambda d: [d.polygon([px(*p) for p in w], fill=255) for w in sp['water']], 0)
    land = 1 - np.asarray(Image.fromarray((wat * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(3)), dtype='float32') / 255
    out = dict(water=wat,
               shore=np.asarray(Image.fromarray((wat * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(16)), dtype='float32') / 255,
               road=mk(lambda d: [line(d, p, w) for p, w in roads]),
               curb=mk(lambda d: [line(d, p, w + .16) for p, w in roads]),
               walk=mk(lambda d: [line(d, p, w + .95) for p, w in roads]),
               drive=mk(lambda d: [d.line([px(x + (1.2 if x < 0 else -1.2), y), px(x + (1.2 if x < 0 else -1.2), STREETS[0] if y < 0 else STREETS[1])], fill=255, width=round(.95 * PXU)) for x, y in SLOTS.values()]),
               roads=roads, land=land)
    # lane markings
    m = Image.new('L', (TW * 2, TH * 2), 0)
    d = ImageDraw.Draw(m)
    P2 = lambda x, y: tuple(2 * v for v in px(x, y))

    def dash(pts, w=.06, on=.75, off=.75, side=0):
        pos, seg = 0, []
        q = [Vector((*p, 0)) for p in pts]
        for a, b_ in zip(q, q[1:]):
            L = (b_ - a).length
            t = (b_ - a).normalized()
            nrm = Vector((-t.y, t.x, 0)) * side
            for i in range(max(1, int(L / .08))):
                c = a + t * (i * .08) + nrm
                near = any(abs(c.y - s) < 1.55 and abs(c.x - ave(s)) < 1.75 for s in STREETS)
                if (off == 0 or pos % (on + off) < on) and not near:
                    seg.append(c)
                else:
                    if len(seg) > 1:
                        d.line([P2(v.x, v.y) for v in seg], fill=255, width=max(2, round(w * PXU * 2)))
                    seg = []
                pos += .08
        if len(seg) > 1:
            d.line([P2(v.x, v.y) for v in seg], fill=255, width=max(2, round(w * PXU * 2)))
    for p, w in roads:
        dash(p)
        for s in (-1, 1):
            dash(p, .035, 1, 0, s * (w / 2 - .1))
    for s in STREETS:
        for side in (-1, 1):
            for i in range(7):
                u = -.72 + .24 * i
                x = ave(s) + side * 1.45
                d.rectangle((*P2(x - .24, s + u + .12), *P2(x + .24, s + u)), fill=255)
                y = s + side * 1.3
                x = ave(y) - .84 + .26 * i
                d.rectangle((*P2(x, y + .24), *P2(x + .13, y - .24)), fill=255)
    out['paint'] = np.asarray(m.resize((TW, TH), Image.LANCZOS), dtype='float32') / 255
    _masks[cc] = out
    return out


def paint(cc):
    """Albedo of the terrain (planar map), roads included."""
    sp, M = SPEC[cc], masks(cc)
    L = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype='float32')

    def turf(img, h):
        l = img.mean(2, keepdims=True)
        l = l / l.mean()
        c = L(h)
        c = c * .74 + c.mean() * .26 * np.array([1.08, 1.0, .8], dtype='float32')
        return np.clip((1 + (l - 1) * .75) * c * .92 * (.8 + .2 * img / img.mean((0, 1))), 0, 1)

    def tint(img, h, k=1.0):
        return np.clip(img / img.mean((0, 1)) * L(h) * k, 0, 1)
    n1, n2, n3 = noise_img(230, 1), noise_img(60, 2), noise_img(14, 3)
    if sp.get('sand'):
        a = tint(tile('aerial_sand', 9), sp['grass'][0])
        b_ = tint(tile('aerial_beach_01', 11), sp['grass'][1])
    else:
        a = turf(tile('aerial_grass_rock', 7), sp['grass'][0])
        b_ = turf(tile('grass_path_2' if sp['dry'] < .3 else 'aerial_grass_rock', 5.3), sp['grass'][1])
    t = np.clip((.5 * n1 + .35 * n2 + .15 * n3 - .38) * 4, 0, 1)[..., None]
    img = a * (1 - t) + b_ * t
    if sp.get('fields'):                       # patchwork farmland beyond the city
        rnd = random.Random(5)
        f = Image.new('RGB', (TW, TH), 0)
        fm = Image.new('L', (TW, TH), 0)
        d, dm = ImageDraw.Draw(f), ImageDraw.Draw(fm)
        cols = ['#b9a653', '#8f9a48', '#c7b56a', '#6e8238', '#a08a55', '#7d9040'] + (['#8a72b0', '#7f69a8'] if cc == 'fr' else [])
        for i in range(-5, 6):
            for j in range(0, 9):
                x, y = i * 8 + (j % 2) * 3 + rnd.uniform(-.8, .8), 29 + j * 6
                q = [(x, y), (x + 7.4, y + rnd.uniform(-.6, .6)), (x + 7.6, y + 5.3), (x + .3, y + 5.5)]
                c = tuple(int(v * 255) for v in L(rnd.choice(cols)))
                d.polygon([px(*p) for p in q], fill=c)
                dm.polygon([px(*p) for p in q], fill=255)
        fa, ma = np.asarray(f, dtype='float32') / 255, np.asarray(fm.filter(ImageFilter.GaussianBlur(2)), dtype='float32')[..., None] / 255
        rows = .9 + .1 * np.sin(np.arange(TW) / PXU * 2 * np.pi / .35)[None, :, None]
        img = img * (1 - ma) + fa * (.8 + .4 * n3[..., None]) * rows * ma

    def over(base, m, top):
        m = m[..., None]
        return base * (1 - m) + top * m
    beach = tint(tile('coast_sand_02', 5), '#d6c29a')
    img = over(img, np.clip((M['shore'] - .12) * 5, 0, 1) * (1 if cc != 'de' else .6), beach)
    pave = tint(tile('concrete_pavers_02', 1.6), '#b3aca0' if not sp.get('sand') else '#cdb893')
    curb = tint(tile('concrete_wall_008', 3), '#a29d94')
    asph = tint(tile('asphalt_02', 4), '#4b4c50' if not sp.get('sand') else '#5d5852') * (.88 + .24 * n2[..., None])
    img = over(img, M['walk'] * M['land'], pave)
    img = over(img, M['drive'] * M['land'], pave * .92)
    img = over(img, M['curb'] * M['land'], curb)
    img = over(img, M['road'] * M['land'], asph)
    img = over(img, M['paint'] * M['land'] * (.62 + .35 * n3), np.full_like(img, .82))
    # lake/sea bed gradient (drives water colour)
    return np.clip(img, 0, 1), M


# ------------------------------------------------------------------ relief --

def height_fn(cc):
    sp = SPEC[cc]
    M = masks(cc)
    sh, wm = M['shore'], M['water']

    def h(x, y):
        out = max(smooth(15.5, 27, abs(x)), smooth(24.8, 34, y), smooth(19.5, 28, -y))
        z = 0
        if out > 0:
            n = mn.fractal((x * .07 + 3, y * .07, 0), 1, 2.1, 4, noise_basis='PERLIN_ORIGINAL')
            z += out * sp['hills'] * (.35 * n + .22) * smooth(20, 45, max(abs(x) * 1.2, y))
        for px_, py, ph, pr in sp['peaks']:
            r = math.hypot(x - px_, (y - py) * 1.15) / pr
            if r < 1.35:
                rid = mn.ridged_multi_fractal((x * .16 + px_, y * .16, 1.7), 1.0, 2.1, 5, 1.0, 2.0, noise_basis='PERLIN_ORIGINAL')
                base = max(0, 1 - r / 1.35)
                sharp = 1.35 if ph > 9 else 1.0
                e = smooth(25.2, 31, y) if ph > 4 else 1
                z = max(z, e * ph * base ** sharp * (.74 + .30 * rid / 1.6 * (1 if ph > 5 else .3)))
        ix, iy = int((x - GX0) * PXU), int((GY1 - y) * PXU)
        s = float(sh[min(TH - 1, max(0, iy)), min(TW - 1, max(0, ix))])
        z = z * (1 - smooth(.05, .4, s)) - 1.1 * smooth(.42, .85, s)
        return z
    return h


def terrain(cc, step):
    h = height_fn(cc)
    nx, ny = int((GX1 - GX0) / step), int((GY1 - GY0) / step)
    xs = [GX0 + (GX1 - GX0) * i / nx for i in range(nx + 1)]
    ys = [GY0 + (GY1 - GY0) * j / ny for j in range(ny + 1)]
    vs = [(x, y, h(x, y)) for y in ys for x in xs]
    W = nx + 1
    fs = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new('ground')
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    o = bpy.data.objects.new('ground', me)
    bpy.context.scene.collection.objects.link(o)
    return o, h


def ground_material(cc):
    sp = SPEC[cc]
    img, M = paint(cc)
    p = f'{SCR}/ground-{cc}-{os.getpid()}.png'
    Image.fromarray((img * 255).astype('uint8')).save(p)
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = .92
    geo, sep = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sep.inputs[0])
    comb = N.new('ShaderNodeCombineXYZ')
    for i, (lo, hi) in enumerate(((GX0, GX1), (GY0, GY1))):
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = lo, hi
        L.new(sep.outputs[i], mr.inputs[0])
        L.new(mr.outputs[0], comb.inputs[i])
    t = N.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(p)
    t.extension = 'EXTEND'
    L.new(comb.outputs[0], t.inputs[0])

    def boxtex(slug, sc, color=True):
        n = N.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(real.tex(slug)['diff' if color else 'disp'], check_existing=True)
        if not color:
            n.image.colorspace_settings.name = 'Non-Color'
        n.projection, n.projection_blend = 'BOX', .3
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (sc,) * 3
        L.new(geo.outputs['Position'], mp.inputs[0])
        L.new(mp.outputs[0], n.inputs[0])
        return n
    ns = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Normal'], ns.inputs[0])

    def ramp(src, a, b_, invert=False):
        mr = N.new('ShaderNodeMapRange')
        mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = a, b_
        mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = (1, 0) if invert else (0, 1)
        L.new(src, mr.inputs[0])
        return mr.outputs[0]

    def math_(op, a, b_):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b_)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(f, a, b_):
        n = N.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        L.new(f, n.inputs[0])
        L.new(a, n.inputs[6])
        if isinstance(b_, tuple):
            n.inputs[7].default_value = b_
        else:
            L.new(b_, n.inputs[7])
        return n.outputs[2]
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = .5, 8
    L.new(geo.outputs['Position'], nz.inputs['Vector'])
    jit = math_('MULTIPLY', math_('SUBTRACT', nz.outputs[0], .5), 1.0)
    rock = boxtex('red_sand' if False else 'rock_face_03', .10)
    # steep faces -> rock
    steep = ramp(math_('ADD', ns.outputs[2], math_('MULTIPLY', jit, .35)), .62, .80, True)
    high = ramp(sep.outputs[2], .8, 2.0)
    rk = math_('MULTIPLY', steep, high)
    if sp.get('sand'):
        h2 = N.new('ShaderNodeHueSaturation')
        h2.inputs['Saturation'].default_value, h2.inputs['Value'].default_value = 1.35, 1.5
        L.new(rock.outputs[0], h2.inputs['Color'])
        rock_c = mix(math_('ADD', .55, 0), h2.outputs[0], (.42, .20, .10, 1))
    else:
        rock_c = mix(math_('ADD', .62, 0), rock.outputs[0], (.21, .215, .23, 1))
    col = mix(rk, t.outputs[0], rock_c)
    if sp['snow'] < 50:
        alt = ramp(math_('ADD', sep.outputs[2], math_('MULTIPLY', jit, 4)), sp['snow'] - 3.8, sp['snow'] - 2.2)
        col = mix(alt, col, rock_c)
        sn = math_('MULTIPLY', ramp(math_('ADD', sep.outputs[2], math_('MULTIPLY', jit, 5)), sp['snow'] - .8, sp['snow'] + .8), ramp(ns.outputs[2], .42, .60))
        col = mix(sn, col, (.86, .89, .94, 1))
    L.new(col, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .8, .22
    ht = mix(rk, boxtex('aerial_grass_rock', .14, False).outputs[0], boxtex('rock_face_03', .10, False).outputs[0])
    L.new(ht, bp.inputs['Height'])
    # roads and pavements are flat
    fl = f'{SCR}/flat-{cc}-{os.getpid()}.png'
    Image.fromarray((255 * (1 - np.clip(M['walk'] + M['drive'], 0, 1))).astype('uint8')).save(fl)
    ft = N.new('ShaderNodeTexImage')
    ft.image = bpy.data.images.load(fl)
    ft.image.colorspace_settings.name = 'Non-Color'
    L.new(comb.outputs[0], ft.inputs[0])
    L.new(math_('ADD', math_('MULTIPLY', ft.outputs[0], .8), .06), bp.inputs['Strength'])
    L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def water_material(cc):
    m = bpy.data.materials.new('water')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    M = masks(cc)
    deep, shal = {'ch': ((.006, .055, .075), (.05, .22, .20)), 'sa': ((.01, .10, .10), (.10, .34, .26)), 'it': ((.004, .06, .11), (.05, .34, .33)),
                  'fr': ((.018, .045, .04), (.07, .12, .08)), 'de': ((.012, .045, .05), (.06, .12, .08)), 'cn': ((.015, .07, .06), (.07, .2, .14))}.get(cc, ((.004, .038, .065), (.04, .20, .20)))
    t = np.clip((M['shore'] - .52) * 2.6, 0, 1)[..., None]
    deep = [c * .8 + sum(deep) / 3 * .35 for c in deep]
    c = np.array(shal) * (1 - t) ** 1.5 + np.array(deep) * (1 - (1 - t) ** 1.5)
    srgb = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    p = f'{SCR}/water-{cc}-{os.getpid()}.png'
    Image.fromarray((np.clip(srgb, 0, 1) * 255).astype('uint8')).resize((TW // 3, TH // 3)).save(p)
    geo, mp = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeMapping')
    mp.vector_type = 'POINT'
    mp.inputs['Location'].default_value = (-GX0 / (GX1 - GX0), -GY0 / (GY1 - GY0), 0)
    mp.inputs['Scale'].default_value = (1 / (GX1 - GX0), 1 / (GY1 - GY0), 1)
    L.new(geo.outputs['Position'], mp.inputs[0])
    ti = N.new('ShaderNodeTexImage')
    ti.image = bpy.data.images.load(p)
    L.new(mp.outputs[0], ti.inputs[0])
    L.new(ti.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .06
    b.inputs['IOR'].default_value = 1.33
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value = 3.4, 6
    m2 = N.new('ShaderNodeMapping')
    m2.inputs['Scale'].default_value = (1, 2.2, 1)
    L.new(geo.outputs['Position'], m2.inputs[0])
    L.new(m2.outputs[0], n1.inputs['Vector'])
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .35, .06
    L.new(n1.outputs[0], bp.inputs['Height'])
    L.new(bp.outputs[0], b.inputs['Normal'])
    return m


# ------------------------------------------------------------- composition --

def dry(cc, x, y, r=.7):
    return not any(inside((x + dx, y + dy), w) for w in SPEC[cc]['water'] for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)))


def side_ok(cc, x, y):
    if not dry(cc, x, y):
        return False
    if any(abs(y - s) < 1.6 for s in STREETS) or (abs(x - ave(y)) < 1.8 and y < 27):
        return False
    return all(abs(x - sx) > 4.1 or abs(y - sy) > 3.9 for sx, sy in SLOTS.values()) and abs(x) < 17.5 and Y0 - 4 < y < Y1 + 1


def veg_fn(cc):
    return {
        'us': lambda x, y, s=1, i=0: palm(x, y, s * 1.15, seed=i) if i % 3 == 0 else tree(x, y, s, seed=i),
        'ch': lambda x, y, s=1, i=0: pine(x, y, s * 1.2, seed=i) if i % 3 else tree(x, y, s, seed=i),
        'ca': lambda x, y, s=1, i=0: tree(x, y, s, ('#c8401f', '#e07a25', '#b03018')[i % 3], seed=i) if i % 3 == 0 else pine(x, y, s * 1.25, seed=i),
        'it': lambda x, y, s=1, i=0: cypress(x, y, s * .95) if i % 2 else tree(x, y, s * .95, '#9ab954', seed=i),
        'fr': lambda x, y, s=1, i=0: tree(x, y, s, ('#6fc05c', '#86c95f')[i % 2], seed=i),
        'de': lambda x, y, s=1, i=0: pine(x, y, s, seed=i) if i % 2 else tree(x, y, s, '#64b356', seed=i),
        'sa': lambda x, y, s=1, i=0: palm(x, y, s * 1.25, seed=i),
        'cn': lambda x, y, s=1, i=0: tree(x, y, s, ('#ffb3cd', '#6cbf5d', '#6cbf5d')[i % 3], seed=i),
    }[cc]


def compose(cc, h):
    rnd = random.Random(sum(map(ord, cc)))
    used = []

    def put(x, y, r=1.1):
        if not side_ok(cc, x, y) or any(math.hypot(x - a, y - b_) < r + q for a, b_, q in used):
            return False
        used.append((x, y, r))
        return True
    veg = veg_fn(cc)
    for i, y in enumerate((-17.4, -13.2, -7.2, -4.2, 3.2, 6.6, 11.4, 14.6)):
        for s in (-1, 1):
            x = ave(y) + s * 1.72
            if (i + (s > 0)) % 2:
                lamp(x, y, .85, '#33363b')
            else:
                veg(x + s * .5, y, .8, i)
    stone = '#b9b2a4@concrete_wall_008:.6'
    with at(ave(-.75), -.75, .02):
        bridge(L=5.2 if cc in ('fr', 'cn') else 4.8, w=2.75, c=stone, rail={'cn': '#8f2f26', 'us': '#a9a499', 'ch': '#7d5433@wood_planks:1.2', 'ca': '#6b4a33@wood_planks:1.2'}.get(cc, '#c9bfa9@large_sandstone_blocks:.8:.6'))

    def P(fn, x, y, rz=0, s=1, r=2, z=None):
        used.append((x, y, r))
        with at(x, y, h(x, y) if z is None else z, rz, s):
            fn()
    if cc == 'us':
        P(golden_gate, 0, 20.8, 0, 1.25, 0, 0)
        P(lambda: valley_letters(h), 0, 0, r=0, z=0)
        P(pyramid_tower, 13.6, 13.4, 10, 1.35)
        P(cablecar, -13.4, 7.2, 90, .8, 1.2)
    elif cc == 'ch':
        P(clock_tower, 13.5, 6.0, r=1.4, s=1.1)
        P(swiss_flag, -2.6, 16.6, s=.9, r=.6)
        for i in range(9):
            x, y = 12.2 + rnd.uniform(-.8, 3), -5 + rnd.uniform(-1.4, 1.6)
            P(cow, x, y, rnd.uniform(0, 360), .42, .3)
        for i, (x, y) in enumerate(((-15, 27), (-12.3, 26.4), (-2.6, 26.6), (.2, 27.4), (3, 26.2), (16.4, 24.8))):
            P(lambda: house('ch', seed=i, s=.95), x, y, rnd.uniform(-25, 25), r=1.4)
    elif cc == 'ca':
        P(cn_tower, 9.6, 21.0, s=1.6, r=1.6)
        for i, (x, y, w, d, f) in enumerate(((7.3, 20.4, 1.5, 1.5, 14), (11.5, 20.0, 1.4, 1.7, 18), (8.4, 22.8, 1.6, 1.4, 20), (5.4, 22.4, 1.5, 1.5, 11), (11.3, 22.8, 1.3, 1.3, 13))):
            P(lambda: S.block(w, d, f * .32, f, 6, 6, ('#7d8a96', '#9aa3a8', '#6d7c88')[i % 3], pier=.05, span=.1, dep=.04, finish='soft'), x, y, r=1.2)
        P(lighthouse, 12.2, -17.4, r=1.2, s=.9)
        for x, y, a in ((-13.3, -4.2, 30), (-14.1, -3.7, 80), (-13.6, 13.6, 160)):
            P(moose, x, y, a, .5, .4)
    elif cc == 'it':
        P(colosseum, 5.4, 21.2, s=1.3, r=4)
        P(pisa, -2.6, 20.2, s=1.3, r=1.7)
        P(duomo, -8.0, 21.4, s=1.35, r=3.2)
        for x, y in ((13.6, -14.6), (13.6, 12.4), (12.6, 20.6), (15.2, 20.6)):
            P(vineyard, x, y, r=1.5)
        P(fountain, 13.4, 5.2, s=.8, r=1)
    elif cc == 'fr':
        P(eiffel, 0, 22.4, s=1.45, r=3)
        P(arc_triomphe, -7.4, 20.4, s=1.05, r=2)
        P(louvre, 6.6, 19.8, s=1.25, r=2)
        P(windmill, 13.4, 13.6, s=.95, r=1.2)
        for x, y in ((-13.6, 13.4), (-13.6, -14.8)):
            P(lambda: lavender(2.6, 7, 3, '#7a5fa8'), x, y, r=1.8)
        i = 0
        for y in (19.2, 22.0, 24.8):
            for x in (-14.8, -12.4, -10.2, 10.2, 12.5, 14.9):
                i += 1
                P(lambda: house('fr', seed=i, s=1.1), x, y, r=1.2)
    elif cc == 'de':
        P(castle_only, -9.5, 24.5, s=1.0, r=3.5)
        P(brandenburg, 2.6, 20.4, s=1.2, r=2.8)
        P(fernsehturm, 9.6, 21.6, s=1.5, r=1.3)
        for x, y in ((15.5, 25.5), (19, 28), (13, 30), (-17, 27), (-20, 30)):
            P(turbine, x, y, s=1.7, r=1)
    elif cc == 'sa':
        P(kingdom_centre, -4.4, 21.6, s=1.45, r=2)
        P(faisaliah, 3.6, 21.6, s=1.4, r=2)
        P(fort, 10.4, 20.6, s=1.05, r=3)
        P(elephant_rock, -11.6, 21.4, s=1.2, r=3.6)
        for i, (x, y, w, d, f) in enumerate(((-1.4, 22.6, 1.4, 1.4, 12), (.6, 20.4, 1.4, 1.4, 9), (1.2, 23.4, 1.3, 1.5, 15), (-6.9, 23.0, 1.3, 1.3, 10), (6.0, 23.6, 1.4, 1.2, 12))):
            P(lambda: S.block(w, d, f * .32, f, 6, 6, ('#c2ab88@concrete_wall_008:.6', '#8f9aa2')[i % 2], pier=.08, span=.12, dep=.05), x, y, r=1.1)
        for x, y, a in ((-12.8, -3.6, 20), (-13.3, -4.2, 60), (12.9, -4.3, 170), (12.4, -3.7, 150)):
            P(camel, x, y, a, .5, .4)
    elif cc == 'cn':
        pts = [(-19, 31), (-15, 31.6), (-11.5, 30), (-7.5, 32.5), (-3.5, 33.2), (.5, 30.6), (5, 32), (9, 32.6), (13, 30.4), (18, 34), (22, 35)]
        great_wall([(x, y, h(x, y) + .45) for x, y in pts], .7)
        P(pagoda, -9.8, 21.2, s=1.25, r=2)
        P(pearl_tower, 7.2, 21.0, s=1.4, r=1.8)
        P(paifang, .9, 18.8, s=1.05, r=2)
        for i, (x, y, w, d, f) in enumerate(((5.0, 22.6, 1.3, 1.3, 15), (9.6, 22.0, 1.4, 1.4, 19), (11.8, 20.4, 1.3, 1.5, 14), (9.4, 19.4, 1.2, 1.2, 10), (12.6, 23.0, 1.4, 1.3, 17))):
            P(lambda: S.block(w, d, f * .32, f, 6, 6, ('#7f8f9a', '#a49a8a@concrete_wall_008:.6')[i % 2], pier=.05, span=.1, dep=.04, finish='soft'), x, y, r=1)
        for i, (x, y) in enumerate(((-13.8, -14.6), (13.9, -13.6), (-13.8, 13.8))):
            P(lambda: bamboo(i), x, y, s=1.2, r=.9)
        for x, y in ((-2.7, 18.6), (3.0, 18.4), (-2.6, 2.0), (2.7, -3.6)):
            P(lantern_post, x, y, s=.8, r=.4)
    i = 0
    for y in (-16.6, -13.4, -7.6, -5.0, 2.8, 5.4, 11.4, 14.2, 17.6):
        for x in (-13.6, 13.6, -16.2, 16.2):
            i += 1
            if put(x + rnd.uniform(-.3, .3), y, 1.2):
                with at(used[-1][0], y, 0, rz=rnd.choice((0, 0, 12, -15)) if abs(x) < 15 else 0):
                    house(cc, seed=i, s=1.0)
    n = {'sa': 26, 'fr': 74, 'us': 70}.get(cc, 90)
    tries = k = 0
    while k < n and tries < 2500:
        tries += 1
        x, y = rnd.uniform(-17, 17), rnd.uniform(-20, 25.4)
        if put(x, y, .5):
            k += 1
            with at(0, 0, h(x, y)):
                if k % 4 == 0:
                    bush(x, y, .8, flowers=('#d8708f', '#e2b83c', '#ffffff', None)[k // 4 % 4] if cc != 'sa' else None)
                else:
                    veg(x, y, rnd.uniform(.75, 1.2), k)
    # moving traffic is animated by the game (see art/blender/sprites.py)
    if os.environ.get('TRAFFIC') != '1':
        return
    cols = ('#c9ccd0', '#17181b', '#8c2f2a', '#22384f', '#e9e9e6', '#5d6266')
    i = 0
    for y in (-16.5, -12.6, -6.6, 3.9, 6.4, 13.2):
        for s in (-1, 1):
            i += 1
            if i % 3:
                with at(ave(y) + s * .48, y + s * .5, .02, 90 * s + 90 + 90):
                    S.vehicle(cols[i % 6], 'taxi' if i % 5 == 1 else 'car')
    for y, xs in zip(STREETS, ((-9.6, -4.2, 4.1, 10.8), (-10.6, -3.8, 5.2, 9.4))):
        for j, x in enumerate(xs):
            s = 1 if j % 2 else -1
            with at(x, y + s * .42, .02, 0 if s < 0 else 180):
                S.vehicle(cols[(j + int(y)) % 6], ('car', 'bus', 'car', 'truck')[(j + (y > 0)) % 4] if j != 2 else 'car')


def valley_letters(h):
    for i, ch in enumerate('VALLEY'):
        x = -2.9 + 1.25 * i
        y = 30.0 + .12 * abs(i - 2.5)
        with at(x, y, max(h(x + d, y) for d in (-.6, 0, .6)) + 1.1, rx=-8):
            text(ch, 1.9, (0, 0, 0), '#efefec', depth=.05)
            box(.05, .05, 1.6, (-.3, .3, -1.6), '#8a8d90', b=0)


def castle_only():
    global hill
    import landmarks
    f = landmarks.hill
    landmarks.hill = lambda *a, **k: None
    try:
        with at(0, 0, -2.4):
            castle()
    finally:
        landmarks.hill = f


def forest(cc, h):
    """Background woodland as instances (render only)."""
    sp = SPEC[cc]
    rnd = random.Random(9)
    veg = veg_fn(cc)
    protos = []
    for i in range(6):
        with at(0, 0, 0):
            veg(0, 0, 1.0, i + 1)
        o = take(f'proto{i}')
        o.location = (0, 0, -500)
        protos.append(o)
    vill = []
    for i in range(3):
        house(cc, seed=i)
        o = take(f'vh{i}')
        o.location = (0, 0, -500)
        vill.append(o)
    n = 0
    dens = sp['forest']
    for _ in range(int(9000 * max(dens, .06))):
        x, y = rnd.uniform(-34, 34), rnd.uniform(-29, 76)
        if abs(x) < 17.6 and Y0 - 4 < y < Y1 + 1.2 or not dry(cc, x, y, .5) or any(abs(y - s) < 2 for s in STREETS) and abs(x) < 24:
            continue
        cl = mn.noise((x * .13, y * .13, 5.5)) + .25 * mn.noise((x * .5, y * .5, 1))
        if cl < .22 - dens * .55:
            continue
        z = h(x, y)
        if cc == 'us' and -4.6 < x < 5.2 and 24 < y < 31.5:
            continue
        if sp['snow'] < 50 and z > sp['snow'] - 3 + rnd.uniform(-1.2, .8) or z < -.1:
            continue
        if sp['snow'] > 50 and z > 6.5 and cc in ('sa', 'it'):
            continue
        src = rnd.choice(protos)
        o = bpy.data.objects.new('f', src.data)
        k = rnd.uniform(.75, 1.35)
        o.location, o.rotation_euler, o.scale = (x, y, z - .04), (0, 0, rnd.uniform(0, 6.28)), (k, k, k * rnd.uniform(.9, 1.15))
        bpy.context.scene.collection.objects.link(o)
        n += 1
    rnd = random.Random(21)
    for _ in range(420 if cc != 'sa' else 160):                                        # hamlets
        x, y = rnd.uniform(-32, 32), rnd.uniform(-28, 62)
        if abs(x) < 18.5 and Y0 - 5 < y < Y1 + 2.5 or not dry(cc, x, y, 1.3):
            continue
        if cc == 'us' and -5 < x < 5.6 and 24 < y < 32:
            continue
        if mn.noise((x * .11 + 9, y * .11, 2.5)) < .16 or h(x, y) > 2.6:
            continue
        o = bpy.data.objects.new('v', rnd.choice(vill).data)
        o.location, o.rotation_euler = (x, y, h(x, y) - .05), (0, 0, R(rnd.choice((0, 15, -20, 90))))
        bpy.context.scene.collection.objects.link(o)
    print('FOREST', cc, n)


# ---------------------------------------------------------------- pipeline --

def set_camera(theme):
    c = CAMS[theme]
    s = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.sensor_fit = 'VERTICAL'
    cam.angle = R(c['fov'])
    cam.clip_end = 600
    o = bpy.data.objects.new('cam', cam)
    s.collection.objects.link(o)
    p = R(c['pitch'])
    t = Vector(c['tgt'])
    o.location = t + Vector((0, -math.cos(p), math.sin(p))) * c['dist']
    o.rotation_euler = (math.pi / 2 - p, 0, 0)
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = PW, round(PW / ASPECT / 2) * 2
    bpy.context.view_layer.update()
    return o


def light(cc, theme):
    if theme == 'dusk':
        real.sky('qwantani_dusk_2_puresky', .42, 250)
        sun = (1.5, '#ff8a48', 11, -62, .02)
    else:
        real.sky(SPEC[cc]['sky'][0], .55, SPEC[cc]['sky'][1])
        sun = (4.6, '#fff0d8', 47 if theme != 'satellite' else 42, -42, .009)
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.color, l.angle = sun[0], lin(sun[1]), sun[4]
    o = bpy.data.objects.new('sun', l)
    o.rotation_euler = (R(90 - sun[2]), 0, R(sun[3]))
    bpy.context.scene.collection.objects.link(o)


def shoot(path, samples, border=None):
    s = kit.cpu(samples)
    s.cycles.use_denoising = True
    s.cycles.max_bounces, s.cycles.transparent_max_bounces = 6, 16
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.sample_clamp_indirect = 4
    s.cycles.seed = 1
    s.render.use_persistent_data = True
    s.render.threads_mode, s.render.threads = 'FIXED', int(os.environ.get('ISV_THREADS', '4'))
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = float(os.environ.get('ISV_EXP', '.75' if real.DUSK else '.35'))
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.use_border = border is not None
    s.render.use_crop_to_border = border is not None
    if border:
        s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = border
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def depth_shot(path, border=None):
    """16-bit grey: view depth normalised to DEPTH range; returns uint8 array."""
    s = bpy.context.scene
    vl = bpy.context.view_layer
    if 'zmat' not in bpy.data.materials:
        m = bpy.data.materials.new('zmat')
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.clear()
        cd, mr, em, out = (N.new('ShaderNode' + n) for n in ('CameraData', 'MapRange', 'Emission', 'OutputMaterial'))
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = DEPTH
        L.new(cd.outputs['View Z Depth'], mr.inputs[0])
        L.new(mr.outputs[0], em.inputs[0])
        L.new(em.outputs[0], out.inputs[0])
    keep = (s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure)
    s.render.resolution_percentage = 50
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = 1, False, False
    s.view_settings.look = 'None'
    s.view_settings.view_transform, s.view_settings.exposure = 'Raw', 0
    s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'BW', '16'
    s.render.use_border = s.render.use_crop_to_border = border is not None
    if border:
        s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = border
    vl.material_override = bpy.data.materials['zmat']
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    vl.material_override = None
    s.render.resolution_percentage = 100
    s.render.image_settings.color_depth = '8'
    s.view_settings.view_transform = keep[0]
    s.view_settings.look, s.view_settings.exposure = keep[1:]
    a = np.asarray(Image.open(path)).astype('float32')
    return np.clip(a / (257 if a.max() > 255 else 1), 0, 255).astype('uint8')


def water_shot(path):
    m = bpy.data.materials['zmat']
    N, L = m.node_tree.nodes, m.node_tree.links
    em = next(n for n in N if n.type == 'EMISSION')
    old = em.inputs[0].links[0].from_socket
    geo, sep, lt = (N.new('ShaderNode' + n) for n in ('NewGeometry', 'SeparateXYZ', 'Math'))
    lt.operation = 'LESS_THAN'
    lt.inputs[1].default_value = -.29
    L.new(geo.outputs['Position'], sep.inputs[0])
    L.new(sep.outputs[2], lt.inputs[0])
    L.new(lt.outputs[0], em.inputs[0])
    a = depth_shot(path)
    L.new(old, em.inputs[0])
    return a


def project(cam, p):
    from bpy_extras.object_utils import world_to_camera_view
    q = world_to_camera_view(bpy.context.scene, cam, p)
    return q.x, q.y


def plates(cc, theme, outdir, scale=1.0, samples=72, base_only=False):
    global PW
    PW = round(PW * scale) & ~1
    os.makedirs(outdir, exist_ok=True)
    reset()
    real.REAL, real.DUSK = True, theme == 'dusk'
    t0 = time.time()
    g, h = terrain(cc, .4)
    g.data.materials.append(ground_material(cc))
    me = bpy.data.meshes.new('w')
    me.from_pydata([(GX0, GY0, -.3), (GX1, GY0, -.3), (GX1, GY1, -.3), (GX0, GY1, -.3)], [], [(0, 1, 2, 3)])
    me.materials.append(water_material(cc))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('w', me))
    compose(cc, h)
    take('static')
    forest(cc, h)
    lots = {}
    for k, (x, y) in SLOTS.items():
        for st, fn in (('free', S.for_sale), ('built', S.SITES[k]), ('works', S.works)):
            with at(x, y, .01):
                fn()
            o = take(f'{k}-{st}')
            o.hide_render = st != ('built' if base_only else 'free')
            lots[k, st] = o
    cam = set_camera(theme)
    light(cc, theme)
    print('SCENE', cc, theme, round(time.time() - t0), 's')
    bp = f'{outdir}/{cc}-{theme}.png'
    shoot(bp, samples)
    print('BASE', cc, theme, round(time.time() - t0), 's', flush=True)
    if base_only:
        return
    W, H = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
    base = Image.open(bp).convert('RGB')
    meta = {}
    zb = depth_shot(f'{outdir}/{cc}-{theme}-z.png')
    wm = water_shot(f'{outdir}/{cc}-{theme}-w.png')
    Image.fromarray(np.vstack([zb, wm])).save(f'{OUT}/{cc}-{theme}-z.webp', quality=88, method=6)
    base.save(f'{OUT}/{cc}-{theme}.webp', quality=80, method=6)
    sheet = []
    for k in SLOTS:
        for st in ('built', 'works'):
            o = lots[k, st]
            lots[k, 'free'].hide_render, o.hide_render = True, False
            lo, hi = bounds([o])
            hgt = hi.z
            sh = .95 * hgt if theme != 'dusk' else 2.5
            pts = [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (0, hgt)] + [(x + sh * .67, y + sh * .74, 0) for x in (lo.x, hi.x) for y in (lo.y, hi.y)]
            q = [project(cam, Vector(p)) for p in pts]
            pad = .012
            x0, x1 = max(0, min(a for a, _ in q) - pad), min(1, max(a for a, _ in q) + pad)
            y0, y1 = max(0, min(b_ for _, b_ in q) - pad), min(1, max(b_ for _, b_ in q) + pad)
            # snap to pixels
            X0_, X1_, Y0_, Y1_ = int(x0 * W) & ~1, min(W, (int(x1 * W) + 2) & ~1), int(y0 * H) & ~1, min(H, (int(y1 * H) + 2) & ~1)
            p = f'{outdir}/{cc}-{theme}-{k}-{st}.png'
            shoot(p, max(24, samples * 2 // 3), (X0_ / W, X1_ / W, Y0_ / H, Y1_ / H))
            zc = depth_shot(p.replace('.png', '-z.png'), (X0_ / W, X1_ / W, Y0_ / H, Y1_ / H))
            o.hide_render, lots[k, 'free'].hide_render = True, False
            im = Image.open(p).convert('RGB')
            left, top = X0_, H - Y1_
            im = im.crop((0, 0, min(im.width, W - left), min(im.height, H - top)))
            ref = base.crop((left, top, left + im.width, top + im.height))
            d = np.abs(np.asarray(im, dtype='float32') - np.asarray(ref, dtype='float32')).max(2)
            m = Image.fromarray(np.clip((np.asarray(Image.fromarray(d.astype('uint8')).filter(ImageFilter.GaussianBlur(2.2)), dtype='float32') - 5) * 26, 0, 255).astype('uint8'))
            m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.6))
            # feather crop borders
            f = Image.new('L', im.size, 0)
            ImageDraw.Draw(f).rectangle((5, 5, im.width - 6, im.height - 6), fill=255)
            m = ImageChops.multiply(m, f.filter(ImageFilter.GaussianBlur(2.5)))
            im.putalpha(m)
            sheet.append((k, st, left, top, im, zc))
            print('CROP', cc, theme, k, st, im.size, round(time.time() - t0), flush=True)
    # shelf-pack the crops of each state into one sheet
    for st in ('built', 'works'):
        items = sorted([s for s in sheet if s[1] == st], key=lambda s: -s[4].height)
        SW = round(1500 * scale) & ~3
        x = y = rowh = 0
        pos = {}
        for k, _, left, top, im, zc in items:
            if x + im.width > SW:
                x, y, rowh = 0, y + rowh + 4, 0
            pos[k] = (x, y)
            x += im.width + 4
            rowh = max(rowh, im.height)
        big = Image.new('RGBA', (SW, y + rowh), (0, 0, 0, 0))
        zbig = Image.new('RGBA', (SW // 2, (y + rowh) // 2), (0, 0, 0, 0))
        for k, _, left, top, im, zc in items:
            big.paste(im, pos[k])
            hw, hh = im.width // 2, im.height // 2
            z = Image.fromarray(zc[:hh, :hw]).convert('RGB')
            z.putalpha(im.getchannel('A').resize(z.size, Image.BILINEAR))
            zbig.paste(z, (pos[k][0] // 2, pos[k][1] // 2))
            meta.setdefault(k, {})[st] = [*pos[k], im.width, im.height, left, top]
        zbig.save(f'{OUT}/{cc}-{theme}-{st}-z.webp', quality=88, method=6)
        big.save(f'{OUT}/{cc}-{theme}-{st}.webp', quality=82, method=6)
    json.dump(dict(w=W, h=H, sites=meta), open(f'{OUT}/{cc}-{theme}.json', 'w'), separators=(',', ':'))
    print('DONE', cc, theme, round(time.time() - t0), 's', flush=True)


def proxy(cc):
    reset()
    g, h = terrain(cc, 1.15)
    # drop terrain the camera can never see
    bm = bmesh.new()
    bm.from_mesh(g.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) > 27 + max(0, f.calc_center_median().y) * .2], context='FACES')
    bm.to_mesh(g.data)
    bm.free()
    g.data.materials.append(kit.mat(SPEC[cc]['grass'][0], 'matte'))
    compose(cc, h)
    st = take('static')
    print('PROXY', cc, len(st.data.vertices), len(g.data.vertices))
    flatten(g)
    flatten(st)
    export(f'{SCR}/raw-{cc}.glb', [g, st])


def site_kit():
    reset()
    obs = []
    for k, fn in list(S.SITES.items()) + [('free', S.for_sale), ('works', S.works)]:
        fn()
        o = take(k)
        print('SITE', k, len(o.data.vertices))
        flatten(o)
        obs.append(o)
    export(f'{SCR}/raw-sites.glb', obs)


def cams_json():
    out = {}
    for k, c in CAMS.items():
        p = R(c['pitch'])
        t = c['tgt']
        out[k] = dict(pos=[t[0], t[2] + math.sin(p) * c['dist'], -(t[1] - math.cos(p) * c['dist'])], target=[t[0], t[2], -t[1]], fov=c['fov'])
    json.dump(dict(aspect=ASPECT, depth=DEPTH, cams=out, slots={k: [v[0], -v[1]] for k, v in SLOTS.items()}), open(f'{OUT}/layout.json', 'w'), indent=1)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv
    if a[1] == 'proxy':
        proxy(a[2])
    elif a[1] == 'sites':
        site_kit()
        cams_json()
    else:
        plates(a[2], a[3], a[4], *(float(a[5]), int(a[6])) if len(a) > 6 else (), base_only=os.environ.get('BASE') == '1')
