"""Photoreal office interiors.

  office.py floor <theme> <outdir> [scale samples]   room + 4 desk types x 4 slots + 10 upgrade props
  office.py extra <theme> <outdir> [scale samples]   lobby and staff-room strips
  office.py roof day|night <outdir> [scale samples]
  office.py founder 0..3 <outdir> [scale samples]    founder offices
  office.py works - <outdir> [scale samples]         floor under construction
  office.py layout                                   camera/slot metadata for the game

Same recipe as city.py: Cycles plate + depth map, crops for whatever can change;
characters are live 3D objects depth-tested against the plate.  Units: metres.
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real
from kit import *
from contextlib import contextmanager
import city
from city import depth_shot, project, shoot
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

SCR = os.environ.get('ISV_TMP', '/tmp')
OUT = os.path.join(ROOT, 'src/assets/office')
W2, D, H = 3.35, 4.45, 2.75                                     # half width, depth, height
SLOTS = [(-1.5, 3.2, 22), (1.5, 3.2, -22), (-1.52, 1.2, 22), (1.52, 1.2, -22)]
TOP = 4.2                                                      # walls run past the top of the frame
CAM = dict(pitch=25, dist=12.6, fov=20.5, tgt=(0, 2.2, .93))
RES = (1000, 660)
DEPTH = (7.0, 19.0)
STRIP = (1000, 300)

WHITE, BLACK, STEEL = '#eceae4', '#1d1f23', '#9aa0a6'


@contextmanager
def group(store, key):
    a = set(bpy.context.scene.objects)
    yield
    if kit._cur:
        take(str(key))
    store[key] = [o for o in bpy.context.scene.objects if o not in a]


def show(objs, on):
    for o in objs:
        o.hide_render = not on


_lib = {}


def prop(slug, x=0, y=0, z=0, rz=0, h=None, s=1, only=None, tint=None):
    """Poly Haven model standing at (x, y, z); h = wanted height in metres."""
    if (slug, only) not in _lib:
        obs = real.model(slug)
        if only is not None:
            obs = [o for i, o in enumerate(obs) if i in only]
        col = bpy.context.scene.collection
        for o in obs:
            col.objects.link(o)
        bpy.context.view_layer.update()
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for o in obs:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
        mats = [(o.data, o.matrix_world.copy()) for o in obs]
        for o in obs:
            bpy.data.objects.remove(o)
        _lib[slug, only] = (mats, lo, hi)
    mats, lo, hi = _lib[slug, only]
    k = s if h is None else h / (hi.z - lo.z)
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    M = kit._stack[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(rz), 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation(-c)
    for d, m in mats:
        o = bpy.data.objects.new(slug, d)
        o.matrix_world = M @ m
        bpy.context.scene.collection.objects.link(o)


def size(slug):
    prop(slug, 0, 0, -900)
    _, lo, hi = _lib[slug, None]
    return hi - lo


# ---------------------------------------------------------------- hardware --

def screen_mat(kind):
    """Emissive UI screenshot (procedural)."""
    k = f'screen:{kind}'
    if k in kit._mats:
        return kit._mats[k]
    W, H_ = 512, 300
    bg, cols = {'code': ('#12161f', ['#7cc7ff', '#c792ea', '#c3e88d', '#ffcb6b', '#f78c6c', '#8a93a6']),
                'dash': ('#f3f6fb', ['#3b82f6', '#22c55e', '#f59e0b', '#ec4899']),
                'term': ('#0b0f0d', ['#4ade80', '#86efac', '#e5e7eb'])}[kind]
    im = Image.new('RGB', (W, H_), bg)
    d = ImageDraw.Draw(im)
    rnd = random.Random(kind)
    if kind == 'dash':
        d.rectangle((0, 0, W, 34), fill='#1f2a44')
        for i in range(3):
            d.rounded_rectangle((16 + i * 165, 50, 166 + i * 165, 112), 8, fill='#ffffff', outline='#d8dfeb')
            d.rectangle((30 + i * 165, 64, 90 + i * 165, 74), fill=cols[i])
        for i in range(14):
            h = rnd.randint(20, 120) * (i + 6) // 20
            d.rectangle((26 + i * 21, 280 - h, 40 + i * 21, 280), fill=cols[0])
        d.pieslice((360, 140, 480, 260), 0, 220, fill=cols[1])
        d.pieslice((360, 140, 480, 260), 220, 310, fill=cols[2])
        d.pieslice((360, 140, 480, 260), 310, 360, fill=cols[3])
    else:
        d.rectangle((0, 0, W, 20), fill='#232a38')
        if kind == 'code':
            d.rectangle((0, 20, 90, H_), fill='#191f2b')
        y = 32
        while y < H_ - 10:
            x = 104 + rnd.choice((0, 16, 32, 48)) if kind == 'code' else 14
            for _ in range(rnd.randint(1, 5)):
                w = rnd.randint(18, 74)
                d.rounded_rectangle((x, y, x + w, y + 6), 3, fill=rnd.choice(cols))
                x += w + 8
            y += 13
    p = f'{SCR}/screen-{kind}-{os.getpid()}.png'
    im.save(p)
    m = bpy.data.materials.new(k)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    t = N.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(p)
    uv = N.new('ShaderNodeUVMap')
    L.new(uv.outputs[0], t.inputs[0])
    L.new(t.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.7
    b.inputs['Base Color'].default_value = (.01, .01, .012, 1)
    b.inputs['Roughness'].default_value = .12
    kit._mats[k] = m
    return m


def panel(w, h, kind, x=0, y=0, z=0, rx=0, rz=0):
    """Glowing screen facing local -y... rz=180 to face the user behind the desk."""
    with at(x, y, z, rz, rx=rx):
        me = bpy.data.meshes.new('scr')
        me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = c
        me.materials.append(screen_mat(kind))
        o = bpy.data.objects.new('scr', me)
        o.matrix_world = kit._stack[-1].copy()
        bpy.context.scene.collection.objects.link(o)
        kit._cur.append(o)


def monitor(x, y, z, rz=0, w=.58, kind='code', c='#202226', stand=True):
    """Seen from the back when rz=0 (the user sits at +y)."""
    h = w * .58
    with at(x, y, z, rz):
        if stand:
            box(.22, .17, .012, c=c, f='metal', b=.005)
            box(.045, .03, .2, (0, -.02, .01), c, 'metal', .01)
        box(w, .026, h, (0, 0, .13), c, 'gloss', .012, 3)
        box(w * .45, .03, h * .4, (0, -.018, .13 + h * .3), c, 'gloss', .014, 3)
        cyl(.022, .004, (0, -.034, .13 + h * .5), '#d9dde2', 'metal', n=20, b=0, rot=(90, 0, 0))
        panel(w - .025, h - .025, kind, 0, .0145, .1425, rz=180)


def laptop(x, y, z, rz=0, kind='code', c='#b9bdc3'):
    with at(x, y, z, rz):
        box(.33, .23, .014, c=c, f='metal', b=.006, seg=3)
        box(.29, .1, .002, (0, .01, .0135), '#2a2c30', 'matte', 0)
        with at(0, -.112, .012, rx=16):
            box(.33, .01, .215, c=c, f='metal', b=.005, seg=3)
            cyl(.018, .002, (0, -.0055, .11), '#eef1f4', 'gloss', n=20, b=0, rot=(90, 0, 0))
            panel(.31, .195, kind, 0, .006, .01, rz=180)


def keyboard(x, y, z, c='#e5e6e8'):
    box(.42, .13, .014, (x, y, z), c, 'soft', .005)
    for r_ in range(4):
        box(.4, .023, .008, (x, y - .045 + r_ * .03, z + .012), '#f6f6f6' if c != '#1d1f23' else '#33363c', 'soft', .003)
    box(.06, .1, .025, (x + .3, y, z), c, 'soft', .012, 3)


def mug(x, y, z, c='#ffffff'):
    lathe([(0, 0), (.036, 0), (.04, .01), (.04, .092), (.035, .092), (.034, .012), (0, .012)], (x, y, z), c, 'gloss', 24)
    torus(.026, .006, (x + .045, y, z + .048), c, 'gloss', 16, 8, (90, 0, 0))


def papers(x, y, z, rz=10):
    for i in range(3):
        box(.21, .297, .003, (x + .006 * i, y, z + .003 * i), '#f7f5ef', 'matte', 0, rot=(0, 0, rz + i * 5))


def chair(kind, c='#2a2d33'):
    if kind == 'task':
        for i in range(5):
            with at(0, 0, 0, i * 72 + 18):
                box(.29, .035, .03, (.15, 0, .055), '#33363b', 'soft', .012)
                sph(.028, (.29, 0, .028), '#1d1f22', 'soft', n=12)
        cyl(.028, .3, (0, 0, .08), '#8c9198', 'metal', b=0)
        box(.48, .46, .075, (0, 0, .4), c, 'matte', .035, 4)
        with at(0, .23, .47, rx=-8):
            box(.44, .055, .52, (0, 0, .06), c, 'matte', .03, 4)
        box(.05, .05, .2, (0, .25, .38), '#33363b', 'soft', .01)
        for s in (-1, 1):
            box(.045, .26, .03, (s * .28, .02, .64), '#2a2c30', 'soft', .012)
            box(.03, .04, .22, (s * .28, .06, .43), '#2a2c30', 'soft', .01)
    elif kind == 'gaming':
        for i in range(5):
            with at(0, 0, 0, i * 72 + 18):
                box(.31, .045, .035, (.16, 0, .055), '#b9bdc4', 'metal', .012)
                sph(.03, (.31, 0, .03), '#1d1f22', 'soft', n=12)
        cyl(.03, .3, (0, 0, .08), '#8c9198', 'metal', b=0)
        box(.52, .5, .1, (0, 0, .39), '#1c1e23', 'soft', .045, 4)
        with at(0, .25, .47, rx=-8):
            ext([(-.25, 0), (.25, 0), (.27, .25), (.2, .45), (.24, .6), (.15, .84), (-.15, .84), (-.24, .6), (-.2, .45), (-.27, .25)], .08, (0, .04, 0), '#1c1e23', 'soft', .035, 4, rot=(90, 0, 0))
            for s in (-1, 1):
                box(.05, .09, .5, (s * .19, -.005, .12), '#c8382e', 'soft', .02, 3)
        for s in (-1, 1):
            box(.06, .27, .03, (s * .31, .02, .64), '#24262b', 'soft', .012)
            box(.03, .04, .22, (s * .31, .06, .43), '#24262b', 'soft', .01)
    else:
        for i in range(5):
            with at(0, 0, 0, i * 72 + 18):
                box(.31, .05, .04, (.16, 0, .055), '#5b3a22@walnut_veneer:2', 'soft', .012)
                sph(.03, (.31, 0, .03), '#1d1f22', 'soft', n=12)
        cyl(.03, .3, (0, 0, .08), '#c9a24d', 'metal', b=0)
        L_ = '#4a2c1c@fabric_leather_02:2'
        box(.58, .54, .15, (0, 0, .37), L_, 'matte', .06, 4)
        with at(0, .27, .47, rx=-10):
            for i in range(4):
                box(.54, .12, .19, (0, 0, .03 + i * .18), L_, 'matte', .055, 4)
        for s in (-1, 1):
            box(.09, .36, .06, (s * .34, .02, .62), L_, 'matte', .028, 4)
            box(.04, .05, .22, (s * .34, .08, .42), '#5b3a22@walnut_veneer:2', 'soft', .01)


def station(kind, open_view=False):
    """Person at the origin looking towards -y, desk in front. open_view: screens aside, face visible."""
    if kind == 'basic':
        chair('task', '#3a5d8a@denim_fabric:3')
        T = '#d9b98c@oak_veneer_01:1.1'
        box(1.3, .62, .032, (0, -.62, .7), T, 'soft', .006)
        for s in (-1, 1):
            for q in (-.26, .26):
                box(.04, .04, .7, (s * .6, -.62 + q, 0), '#f0efec', 'soft', .006)
            box(.03, .5, .04, (s * .6, -.62, .65), '#f0efec', 'soft', .004)
        laptop(0, -.6, .732)
        mug(.42, -.55, .732, '#e2574c')
        papers(-.42, -.62, .732)
        prop('potted_plant_04', .5, -.8, .732, h=.24)
    elif kind == 'standing':
        T = '#c79a66@bamboo_veneer:1.2'
        box(1.35, .66, .035, (0, -.6, 1.02), T, 'soft', .008)
        for s in (-1, 1):
            box(.07, .6, .035, (s * .5, -.6, 0), '#e8e9ea', 'soft', .01)
            box(.075, .05, .6, (s * .5, -.6, .035), '#e8e9ea', 'soft', .008)
            box(.055, .035, .42, (s * .5, -.6, .6), '#b9bdc2', 'metal', .004)
        box(1.0, .05, .05, (0, -.6, .96), '#e8e9ea', 'soft', .006)
        monitor(-.12, -.76, 1.055, 6, .6, 'code', '#d5d8dc')
        keyboard(-.05, -.46, 1.055)
        mug(.52, -.5, 1.055, '#3f8fd6')
        prop('potted_plant_02', .52, -.75, 1.055, h=.26)
        box(.8, .5, .025, (0, .05, 0), '#3b3f45@rubber_tiles:2', 'matte', .01)
        prop('metal_stool_02', .72, .28, 0, h=.62)
    elif kind == 'dual':
        chair('gaming')
        box(1.6, .7, .035, (0, -.64, .71), '#26282d@black_oak_veneer:1.2', 'soft', .006)
        for s in (-1, 1):
            box(.05, .6, .71, (s * .7, -.64, 0), '#1d1f23', 'metal', .008)
        if open_view:
            monitor(-.6, -.72, .745, 38, .46, 'code')
        else:
            monitor(-.33, -.8, .745, 14, .6, 'code')
        monitor(.33 if not open_view else .62, -.8 if not open_view else -.72, .745, -14 if not open_view else -38, .6 if not open_view else .46, 'dash')
        keyboard(0, -.46, .745, '#1d1f23')
        box(.2, .42, .42, (.98, -.62, 0), '#1b1d21', 'gloss', .015)
        for i in range(3):
            torus(.055, .008, (.98, -.835, .1 + i * .115), ('#38bdf8', '#a855f7', '#ec4899')[i], 'emit', 24, 8, (90, 0, 0))
        prop('boombox', -.62, -.52, .745, 170, h=.13)
        mug(.6, -.45, .745, '#f2b13c')
    elif kind == 'corner':
        chair('exec')
        T = '#5c3822@walnut_veneer:.9'
        box(1.8, .8, .05, (0, -.72, .71), T, 'soft', .012, 3)
        box(1.7, .035, .5, (0, -1.02, .18), T, 'soft', .006)
        for s in (-1, 1):
            box(.42, .64, .69, (s * .64, -.72, .02), T, 'soft', .008)
            box(.44, .66, .03, (s * .64, -.72, 0), '#2a1a11', 'soft', .004)
        for i in (-1, 0, 1):
            box(.46, .012, .36, (i * .54, -1.04, .26), '#6b4329@walnut_veneer:.9', 'soft', .008)
        box(1.82, .012, .012, (0, -1.125, .735), '#c9a24d', 'metal', .002)
        box(.62, .4, .006, (0, -.55, .76), '#27402f@fabric_leather_01:2', 'matte', .002)
        monitor(*((-.6, -.8, .76, 40, .5) if open_view else (-.3, -.86, .76, 12, .66)), 'dash', '#c9ccd1')
        keyboard(-.02, -.52, .766)
        prop('desk_lamp_arm_01', .64, -.84, .76, 200, h=.5)
        papers(.6, -.52, .76, 20)
        prop('brass_vase_03', *((.1, -1.0) if open_view else (-.74, -.7)), .76, h=.22 if not open_view else .12)


# ------------------------------------------------------------ upgrade props --

def p_coffee():
    box(1.0, .52, .86, c='#e9e6df@white_oak_veneer:1', f='soft', b=.01)
    box(1.04, .56, .04, (0, 0, .86), '#33353a@marble_01:1', 'soft', .006)
    box(.36, .34, .4, (-.18, .02, .9), '#c9ccd0', 'metal', .03, 3)
    box(.32, .1, .12, (-.18, -.2, 1.16), '#2a2c30', 'gloss', .02)
    box(.34, .2, .02, (-.18, -.16, .92), '#2a2c30', 'metal', .004)
    for s in (-1, 1):
        cyl(.022, .1, (-.18 + s * .07, -.22, 1.06), '#8c9198', 'metal', b=.004)
        mug(-.18 + s * .07, -.21, .94, '#ffffff')
    for i in range(4):
        mug(-.3 + .08 * i, .06, 1.3, ('#e2574c', '#ffffff', '#3f8fd6', '#f2b13c')[i])
    lathe([(0, 0), (.07, 0), (.075, .02), (.06, .2), (.075, .3), (0, .3)], (.2, .05, .9), '#4a2c1c', 'gloss')
    cyl(.05, .13, (.36, -.05, .9), '#b5793f', 'gloss')


def p_fiber():
    box(.72, .7, 1.9, c='#17191d', f='metal', b=.015)
    for i in range(12):
        z = .12 + i * .145
        box(.62, .02, .125, (0, -.352, z), '#2b2e34', 'metal', .004)
        for j in range(6):
            box(.014, .006, .014, (-.25 + j * .035, -.365, z + .06), ('#22c55e', '#22c55e', '#38bdf8', '#f59e0b')[(i * 5 + j * 3) % 4], 'emit', 0)
        for j in range(8):
            box(.028, .006, .05, (.02 + j * .035, -.364, z + .035), '#0d0e10', 'matte', 0)
    for i in range(5):
        c = ('#f59e0b', '#38bdf8', '#ec4899')[i % 3]
        z = 1.7 - i * .29
        tube(spline([(.27, -.37, z), (.33, -.43, z - .08), (.3, -.42, z - .18), (.24, -.37, z - .25)], 6), .008, c, 'soft')


def p_agile():
    box(1.1, .03, .95, (0, 0, .95), '#f5f6f7', 'gloss', .01)
    for z in (.93, 1.89):
        box(1.14, .045, .03, (0, 0, z), '#a9adb1', 'metal', .004)
    for x in (-.56, .56):
        box(.03, .045, .99, (x, 0, .93), '#a9adb1', 'metal', .004)
    rnd = random.Random(4)
    for i in range(3):
        box(.28, .004, .03, (-.36 + i * .36, -.018, 1.78), ('#e2574c', '#f2b13c', '#3dae7c')[i], 'soft', 0)
        for j in range(4 - i):
            box(.12, .006, .12, (-.43 + i * .36 + (j % 2) * .14, -.02, 1.55 - (j // 2) * .17), rnd.choice(('#ffe066', '#ff9ec4', '#9be7ff', '#b6f09c')), 'matte', 0, rot=(0, rnd.uniform(-6, 6), 0))
    for x in (-.18, .18):
        box(.006, .003, .8, (x, -.018, 1.0), '#33363b', 'soft', 0)
    box(.9, .06, .02, (0, -.04, .92), '#a9adb1', 'metal', .003)


def p_hr():
    for i in range(2):
        with at(-.24 + i * .48, 0, 0, s=(1, 1, .8)):
            box(.46, .55, 1.25, c=('#7f94a8', '#e3ded3')[i], f='soft', b=.01)
            for j in range(4):
                box(.42, .012, .28, (0, -.278, .05 + j * .3), ('#8da1b4', '#eeeae1')[i], 'soft', .006)
                box(.12, .02, .015, (0, -.292, .22 + j * .3), '#5b6066', 'metal', .003)
    prop('potted_plant_01', .22, 0, 1.0, h=.42)
    prop('book_encyclopedia_set_01', -.24, 0, 1.0, h=.22)


def p_chairs():
    prop('mid_century_lounge_chair', 0, 0, 0, 0, h=.95)
    prop('side_table_01', .72, .05, 0, h=.5)


def p_synergy():
    # meeting screen with live map
    box(1.1, .05, .66, c='#141518', f='gloss', b=.015, p=(0, 0, 1.55))
    panel(1.05, .61, 'dash', 0, -.027, 1.575)


def p_mentorship():
    box(1.0, .34, 2.0, c='#8a6240@oak_veneer_03:1', f='soft', b=.006)
    rnd = random.Random(8)
    for r_ in range(5):
        box(.92, .02, .34, (0, -.168, .06 + r_ * .385), '#3a281a', 'matte', 0)
        x = -.44
        while x < .4:
            w = rnd.uniform(.025, .05)
            if rnd.random() < .85:
                box(w, .2, rnd.uniform(.2, .3), (x + w / 2, -.11, .06 + r_ * .385), rnd.choice(('#b5443a', '#2f5f8a', '#d9b04a', '#3f7a5a', '#ece6d8', '#5a4a7a', '#c97b3f')), 'matte', .004)
            x += w + .004


def p_talent():
    lathe([(0, 0), (.2, 0), (.2, .04), (.16, .06), (.16, .8), (.2, .84), (.2, .88), (0, .88)], c='#efece6@marble_01:1', f='soft')
    lathe([(0, 0), (.1, 0), (.1, .03), (.03, .06), (.025, .16), (.07, .2), (.13, .34), (.14, .44), (.125, .44), (.11, .35), (0, .24)], (0, 0, .88), '#e0b040', 'metal', 36)
    for s in (-1, 1):
        torus(.07, .012, (s * .15, 0, 1.24), '#e0b040', 'metal', 20, 8, (90, 0, 0))


def p_moonshot():
    cyl(.24, .05, c='#2a2c31', f='gloss')
    lathe([(0, .16), (.09, .16), (.13, .3), (.14, .7), (.12, 1.0), (.07, 1.22), (0, 1.36)], c='#f2f3f4', f='gloss', n=36)
    lathe([(.075, 1.2), (.05, 1.28), (0, 1.365)], c='#e2574c', f='gloss', n=36)
    cyl(.142, .08, (0, 0, .5), '#e2574c', 'gloss', b=0, n=36)
    cyl(.05, .03, (0, -.125, .85), '#3f8fd6', 'gloss', rot=(90, 0, 0))
    for i in range(4):
        with at(0, 0, 0, i * 90 + 45):
            wall([(.1, .34), (.24, .06), (.25, .24), (.12, .55)], .02, (0, -.01, 0), '#e2574c', 'gloss', .006)
    cyl(.05, .12, (0, 0, .05), '#8c9198', 'metal')


def p_aura():
    cyl(.17, .03, c='#c9a24d', f='metal')
    cyl(.012, 1.5, (0, 0, .03), '#c9a24d', 'metal', b=0)
    torus(.27, .022, (0, 0, 1.72), '#ffd98a', 'emit', 48, 12, (90, 0, 0))
    torus(.17, .013, (0, 0, 1.72), '#ffd98a', 'emit', 40, 10, (90, 0, 0))


PROPS = {                                                        # x, y, rz, fn
    'coffee': (-2.78, D - .29, 0, p_coffee), 'fiber': (2.95, D - .38, 0, p_fiber),
    'agile': (-1.72, D - .04, 0, p_agile), 'hr': (2.2, D - .3, 0, p_hr),
    'chairs': (-.3, D - .62, 12, p_chairs), 'synergy': (1.78, D - .03, 0, p_synergy),
    'mentorship': (-3.16, 2.75, 90, p_mentorship), 'talent': (3.05, 2.3, 0, p_talent),
    'moonshot': (.95, D - .4, 0, p_moonshot), 'aura': (-1.12, D - .25, 0, p_aura),
}


# -------------------------------------------------------------------- rooms --

def lamp_light(x, y, z, power, color='#ffe2b8', r=.12):
    l = bpy.data.lights.new('p', 'POINT')
    l.energy, l.color, l.shadow_soft_size = power, lin(color), r
    o = bpy.data.objects.new('p', l)
    o.location = kit._stack[-1] @ Vector((x, y, z))
    bpy.context.scene.collection.objects.link(o)


def pendant(x, y, kind='dome', c='#2b2d31', drop=.75, power=35, tone='#ffdcae'):
    z = H - drop
    cyl(.006, drop, (x, y, z), '#1d1f22', 'soft', b=0, n=8)
    if kind == 'dome':
        lathe([(.03, .16), (.09, .14), (.2, .02), (.205, 0), (.19, .005), (.08, .12), (0, .13)], (x, y, z - .16), c, 'metal' if c != WHITE else 'soft', 36)
        sph(.05, (x, y, z - .12), '#ffe9c4', 'emit', n=16)
    elif kind == 'bulb':
        cyl(.022, .07, (x, y, z - .07), '#b08a45', 'metal', b=0)
        sph(.055, (x, y, z - .13), '#ffdc9a', 'emit', (1, 1, 1.2), n=16)
    elif kind == 'paper':
        sph(.26, (x, y, z - .2), '#fff0d6', 'emit', (1, 1, .82), n=32)
        for i in range(7):
            q = -.75 + i * .25
            torus(.26 * math.sqrt(1 - q * q), .004, (x, y, z - .2 + .213 * q), '#c9b48a', 'matte', 32, 6)
    elif kind == 'rattan':
        for i in range(9):
            q = i / 8
            torus(.09 + .17 * math.sin(q * 1.9), .008, (x, y, z - .02 - q * .3), '#b98a52', 'matte', 32, 6)
        for i in range(16):
            with at(x, y, z, i * 22.5):
                tube(spline([(.09, 0, -.02), (.2, 0, -.1), (.26, 0, -.22), (.25, 0, -.32)], 4), .005, '#b98a52', 'matte')
        sph(.05, (x, y, z - .16), '#ffe2ae', 'emit', n=16)
    elif kind == 'crystal':
        prop('Chandelier_02', x, y, z - .55, h=.8)
    lamp_light(x, y, z - .32, power, tone)


def shell(wallc, floorc, win=(-1.1, 1.1, .85, 2.2), frame='#33363b', mull=3, side=True, base='#ffffff', full=False):
    """Floor, back wall with a real window hole, short side returns."""
    x0, x1, z0, z1 = win
    ext([(-W2 - .2, -1.6), (W2 + .2, -1.6), (W2 + .2, D + .2), (-W2 - .2, D + .2)], .2, (0, 0, -.2), floorc, 'matte', 0, smooth=1)
    with at(0, D, 0):
        box(x0 + W2, .2, TOP, ((x0 - W2) / 2, .1, 0), wallc, 'matte', 0)
        box(W2 - x1, .2, TOP, ((x1 + W2) / 2, .1, 0), wallc, 'matte', 0)
        if z0 > .01:
            box(x1 - x0, .2, z0, ((x0 + x1) / 2, .1, 0), wallc, 'matte', 0)
        box(x1 - x0, .2, TOP - z1, ((x0 + x1) / 2, .1, z1), wallc, 'matte', 0)
        for i in range(mull + 1):
            box(.05, .07, z1 - z0, (x0 + (x1 - x0) * i / mull, .06, z0), frame, 'soft', .004)
        for z in (z0, z1 - .05, z0 + (z1 - z0) * .68):
            box(x1 - x0, .07, .05, ((x0 + x1) / 2, .06, z), frame, 'soft', .004)
        if z0 > .01:
            box(x1 - x0 + .16, .24, .04, ((x0 + x1) / 2, .0, z0 - .03), base, 'soft', .008)
        for a, b_ in ((-W2, x0 if z0 < .1 else 0), (x1 if z0 < .1 else 0, W2)):
            box(b_ - a, .025, .1, ((a + b_) / 2, -.012, 0), base, 'soft', .004)
    if side:
        for s in (-1, 1):
            box(.16, D + .1, TOP, (s * (W2 + .08), D / 2 + .05, 0), wallc, 'matte', 0)
            box(.025, D, .1, (s * (W2 - .012), D / 2, 0), base, 'soft', .004)


def rug(x, y, w, d, c, c2=None, r=.05):
    ext(rrect(w, d, r), .014, (x, y, 0), c, 'matte', .004, 1)
    if c2:
        ext(rrect(w - .16, d - .16, r), .016, (x, y, 0), c2, 'matte', .003, 1)


def plant(x, y, h=1.1, kind='pachira_aquatica_01', rz=0, pot='#e9e6df', n=0):
    """One specimen of the Poly Haven sheet, in a pot."""
    k = .16 + .06 * h
    lathe([(0, 0), (k * .72, 0), (k * .8, .02), (k, k * 1.7), (k * .92, k * 1.7), (k * .88, k * 1.5), (0, k * 1.5)], (x, y, 0), pot, 'soft', 36)
    cyl(k * .88, .01, (x, y, k * 1.48), '#3b2a1e', 'matte', b=0)
    prop(kind, x, y, k * 1.45, rz, h=h * .8, only=(n,))


def frame(x, z, w, h, art, y=D - .02, rim='#2a2c30'):
    box(w + .06, .03, h + .06, (x, y, z), rim, 'soft', .004)
    box(w, .012, h, (x, y - .016, z + .03), '#f6f3ec', 'matte', 0)
    rnd = random.Random(art[0])
    for i, c in enumerate(art[1:]):
        r = min(w, h) * rnd.uniform(.14, .3)
        cyl(r, .004, (x + rnd.uniform(-.22, .22) * w, y - .023 - .001 * i, z + .03 + h * rnd.uniform(.3, .7)), c, 'matte', n=40, b=0, rot=(90, 0, 0))


def neon(pts, c, r=.018, y=D - .05):
    tube([(p[0], y, p[1]) for p in pts], r, c, 'emit', 10)


THEMES = {}


def theme(sky, rot=0, sky_k=1.0, fill=60, tone='#ffffff', exp=.35, bg=None):
    def deco(fn):
        THEMES[fn.__name__] = dict(fn=fn, sky=sky, rot=rot, sky_k=sky_k, fill=fill, tone=tone, exp=exp, bg=bg)
        return fn
    return deco


@theme('canary_wharf', 140, 1.0, 150, '#fff3e2')
def concrete():
    shell('#8f8d89@concrete_wall_008:.35', '#8a8884@concrete_floor_02:.3', frame='#26282c', mull=4, base='#6f6d69@concrete_wall_008:.5')
    for z, r, c in ((2.86, .07, '#a5a9ad'), (2.68, .035, '#9b4a2f')):
        cyl(r, W2 * 2, (-W2, D - .14, z), c, 'metal', n=20, b=0, rot=(0, 90, 0))
        for x in (-3.4, -1.1, 1.1, 3.4):
            cyl(r * 1.25, .06, (x, D - .14, z), '#6d7277', 'metal', n=20, b=.004, rot=(0, 90, 0))
    for x in (-1.55, 0, 1.55):
        pendant(x, 2.3, 'dome', '#2b2d31', .45, 45)
    rug(0, 2.0, 1.15, 2.1, '#5e6369@dirty_carpet:.8')


def concrete_deco():
    prop('steel_frame_shelves_01', -2.65, D - .32, 0, h=1.9)
    prop('cardboard_box_01', 2.87, D - .5, 0, 20, h=.4)
    prop('wooden_crate_01', 2.28, D - .45, 0, -10, h=.42)
    frame(1.91, 1.35, .8, 1.05, ('c', '#e2574c', '#33363b', '#f2b13c'))


@theme('docklands_02', 205, .8, 130)
def startup():
    shell('#eeece6@painted_plaster_wall:.5:.4', '#c9a576@laminate_floor_02:.42', frame='#f4f3f0', mull=3)
    rug(0, 2.0, 1.15, 2.1, '#dfe3e8@denim_fabric_04:1.6', '#5b8fc7@denim_fabric_04:1.6')
    for x in (-1.55, 0, 1.55):
        pendant(x, 2.3, 'dome', WHITE, .42, 45, '#fff0da')
    plant(1.43, D - .35, 1.25, 'pachira_aquatica_01')


def startup_deco():
    frame(-2.46, 1.3, .62, .85, ('a', '#f2b13c', '#e2574c'), rim=WHITE)
    frame(-1.84, 1.3, .62, .85, ('b', '#3dae7c', '#3f8fd6'), rim=WHITE)
    prop('modern_wooden_cabinet', 2.5, D - .32, 0, h=.75)
    prop('ceramic_vase_01', 2.28, D - .3, .75, h=.3)


@theme('roof_garden', 137, .8, 160, '#fff6e6')
def jungle():
    shell('#e6e2d8@painted_plaster_wall:.5:.5', '#ab6a48@terracotta_floor_tiles:.5', frame='#6b4a30@wood_planks:1', mull=3, base='#6b4a30@wood_planks:1')
    real.leaves([(x, D - .06, z, .34, .13, .3) for x in (-3.15, -2.8, -2.45, -2.1, -1.75, -1.4) for z in (2.0, 2.4, 2.8)], 5200, .075, '#3c6b2c', 3, .5)
    real.leaves([(x, D - .06, z, .34, .13, .3) for x in (3.15, 2.8, 2.45, 2.1, 1.75, 1.4) for z in (2.0, 2.4, 2.8)], 5200, .07, '#4b7a33', 5, .5)
    rnd = random.Random(2)
    for i in range(16):
        x = rnd.uniform(-1.1, 1.1)
        real.leaves([(x, D - .12, 2.5 - k * .12, .07, .06, .07) for k in range(rnd.randint(2, 6))], 60, .04, '#5a8a3a', i, .4)
    plant(-2.98, 3.6, 1.3, 'pachira_aquatica_01')
    plant(2.98, 1.0, 1.1, 'calathea_orbifolia_01')
    plant(-2.98, .7, .9, 'anthurium_botany_01')
    plant(1.36, D - .4, .9, 'calathea_orbifolia_01', 40)
    rug(0, 2.0, 1.15, 2.1, '#c9ad7a@denim_fabric_04:1.6')
    for x in (-1.55, 0, 1.55):
        pendant(x, 2.3, 'rattan', drop=.35, power=42, tone='#ffdca6')


def jungle_deco():
    prop('wicker_basket_01', 2.43, D - .4, 0, h=.45)
    plant(-1.91, D - .4, 1.0, 'fern_02')
    plant(2.9, D - .5, 1.5, 'pachira_aquatica_01', 90)
    prop('GreenChair_01', -2.5, D - .6, 0, 15, h=.95)


@theme('venice_sunset', 215, 1.5, 110, '#ffc890')
def sunset():
    shell('#a3593f@brick_wall_006:.5', '#7a4a2c@wood_floor:.45', win=(-1.15, 1.15, .6, 2.25), frame='#2a2523', mull=4, base='#3a2a20')
    rug(0, 2.0, 1.15, 2.1, '#8a3b2c@denim_fabric_04:1.6', '#c9864a@denim_fabric_04:1.6')
    for i, x in enumerate((-2.2, -1.1, 0, 1.1, 2.2)):
        pendant(x, 2.4 + .3 * (i % 2), 'bulb', drop=.4 + .16 * (i % 2), power=30, tone='#ffb468')
    plant(1.43, D - .35, 1.2, 'pachira_aquatica_01')


def sunset_deco():
    prop('Sofa_01', 2.35, D - .55, 0, 0, h=.8)
    prop('vintage_cabinet_01', -2.65, D - .32, 0, h=1.2)
    prop('Ukulele_01', -1.76, D - .2, 0, h=.75)


@theme('shanghai_bund', 208, .8, 70, '#a99bff', .8)
def neon_():
    shell('#2a2636@painted_plaster_wall:.5:.4', '#23222c@granite_tile:.45', win=(-1.15, 1.15, .6, 2.25), frame='#14131a', mull=4, base='#14131a')
    for z, c in ((2.86, '#ff3fb4'), (.12, '#25d9ff')):
        neon([(-W2 + .05, z), (W2 - .05, z)], c)
    for s, c in ((-1, '#8a5cff'), (1, '#25d9ff')):
        tube([(s * (W2 - .06), .1, 2.86), (s * (W2 - .06), D - .1, 2.86)], .018, c, 'emit', 10)
    rug(0, 2.0, 1.15, 2.1, '#5a2a86@dirty_carpet:.8', '#2c2140@dirty_carpet:.8')
    lamp_light(-2.5, 2.6, 2.6, 60, '#ff4fc0', .3)
    lamp_light(2.5, 2.6, 2.6, 60, '#38c8ff', .3)
    lamp_light(0, 1.0, 2.7, 60, '#b79bff', .3)


neon_.__name__ = 'neon'
THEMES['neon'] = THEMES.pop('neon_')


def arcade(c, c2):
    wall([(-.35, 0), (.35, 0), (.35, 1.75), (.0, 1.8), (-.22, 1.62), (-.2, 1.45), (-.08, 1.38), (-.2, .98), (-.42, .92), (-.4, .8), (-.35, .78)], .62, (0, .31, 0), c, 'gloss', .012, 2, rz=0)


def neon_deco():
    for x, c, k in ((-2.85, '#6d28d9', 'term'), (-2.1, '#be185d', 'dash')):
        with at(x, D - .42, 0):
            box(.66, .7, 1.75, c=c, f='gloss', b=.02, seg=3)
            box(.58, .05, .5, (0, -.36, 1.05), '#0c0c10', 'gloss', .01)
            panel(.52, .42, k, 0, -.388, 1.09)
            box(.6, .3, .07, (0, -.44, .86), '#1b1a22', 'gloss', .015)
            for i in range(3):
                cyl(.02, .03, (.04 + i * .07, -.48, .925), ('#ffd23f', '#ff3fb4', '#25d9ff')[i], 'emit', b=.004)
            cyl(.008, .09, (-.16, -.48, .92), '#d9dde2', 'metal', b=0)
            sph(.025, (-.16, -.48, 1.02), '#ff3b3b', 'gloss')
            box(.6, .03, .2, (0, -.36, 1.56), ('#ffd23f', '#25d9ff')[k == 'dash'], 'emit', .008)
    neon([(2.3 + .3 * math.cos(a * math.pi / 20), 1.75 + .3 * math.sin(a * math.pi / 20)) for a in range(41)], '#25d9ff')
    neon([(2.2, 1.6), (2.2, 1.9), (2.48, 1.75), (2.2, 1.6)], '#ff3fb4')


@theme('studio_garden', 108, .8, 140, '#fff2e0')
def zen():
    shell('#e9e4d8@painted_plaster_wall:.45:.5', '#bfa67c@bamboo_veneer:.6', win=(-1.2, 1.2, .5, 2.2), frame='#7a5a3a@japanese_cedar_planks:1', mull=4, base='#7a5a3a@japanese_cedar_planks:1')
    for s in (-1, 1):
        for i in range(12):
            box(.05, .05, H - .1, (s * (1.42 + i * .17), D - .03, .1), '#7a5a3e@japanese_cedar_planks:1:.7', 'soft', .006)
    for i in range(2):
        box(.7, 1.71, .03, (-.35 + i * .7, 2.0, 0), '#b9ab72@denim_fabric_04:1.6', 'matte', .006)
        box(.05, 1.71, .032, (-.7 + i * .7, 2.0, 0), '#38442f', 'matte', 0)
    box(.05, 1.71, .032, (.7, 2.0, 0), '#38442f', 'matte', 0)
    for x in (-1.6, 0, 1.6):
        pendant(x, 2.3, 'paper', drop=.35, power=40, tone='#ffdfae')
    prop('wooden_lantern_01', 1.4, D - .4, 0, h=.45)


def zen_deco():
    prop('chinese_tea_table', -2.43, D - .7, 0, h=.36)
    prop('tea_set_01', -2.43, D - .7, .36, h=.16)
    prop('chinese_screen_panels', 2.35, D - .4, 0, h=1.75)
    ext(rrect(.9, .7, .1), .12, (-1.62, D - .5, 0), '#cfc8b8@gravel_floor_02:1', 'matte', .01)
    ico(.17, (-1.75, D - .5, .16), '#77746c@rock_face_03:1', 'matte', (1.2, 1, .7), 3, noise=.12)
    plant(-1.47, D - .4, .7, 'fern_02')


@theme('ballroom', 232, .7, 190, '#ffdca0', .6, 'shanghai_bund')
def gold():
    shell('#6b4630@dark_paneled_wood:.5', '#3a332d@marble_tiles:.45', win=(-1.1, 1.1, .6, 2.25), frame='#c9a24d', mull=3, base='#c9a24d')
    for s in (-1, 1):
        for x in (1.32, 2.25, 3.2):
            box(.14, .1, H, (s * x, D - .04, 0), '#5a3a26@dark_paneled_wood:1', 'soft', .01)
            box(.16, .12, .08, (s * x, D - .05, 2.8), '#c9a24d', 'metal', .01)
            box(.16, .12, .12, (s * x, D - .05, 0), '#c9a24d', 'metal', .01)
    box(W2 * 2, .05, .03, (0, D - .03, 2.72), '#c9a24d', 'metal', .004)
    rug(0, 2.0, 1.15, 2.1, '#c9a24d@denim_fabric_04:1.6', '#5a1f24@denim_fabric_04:1.6')
    prop('Chandelier_01', 0, 2.2, 1.95, h=.7)
    lamp_light(0, 2.2, 2.0, 90, '#ffd08a', .25)
    for s in (-1, 1):
        lamp_light(s * 2.2, 2.4, 2.5, 40, '#ffd08a', .2)
        for x in (1.78,):
            box(.05, .06, .3, (s * x, D - .04, 1.75), '#c9a24d', 'metal', .01)
            sph(.07, (s * x, D - .1, 2.1), '#ffe2a8', 'emit', n=20)


def gold_deco():
    prop('modern_arm_chair_01', -2.65, D - .65, 0, 15, h=.85)
    prop('vintage_grandfather_clock_01', 2.68, D - .3, 0, h=2.1)
    prop('marble_bust_01', -1.73, D - .35, .9, h=.55)
    lathe([(0, 0), (.2, 0), (.2, .05), (.15, .08), (.15, .82), (.2, .86), (.2, .9), (0, .9)], (-1.73, D - .35, 0), '#efece6@marble_01:1', 'soft')
    prop('brass_vase_01', 1.76, D - .3, 0, h=.7)


@theme('canary_wharf', 118, .9, 130, '#dcecff', .3)
def diamond():
    shell('#e9edf2@marble_01:.35', '#dfe3e8@marble_01:.4', win=(-2.3, 2.3, .06, 2.45), frame='#c7ccd2', mull=6, base='#c7ccd2')
    rug(0, 2.0, 1.15, 2.1, '#c9d6e6@denim_fabric_04:1.6', '#8fb0d6@denim_fabric_04:1.6')
    for x in (-1.5, 0, 1.5):
        with at(x, 2.4, -.25):
            torus(.34, .02, (0, 0, 2.55 + .1 * (x == 0)), '#eaf4ff', 'emit', 60, 10)
            for a in range(3):
                tube([(.34 * math.cos(a * 2.09), .34 * math.sin(a * 2.09), 2.55), (0, 0, H)], .003, '#c7ccd2', 'metal', 6)
            lamp_light(0, 0, 2.4, 40, '#eaf4ff', .4)


def diamond_deco():
    for x, y, h, c in ((-2.9, D - .45, 1.25, '#bfe3ff'), (2.95, D - .45, 1.5, '#d9c8ff')):
        cyl(.24, .5, (x, y, 0), '#f3f5f7@marble_01:1', 'soft')
        for i in range(5):
            a = i * 1.26
            with at(x + .07 * math.cos(a), y + .07 * math.sin(a), .5, i * 70, rx=9 + 4 * i):
                cyl(.055, (h - .5) * (1 - i * .13), c=c, f='win', r2=.04, n=6, b=0)
                cyl(.04, .08, (0, 0, (h - .5) * (1 - i * .13)), c, 'win', r2=.001, n=6, b=0)
    prop('sofa_03', 1.69, D - .8, 0, 0, h=.75)
    plant(-1.98, D - .45, 1.3, 'pachira_aquatica_01')


# ----------------------------------------------------------------- pipeline --

def camera_(c=CAM, res=RES, scale=1.0):
    s = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.sensor_fit = 'VERTICAL'
    cam.angle = R(c['fov'])
    cam.clip_end = 500
    o = bpy.data.objects.new('cam', cam)
    s.collection.objects.link(o)
    p, t = R(c['pitch']), Vector(c['tgt'])
    o.location = t + Vector((0, -math.cos(p), math.sin(p))) * c['dist']
    o.rotation_euler = (math.pi / 2 - p, 0, 0)
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = round(res[0] * scale / 2) * 2, round(res[1] * scale / 2) * 2
    bpy.context.view_layer.update()
    return o


def backdrop(slug, rot, k, w=9.0, hgt=5.2, fov=58):
    """Perspective crop of a panorama behind the window so that its horizon sits at eye level."""
    im = bpy.data.images.load(real.hdri(slug, '4k'))
    W, H_ = im.size
    a = np.empty(W * H_ * 4, dtype='float32')
    im.pixels.foreach_get(a)
    a = a.reshape(H_, W, 4)[..., :3]
    nw, nh = 1100, int(1100 * hgt / w)
    f = .5 * nw / math.tan(R(fov) / 2)
    xs, ys = np.meshgrid((np.arange(nw) - nw / 2) / f, (np.arange(nh) - nh * .3) / f)
    lon = np.arctan(xs) + R(rot)
    lat = np.arctan(ys / np.sqrt(1 + xs * xs))
    out = a[np.clip(((lat / math.pi + .5) * H_).astype(int), 0, H_ - 1), ((lon / (2 * math.pi)) % 1 * W).astype(int) % W]
    out = out / np.percentile(out.mean(2), 85) * .8
    out = np.clip(out / (1 + out * .35), 0, 1) ** (1 / 2.2)
    p = f'{SCR}/view-{slug}-{os.getpid()}.png'
    Image.fromarray((out[::-1] * 255).astype('uint8')).save(p)
    m = bpy.data.materials.new('view')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    t, e, o_, uv = (N.new('ShaderNode' + n) for n in ('TexImage', 'Emission', 'OutputMaterial', 'UVMap'))
    t.image = bpy.data.images.load(p)
    e.inputs[1].default_value = k
    L.new(uv.outputs[0], t.inputs[0])
    L.new(t.outputs[0], e.inputs[0])
    L.new(e.outputs[0], o_.inputs[0])
    y, z0 = D + 1.6, -1.9
    me = bpy.data.meshes.new('view')
    me.from_pydata([(-w / 2, y, z0), (w / 2, y, z0), (w / 2, y, z0 + hgt), (-w / 2, y, z0 + hgt)], [], [(0, 1, 2, 3)])
    u = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[i].uv = c
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('view', me))


def lights(t):
    real.sky(t['sky'], t['sky_k'], t['rot'])
    backdrop(t['bg'] or t['sky'], t['rot'], {'neon': .9, 'gold': .9}.get(t['fn'].__name__.strip('_'), 1.5))
    os.environ['ISV_EXP'] = str(t['exp'])
    e = t['fill']
    for x in (-2.6, 2.6):
        area((x * .7, 1.2, 4.6), (x * .7, 2.6, 0), 2.2, e * .55, t['tone'])
    area((-1.5, -4.0, 4.0), (0, 2.4, .8), 3.0, e * .8, t['tone'])
    for o in bpy.context.scene.objects:
        if o.type == 'LIGHT':
            o.visible_camera = False
            o.visible_glossy = o.data.type != 'AREA'


def begin(name):
    reset()
    _lib.clear()
    real.REAL, real.DUSK = True, False
    city.DEPTH = DEPTH
    t = THEMES[name]
    t['fn']()
    take('room')
    return t


def deco(name):
    globals()[f'{name}_deco']()


def cut(base, zbase, objs, off, tag, outdir, samples, z=True):
    """Render `objs` visible instead of `off`; return feathered RGBA crop + depth."""
    s = bpy.context.scene
    W, H_ = s.render.resolution_x, s.render.resolution_y
    show(off, False)
    show(objs, True)
    lo, hi = bounds([o for o in objs if o.type == 'MESH'])
    pts = [(x, y, z_) for x in (lo.x - .25, hi.x + .25) for y in (lo.y - .35, hi.y + .25) for z_ in (max(0, lo.z), hi.z)]
    q = [project(s.camera, Vector(p)) for p in pts]
    pad = .012
    a = [max(0, min(v[0] for v in q) - pad), min(1, max(v[0] for v in q) + pad), max(0, min(v[1] for v in q) - pad), min(1, max(v[1] for v in q) + pad)]
    x0, x1, y0, y1 = int(a[0] * W) & ~1, min(W, (int(a[1] * W) + 2) & ~1), int(a[2] * H_) & ~1, min(H_, (int(a[3] * H_) + 2) & ~1)
    b = (x0 / W, x1 / W, y0 / H_, y1 / H_)
    p = f'{outdir}/{tag}.png'
    shoot(p, samples, b)
    zc = depth_shot(p.replace('.png', '-z.png'), b)
    show(objs, False)
    show(off, True)
    im = Image.open(p).convert('RGB')
    left, top = x0, H_ - y1
    im = im.crop((0, 0, min(im.width, W - left), min(im.height, H_ - top)))
    ref = base.crop((left, top, left + im.width, top + im.height))
    d = np.abs(np.asarray(im, dtype='float32') - np.asarray(ref, dtype='float32')).max(2)
    zr = zbase[top // 2:top // 2 + im.height // 2, left // 2:left // 2 + im.width // 2].astype('float32')
    zd = np.abs(zc[:zr.shape[0], :zr.shape[1]].astype('float32') - zr)
    zm = Image.fromarray(np.clip(zd * 90, 0, 255).astype('uint8')).resize(im.size, Image.BILINEAR)
    m = Image.fromarray(np.clip((np.asarray(Image.fromarray(d.astype('uint8')).filter(ImageFilter.GaussianBlur(2)), dtype='float32') - 5) * 24, 0, 255).astype('uint8'))
    m = ImageChops.lighter(m, zm.filter(ImageFilter.MaxFilter(3)))
    m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.3))
    f = Image.new('L', im.size, 0)
    ImageDraw.Draw(f).rectangle((4, 4, im.width - 5, im.height - 5), fill=255)
    im.putalpha(ImageChops.multiply(m, f.filter(ImageFilter.GaussianBlur(2))))
    return left, top, im, zc


def pack(items, name, width):
    """items: [(key, left, top, im, zc)] -> two sheets + meta."""
    x = y = rowh = 0
    pos, meta = {}, {}
    items = sorted(items, key=lambda i: -i[3].height)
    width = max(width, max(i[3].width for i in items)) & ~3
    for k, l, t, im, zc in items:
        if x + im.width > width:
            x, y, rowh = 0, y + rowh + 4, 0
        pos[k] = (x, y)
        x += im.width + 4
        rowh = max(rowh, im.height)
    big = Image.new('RGBA', (width, y + rowh), (0, 0, 0, 0))
    zb = Image.new('RGBA', (width // 2, (y + rowh) // 2), (0, 0, 0, 0))
    for k, l, t, im, zc in items:
        big.paste(im, pos[k])
        z = Image.fromarray(zc[:im.height // 2, :im.width // 2]).convert('RGB')
        z.putalpha(im.getchannel('A').resize(z.size, Image.BILINEAR).point(lambda v: 255 if v > 110 else 0))
        zb.paste(z, (pos[k][0] // 2, pos[k][1] // 2))
        meta[k] = [*pos[k], im.width, im.height, l, t]
    big.save(f'{OUT}/{name}.webp', quality=82, method=6)
    zb.save(f'{OUT}/{name}-z.webp', quality=90, method=6)
    return meta


def save_base(name, outdir, samples):
    p = f'{outdir}/{name}.png'
    shoot(p, samples)
    z = depth_shot(p.replace('.png', '-z.png'))
    im = Image.open(p).convert('RGB')
    im.save(f'{OUT}/{name}.webp', quality=82, method=6)
    Image.fromarray(z).save(f'{OUT}/{name}-z.webp', quality=90, method=6)
    return im, z


def floor(name, outdir, scale=1.0, samples=64):
    t0 = time.time()
    t = begin(name)
    G = {}
    with group(G, 'deco'):
        deco(name)
    for k in ('basic', 'standing', 'dual', 'corner'):
        for i, (x, y, rz) in enumerate(SLOTS):
            with group(G, (k, i)), at(x, y, 0, rz):
                station(k)
    for k, (x, y, rz, fn) in PROPS.items():
        with group(G, k), at(x, y, 0, rz):
            fn()
    lights(t)
    camera_(scale=scale)
    for k, o in G.items():
        show(o, k == 'deco')
    if os.environ.get('PREVIEW'):
        for i, k in enumerate(('basic', 'standing', 'dual', 'corner')):
            show(G[k, i], True)
        if os.environ['PREVIEW'] == '2':
            show(G['deco'], False)
            for k in PROPS:
                show(G[k], True)
        shoot(f'{outdir}/pv-{name}{os.environ["PREVIEW"]}.png', samples)
        print('PV', name, round(time.time() - t0), 's')
        return
    base, z = save_base(f'{name}', outdir, samples)                 # upper floors
    show(G['deco'], False)
    gbase, gz = save_base(f'{name}-ground', outdir, samples)        # ground floor, upgrades fill it
    print('BASES', name, round(time.time() - t0), 's', flush=True)
    items = []
    for k in ('basic', 'standing', 'dual', 'corner'):
        for i in range(4):
            items.append((f'{k}{i}', *cut(gbase, gz, G[k, i], [], f'{name}-{k}{i}', outdir, samples * 3 // 4)))
    desks = pack(items, f'{name}-desks', 1400)
    items = [(k, *cut(gbase, gz, G[k], [], f'{name}-{k}', outdir, samples * 3 // 4)) for k in PROPS]
    perks = pack(items, f'{name}-perks', 1400)
    s = bpy.context.scene.render
    json.dump(dict(w=s.resolution_x, h=s.resolution_y, desks=desks, perks=perks), open(f'{OUT}/{name}.json', 'w'), separators=(',', ':'))
    print('DONE', name, round(time.time() - t0), 's', flush=True)


SCAM = dict(pitch=13, dist=12.6, fov=9.7, tgt=(0, 2.4, 1.02))
FCAM = dict(pitch=17, dist=9.2, fov=17.5, tgt=(.25, 1.9, 1.0))
FSLOT = (0, 2.0, 20)


def lobby():
    with at(0, 1.9, 0, 180):                                    # reception counter
        box(1.9, .55, 1.02, c='#e9e6df@white_oak_veneer:.8', f='soft', b=.02)
        box(2.0, .62, .05, (0, 0, 1.02), '#33353a@marble_01:1', 'soft', .01)
        box(1.7, .02, .7, (0, -.285, .15), '#c9a576@oak_veneer_01:1', 'soft', .005)
    monitor(.5, 2.0, 1.07, 0, .46, 'dash', '#d5d8dc')
    prop('ceramic_vase_02', -.6, 1.9, 1.07, h=.3)
    prop('sofa_02', -2.25, 2.7, 0, 25, h=.8)
    prop('modern_coffee_table_01', -1.75, 1.75, 0, 20, h=.36)
    prop('modern_arm_chair_01', 2.2, 2.7, 0, -30, h=.85)
    plant(2.95, 3.6, 1.6, 'pachira_aquatica_01')
    plant(-2.95, 3.8, 1.4, 'pachira_aquatica_01', 60)
    plant(1.6, 3.9, 1.0, 'anthurium_botany_01')


def staff():
    with at(-2.4, 3.95, 0):
        p_coffee()
    with at(-1.5, 3.95, 0):
        box(.72, .68, 1.85, c='#d9534a', f='gloss', b=.05, seg=4)
        box(.03, .04, .5, (.28, -.36, 1.15), '#d5d8dc', 'metal', .01)
        box(.7, .01, .012, (0, -.342, .72), '#8f2b25', 'soft', 0)
    prop('round_wooden_table_01', .1, 2.2, 0, h=.74)
    mug(.0, 2.1, .74, '#3f8fd6')
    mug(.3, 2.3, .74, '#f2b13c')
    prop('croissant', .12, 2.0, .74, h=.05)
    for x, y in ((-.75, 2.1), (.95, 2.3)):
        prop('wooden_stool_01', x, y, 0, h=.5)
    prop('sofa_03', 2.2, 3.3, 0, -20, h=.75)
    prop('television_02', 1.9, D - .3, 0, h=.5) if False else None
    with at(2.95, 2.0, 0, -35):                                  # arcade / foosball corner
        prop('coffee_table_round_01', 0, 0, 0, h=.4)
    plant(1.35, 3.9, 1.2, 'pachira_aquatica_01')
    plant(-3.0, 2.6, .9, 'calathea_orbifolia_01')


def strip(kind, name, outdir, scale=1.0, samples=64):
    t = begin(name)
    globals()[kind]()
    take(kind)
    lights(t)
    camera_(SCAM, STRIP, scale)
    p = f'{outdir}/{kind}-{name}.png'
    shoot(p, samples)
    Image.open(p).convert('RGB').save(f'{OUT}/{kind}-{name}.webp', quality=80, method=6)


def outdoor(sky, rot, k, sun, exp):
    reset()
    _lib.clear()
    real.REAL, real.DUSK = True, sun is None
    real.sky(sky, k, rot)
    os.environ['ISV_EXP'] = str(exp)
    if sun:
        l = bpy.data.lights.new('sun', 'SUN')
        l.energy, l.color, l.angle = sun, lin('#fff0d8'), .01
        o = bpy.data.objects.new('sun', l)
        o.rotation_euler = (R(48), 0, R(-40))
        bpy.context.scene.collection.objects.link(o)


def roof(kind, outdir, scale=1.0, samples=64):
    """Rooftop terrace strip (day / night)."""
    night = kind == 'night'
    outdoor('shanghai_bund' if night else 'docklands_02', 200, .7 if night else .9, None if night else 3.6, .7 if night else .1)
    ext([(-6, -2), (6, -2), (6, 5), (-6, 5)], .2, (0, 0, -.2), '#8b8985@concrete_pavers_02:.5', 'matte', 0)
    box(12, .25, .75, (0, 5, 0), '#a49f95@concrete_wall_008:.4', 'matte', .01)
    box(12.1, .34, .06, (0, 5, .75), '#7c7a76@concrete_wall_008:.4', 'matte', .01)
    ext([(-2.1, .7), (1.2, .7), (1.2, 3.6), (-2.1, 3.6)], .06, (0, 0, 0), '#9a7350@wood_floor_deck:.6', 'matte', .01)
    prop('exterior_aircon_unit', -2.9, 3.4, 0, h=.95)
    with at(2.9, 3.4, 0):
        for i in range(2):
            with at(-.85 + i * 1.25, -.2, .25, rx=28):
                box(1.15, .04, .8, (0, 0, 0), '#c9ccd0', 'metal', .005, rot=(-90, 0, 0)) if False else None
                box(1.15, 1.0, .04, (0, 0, 0), '#16264a', 'gloss', .004)
                for q in range(5):
                    box(.008, 1.0, .044, (-.46 + q * .23, 0, 0), '#d5d8dc', 'metal', 0)
            box(.05, .05, .5, (-.85 + i * 1.25, .2, 0), '#9aa0a6', 'metal', 0)
    prop('outdoor_table_chair_set_01', -.45, 2.0, .06, 15, h=.95)
    plant(-1.85, 3.3, 1.2, 'pachira_aquatica_01')
    plant(.95, 3.3, 1.0, 'calathea_orbifolia_01')
    with at(1.75, 4.2, 0):
        cyl(.03, 1.0, c='#9aa0a6', f='metal', b=0)
        lathe([(0, 0), (.13, .03), (.25, .1), (.31, .17), (.29, .17), (.24, .12), (.13, .05), (0, .02)], (0, 0, 1.0), '#eef0f2', 'soft', 36, (55, 0, 20))
    for i in range(3):                                           # festoon lights
        a, b_ = Vector((-3.3 + i * 2.2, 4.6, 1.75)), Vector((-1.1 + i * 2.2, 4.6, 1.75))
        pts = [a.lerp(b_, k / 10) - Vector((0, 0, .32 * math.sin(math.pi * k / 10))) for k in range(11)]
        tube([tuple(p) for p in pts], .008, '#22242a', 'soft', 6)
        for k in (1, 3, 5, 7, 9):
            sph(.045, tuple(pts[k] - Vector((0, 0, .06))), '#ffdf9e', 'emit', n=12)
            if night:
                lamp_light(*(pts[k] - Vector((0, .1, .1))), 5, '#ffc46b', .05)
    for x in (-3.3, -1.1, 1.1, 3.3):
        cyl(.02, 1.8, (x, 4.6, 0), '#33363b', 'metal', b=0)
    take('roof')
    backdrop('shanghai_bund' if night else 'docklands_02', 208 if night else 205, .8 if night else 1.1, 14, 8, 75)
    bpy.data.objects['view'].location = (0, 2.0, -.55 if night else -.35)
    camera_(dict(pitch=11, dist=12.6, fov=9.7, tgt=(0, 2.4, .95)), STRIP, scale)
    p = f'{outdir}/roof-{kind}.png'
    shoot(p, samples)
    Image.open(p).convert('RGB').save(f'{OUT}/roof-{kind}.webp', quality=80, method=6)


def works_(outdir, scale=1.0, samples=64):
    t = THEMES['concrete']
    reset()
    _lib.clear()
    real.REAL, real.DUSK = True, False
    shell('#a19d96@concrete_wall_004:.4', '#8a857c@concrete_floor_worn_001:.4', frame='#8b6a45@wood_planks:1', mull=1)
    for x in (-2.7, -1.6, 1.5, 2.6):                             # scaffolding
        for y in (3.4, 4.1):
            cyl(.024, 4, (x, y, 0), '#b9bdc2', 'metal', b=0, n=14)
    for x in (-2.15, 2.05):
        for z in (.95, 1.75):
            for y in (3.4, 4.1):
                cyl(.02, 1.2, (x - .6, y, z), '#b9bdc2', 'metal', b=0, n=12, rot=(0, 90, 0))
        box(1.2, .7, .04, (x, 3.75, 1.0), '#b08655@wood_planks:.9', 'matte', .004)
    prop('cement_bag', -.6, 3.0, 0, 20, h=.18)
    prop('cement_bag', -.35, 3.15, 0, -30, h=.18)
    prop('wooden_ladder', .55, 4.1, 0, 0, h=1.9)
    prop('tool_cart', 1.3, 2.4, 0, -20, h=.85)
    prop('wooden_bucket_01', -1.3, 2.2, 0, h=.32)
    for x, y in ((-2.4, 1.9), (2.4, 1.7), (.3, 1.9)):
        cyl(.15, .5, (x, y, .03), '#ef6a1a', 'soft', r2=.02, b=0, n=24)
        box(.36, .36, .03, (x, y, 0), '#ef6a1a', 'soft', .01)
        cyl(.107, .1, (x, y, .2), '#f7f5ef', 'soft', r2=.084, b=0, n=24)
    box(1.5, .04, .22, (-1.05, 1.5, .55), '#f2b13c', 'soft', .005)
    for i in range(5):
        wall([(-.05, 0), (.07, 0), (.17, .22), (.05, .22)], .045, (-1.65 + i * .29, 1.478, .55), '#1d1f23', 'soft', 0)
    for x in (-1.65, -.45):
        box(.05, .3, .8, (x, 1.5, 0), '#b9bdc2', 'metal', .004)
    take('w')
    lights(t)
    camera_(SCAM, STRIP, scale)
    p = f'{outdir}/construction.png'
    shoot(p, samples)
    Image.open(p).convert('RGB').save(f'{OUT}/construction.webp', quality=80, method=6)


def orbital():
    PN = '#e6e9ee'
    shell(PN, '#9aa3b0@rubber_tiles:.5:.35', win=(-2.4, 2.4, .5, 2.35), frame='#cfd5dd', mull=3, base='#aeb7c4')
    for s_ in (-1, 1):
        for i in range(4):
            box(.05, 1.0, .9, (s_ * (W2 - .02), .5 + i * 1.08, .25), '#f4f6f9', 'gloss', .03, 3)
            box(.05, 1.0, .9, (s_ * (W2 - .02), .5 + i * 1.08, 1.22), '#dfe4ea', 'gloss', .03, 3)
        tube([(s_ * (W2 - .08), .1, 1.18), (s_ * (W2 - .08), D, 1.18)], .015, '#5cd0ff', 'emit')
    tube([(-W2, D - .05, .42), (W2, D - .05, .42)], .015, '#5cd0ff', 'emit')
    sph(.24, (1.9, 3.3, 1.35), '#7fdcff', 'emit', n=32)          # benevolent core
    for r_, a in ((.34, 20), (.42, -35)):
        torus(r_, .014, (1.9, 3.3, 1.35), '#dfe4ea', 'metal', 48, 10, (70, a, 0))
    lathe([(0, 0), (.26, 0), (.26, .06), (.14, .12), (.12, .75), (.2, .85), (0, .85)], (1.9, 3.3, 0), PN, 'gloss', 40)
    lamp_light(1.9, 3.0, 1.4, 30, '#7fdcff', .2)
    lamp_light(-1.5, 1.6, 2.5, 60, '#eaf4ff', .4)
    lamp_light(1.5, 1.6, 2.5, 60, '#eaf4ff', .4)


def earth():
    W, H_ = 1400, 800
    rnd = np.random.default_rng(3)
    im = np.zeros((H_, W, 3), dtype='float32')
    st = rnd.random((H_, W)) > .9988
    im[st] = rnd.uniform(.3, 1, (st.sum(), 1))
    yy, xx = np.mgrid[0:H_, 0:W].astype('float32')
    cx, cy, r_ = 760, 1090, 760
    dx, dy = (xx - cx) / r_, (cy - yy) / r_
    q = dx * dx + dy * dy
    zz = np.sqrt(np.clip(1 - q, 0, 1))

    def fbm(sx, sy, seed):
        o = 0
        g = np.random.default_rng(seed)
        for i, k in enumerate((5, 11, 23, 47, 95, 190)):
            a = Image.fromarray((g.random((k, k * 2)) * 255).astype('uint8')).resize((W, H_), Image.BICUBIC)
            o = o + np.asarray(a, dtype='float32') / 255 * .55 ** i
        o = (o - o.min()) / (o.max() - o.min())
        u = np.clip(((np.arctan2(dx, zz + .02) / math.pi + .5) * W * sx), 0, W - 1).astype(int)
        v = np.clip((np.arcsin(np.clip(dy, -1, 1)) / math.pi + .5) * H_ * sy, 0, H_ - 1).astype(int)
        return o[v, u]
    land, cl = fbm(1, 1, 7), fbm(1, 1, 12)
    sea = np.array([.02, .10, .26])
    gr = np.array([.16, .24, .09]) * (1 - cl[..., None] * .3) + np.array([.22, .16, .07]) * np.clip(land[..., None] * 3 - 1.7, 0, 1)
    c = np.where(land[..., None] > .54, gr, sea)
    k = np.clip((cl - .52) * 5, 0, 1)[..., None]
    c = c * (1 - k) + .92 * k
    lit = np.clip(dx * -.35 + dy * .55 + zz * .75, 0, 1)[..., None]
    c = c * (.05 + 1.15 * lit) + np.array([.25, .5, 1]) * ((1 - zz) ** 3)[..., None] * .8 * lit
    m = np.clip((1 - np.sqrt(q)) * r_ / 1.6, 0, 1)[..., None]
    glow = np.clip(1 - (np.sqrt(q) - 1) * 16, 0, 1)[..., None] ** 2.5 * np.array([.25, .55, 1.0]) * .8
    out = np.clip((im + glow) * (1 - m) + c * m, 0, 1) ** (1 / 2.2)
    p = f'{SCR}/earth.png'
    Image.fromarray((out * 255).astype('uint8')).save(p)
    return p


def founder(stage, outdir, scale=1.0, samples=64):
    name = ('concrete', 'sunset', 'diamond', 'orbital')[stage]
    if stage == 3:
        THEMES['orbital'] = dict(fn=orbital, sky='studio_small_08', rot=0, sky_k=.35, fill=70, tone='#dcecff', exp=.3, bg=None)
    t = begin(name)
    x, y, rz = FSLOT
    with at(x, y, 0, rz):
        station(('basic', 'dual', 'corner', 'corner')[stage], True)
    if stage == 0:
        prop('tool_cart', -1.75, D - .5, 0, 15, h=.9)
        prop('cardboard_box_01', 1.7, D - .5, 0, 20, h=.42)
        prop('cardboard_box_01', 1.75, D - .52, .42, -10, h=.36)
        prop('old_tyre', 2.35, D - .5, 0, h=.55)
        prop('ladder_sectioned_01', 1.35, D - .15, 0, h=2.0)
    elif stage == 1:
        prop('Sofa_01', -1.7, D - .6, 0, 0, h=.8)
        plant(1.75, D - .6, 1.4, 'pachira_aquatica_01')
        prop('Ukulele_01', 1.25, D - .2, 0, h=.7)
    elif stage == 2:
        with at(1.75, D - .5, 0):
            p_talent()
        plant(-1.6, D - .6, 1.5, 'pachira_aquatica_01')
        prop('mid_century_lounge_chair', -1.9, 2.6, 0, 40, h=.9)
    else:
        plant(-1.7, D - .7, 1.2, 'calathea_orbifolia_01')
        with at(-2.2, 2.5, 0, 25):
            p_moonshot()
    take('f')
    lights(t)
    if stage == 3:
        v = bpy.data.objects['view'].data.materials[0]
        next(n for n in v.node_tree.nodes if n.type == 'TEX_IMAGE').image = bpy.data.images.load(earth())
        next(n for n in v.node_tree.nodes if n.type == 'EMISSION').inputs[1].default_value = 1.3
        bpy.data.objects['view'].location = (0, 0, .75)
    camera_(FCAM, (900, 520), scale)
    save_base(f'founder{stage}', outdir, samples)


def layout():
    def cam(c):
        p, t = R(c['pitch']), c['tgt']
        return dict(pos=[t[0], t[2] + math.sin(p) * c['dist'], -(t[1] - math.cos(p) * c['dist'])], target=[t[0], t[2], -t[1]], fov=c['fov'])
    json.dump(dict(aspect=RES[0] / RES[1], depth=DEPTH, cam=cam(CAM), slots=[[x, -y, rz] for x, y, rz in SLOTS],
                   founder=dict(aspect=900 / 520, cam=cam(FCAM), slot=[FSLOT[0], -FSLOT[1], FSLOT[2]])), open(f'{OUT}/layout.json', 'w'), indent=1)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv
    out = a[3] if len(a) > 3 else f'{SCR}/office'
    os.makedirs(out, exist_ok=True)
    q = (float(a[4]), int(a[5])) if len(a) > 5 else ()
    if a[1] == 'layout':
        layout()
    elif a[1] == 'floor':
        floor(a[2], out, *q)
    elif a[1] == 'extra':
        strip('lobby', a[2], out, *q)
        strip('staff', a[2], out, *q)
    elif a[1] == 'roof':
        roof(a[2], out, *q)
    elif a[1] == 'works':
        works_(out, *q)
    elif a[1] == 'founder':
        founder(int(a[2]), out, *q)
