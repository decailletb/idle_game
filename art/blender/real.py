"""Photoreal layer: Poly Haven (CC0) PBR textures, HDRI skies, foliage.

Colours in the kit may carry a texture tag:  '#b5523a@red_brick:1.5'
  hex = target average colour, red_brick = Poly Haven slug, 1.5 = repeats/unit^-1
In REAL mode the tag becomes a box-projected PBR material; when exporting the
light-weight runtime proxies the tag is ignored.
"""
import json, os, sys, urllib.request, random, math, colorsys
import bpy, bmesh
import kit
from kit import lin, FINISH

CACHE = os.environ.get('ISV_PH', os.path.join(os.environ.get('ISV_TMP', '/tmp'), 'polyhaven'))
REAL = False
DUSK = False
UA = {'User-Agent': 'idle-game-art-pipeline'}


def _get(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        tmp = path + f'.{os.getpid()}'
        open(tmp, 'wb').write(d)
        os.replace(tmp, path)
    return path


def _files(slug):
    p = _get(f'https://api.polyhaven.com/files/{slug}', f'{CACHE}/meta/{slug}.json')
    return json.load(open(p))


def tex(slug, res='1k'):
    """-> dict(diff, rough, disp) of local jpg paths."""
    f = _files(slug)
    out = {}
    for k, names in (('diff', ('Diffuse', 'diff_png', 'Color')), ('rough', ('Rough', 'rough')), ('disp', ('Displacement', 'disp'))):
        for n in names:
            if n in f and res in f[n] and 'jpg' in f[n][res]:
                out[k] = _get(f[n][res]['jpg']['url'], f'{CACHE}/tex/{slug}_{k}.jpg')
                break
    return out


def hdri(slug, res='2k'):
    f = _files(slug)
    return _get(f['hdri'][res]['hdr']['url'], f'{CACHE}/hdri/{slug}_{res}.hdr')


def model(slug, res='1k'):
    """Appends a Poly Haven .blend; returns list of mesh objects (unlinked copies kept out of scene)."""
    f = _files(slug)['blend'][res]['blend']
    d = f'{CACHE}/models/{slug}'
    path = _get(f['url'], f'{d}/{slug}.blend')
    for rel, inc in f.get('include', {}).items():
        _get(inc['url'], f'{d}/{rel}')
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    return [o for o in dst.objects if o and o.type == 'MESH']


_avg = {}


def avg(path):
    if path not in _avg:
        from PIL import Image
        import numpy as np
        a = np.asarray(Image.open(path).convert('RGB').resize((64, 64)), dtype='float32') / 255
        a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        _avg[path] = [max(.02, float(x)) for x in a.reshape(-1, 3).mean(0)]
    return _avg[path]


def grade(hexc, finish):
    """Toy palette -> believable albedo."""
    r, g, b = lin(hexc)
    if finish in ('emit', 'skin', 'hair', 'shirt', 'trim'):
        return r, g, b
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    s *= .72
    l = min(l * .86, .68)
    return colorsys.hls_to_rgb(h, l, s)


# colour -> default texture when the modelling code gave none, by finish
DEFAULT = {'matte': ('concrete_wall_008', .5, .5), 'soft': ('painted_plaster_wall', .5, .35)}


def material(color, finish):
    hexc, _, tag = color.partition('@')
    m = bpy.data.materials.new(f'{finish}:{color}')
    m['finish'], m['hex'] = finish, hexc
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    rough, metal, coat = FINISH[finish]
    rgb = grade(hexc, finish)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if finish == 'win':
        geo = N.new('ShaderNodeNewGeometry')
        ramp = N.new('ShaderNodeValToRGB')
        e = ramp.color_ramp.elements
        e[0].color = (*[c * .10 + .004 for c in rgb], 1)
        e[1].color = (*[c * .45 + .02 for c in rgb], 1)
        L.new(geo.outputs['Random Per Island'], ramp.inputs[0])
        L.new(ramp.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = .035
        b.inputs['Metallic'].default_value = .35
        b.inputs['Specular IOR Level'].default_value = .9
        b.inputs['Coat Weight'].default_value = .6
        b.inputs['Coat Roughness'].default_value = .02
        if DUSK:
            lit = N.new('ShaderNodeValToRGB')
            lit.color_ramp.interpolation = 'CONSTANT'
            e = lit.color_ramp.elements
            e[0].color = (0, 0, 0, 1)
            e[1].position = .58
            e[1].color = (1, .5, .18, 1)
            x = e.new(.74)
            x.color = (.62, .36, .15, 1)
            x = e.new(.88)
            x.color = (1, .66, .34, 1)
            L.new(geo.outputs['Random Per Island'], lit.inputs[0])
            L.new(lit.outputs[0], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = 1.15
        return m
    if finish == 'emit':
        b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = 9 if DUSK else 1.2
        return m
    if finish in ('gloss', 'metal') and not tag:
        b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = .06
        return m
    if tag:
        parts = tag.split(':')
        slug, scale, mix = parts[0], float(parts[1]) if len(parts) > 1 else 1, float(parts[2]) if len(parts) > 2 else 1
    else:
        slug, scale, mix = DEFAULT[finish]
    t = tex(slug)
    a = avg(t['diff'])
    co = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale,) * 3
    L.new(co.outputs['Object'], mp.inputs[0])

    def img(path, color=True):
        n = N.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(path, check_existing=True)
        if not color:
            n.image.colorspace_settings.name = 'Non-Color'
        n.projection, n.projection_blend = 'BOX', .15
        L.new(mp.outputs[0], n.inputs[0])
        return n
    d = img(t['diff'])
    # tint so that the texture averages to the requested colour
    k = N.new('ShaderNodeMix')
    k.data_type, k.blend_type = 'RGBA', 'MULTIPLY'
    k.inputs['Factor'].default_value = 1
    L.new(d.outputs[0], k.inputs[6])
    raw = hexc in ('', '#tex')
    k.inputs[7].default_value = (*([1, 1, 1] if raw else [min(6, c / q) for c, q in zip(rgb, a)]), 1)
    k.clamp_result = False
    mx = N.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.inputs['Factor'].default_value = mix
    mx.inputs[6].default_value = (*(a if raw else rgb), 1)
    L.new(k.outputs[2], mx.inputs[7])
    # large-scale weathering
    ns = N.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = .9
    ns.inputs['Detail'].default_value = 5
    L.new(co.outputs['Object'], ns.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .3, .7
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = .82, 1.08
    L.new(ns.outputs[0], mr.inputs[0])
    wx = N.new('ShaderNodeMix')
    wx.data_type, wx.blend_type = 'RGBA', 'MULTIPLY'
    wx.inputs['Factor'].default_value = 1
    L.new(mx.outputs[2], wx.inputs[6])
    L.new(mr.outputs[0], wx.inputs[7])
    L.new(wx.outputs[2], b.inputs['Base Color'])
    if 'rough' in t:
        L.new(img(t['rough'], False).outputs[0], b.inputs['Roughness'])
    if 'disp' in t:
        bp = N.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = .55 * mix
        bp.inputs['Distance'].default_value = .05
        L.new(img(t['disp'], False).outputs[0], bp.inputs['Height'])
        L.new(bp.outputs[0], b.inputs['Normal'])
    return m


_orig = kit.mat


def mat(color, finish='soft'):
    if not REAL:
        return _orig(color.partition('@')[0].replace('#tex', '#999999') or '#999999', finish)
    key = f'{finish}:{color}'
    if key not in kit._mats:
        kit._mats[key] = material(color, finish)
    return kit._mats[key]


kit.mat = mat


def sky(slug, strength=1.0, rot=0, res='2k'):
    s = kit.cpu(64)
    s.world.use_nodes = True
    nt = s.world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    en = nt.nodes.new('ShaderNodeTexEnvironment')
    en.image = bpy.data.images.load(hdri(slug, res))
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs[0])
    nt.links.new(mp.outputs[0], en.inputs[0])
    nt.links.new(en.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])


def leaf_mat(c, var=.35, rough=.55):
    key = f'leaf:{c}:{var}'
    if key in kit._mats:
        return kit._mats[key]
    m = bpy.data.materials.new(key)
    m['finish'], m['hex'] = 'matte', c
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    r, g, bl = lin(c)
    geo = N.new('ShaderNodeNewGeometry')
    ramp = N.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].color = (r * (1 - var), g * (1 - var), bl * (1 - var), 1)
    e[1].color = (min(1, r * (1 + var) + .02), min(1, g * (1 + var)), bl * (1 + var * .4), 1)
    L.new(geo.outputs['Random Per Island'], ramp.inputs[0])
    L.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    tr = N.new('ShaderNodeBsdfTranslucent')
    L.new(ramp.outputs[0], tr.inputs[0])
    mx = N.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = .3
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    L.new(b.outputs[0], mx.inputs[1])
    L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    kit._mats[key] = m
    return m


def leaves(blobs, n, size, c, seed=0, var=.35, droop=0, shell=.35):
    """Cloud of leaf quads filling ellipsoids [(x,y,z,rx,ry,rz)]."""
    rnd = random.Random(seed)
    vol = [rx * ry * rz for *_, rx, ry, rz in blobs]
    tot = sum(vol)
    vs, fs = [], []
    for (x, y, z, rx, ry, rz), v in zip(blobs, vol):
        for _ in range(int(n * v / tot)):
            u, w = rnd.uniform(-1, 1), rnd.uniform(0, 2 * math.pi)
            q = math.sqrt(1 - u * u)
            k = 1 - shell * rnd.random() ** 1.5
            lump = 1 + .10 * math.sin(w * 5 + u * 7 + seed) + .07 * math.sin(w * 9 - u * 11)
            k *= lump
            p = (x + rx * q * math.cos(w) * k, y + ry * q * math.sin(w) * k, z + rz * u * k)
            nrm = (q * math.cos(w) + rnd.uniform(-.8, .8), q * math.sin(w) + rnd.uniform(-.8, .8), u + rnd.uniform(-.5, .9))
            from mathutils import Vector
            nv = Vector(nrm).normalized()
            t = nv.orthogonal().normalized()
            t.rotate(__import__('mathutils').Quaternion(nv, rnd.uniform(0, 6.28)))
            bt = nv.cross(t)
            s = size * rnd.uniform(.6, 1.3)
            P = Vector(p)
            i = len(vs)
            vs += [P - t * s, P + bt * s * .5, P + t * s, P - bt * s * .5]
            fs.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new('leaves')
    me.from_pydata([tuple(v) for v in vs], [], fs)
    me.materials.append(leaf_mat(c, var))
    o = bpy.data.objects.new('leaves', me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = kit._stack[-1].copy()
    kit._cur.append(o)
    return o
