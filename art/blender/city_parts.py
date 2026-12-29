"""Buildings, vegetation, vehicles and landmarks for the city dioramas."""
from kit import *
import kit, real


def mat(c, f="soft"):
    return kit.mat(c, f)

WHITE, CREAM, INK, GOLD = '#f7f5f0', '#fbeedb', '#2f2a44', '#ffc23c'
GLASS, GLASS2 = '#8fd3f5', '#4aa3dc'
BRICK, BRICK2 = '#d9694a', '#b84f36'


def win(w, h, p, side='f', frame=WHITE, glass=GLASS, fr=.05, sill=False):
    """Window on a facade. p = bottom centre on the wall plane; side f/b/l/r."""
    rz = {'f': 0, 'r': 90, 'b': 180, 'l': -90}[side]
    with at(*p, rz=rz):
        if frame:
            box(w + 2 * fr, .06, h + 2 * fr, (0, 0, -fr), frame, 'soft', 0)
        box(w, .1, h, (0, 0, 0), glass, 'win', 0)
        if sill:
            box(w + 4 * fr, .16, .06, (0, -.03, -fr - .03), frame or WHITE, 'soft', 0)


def grid(w, d, h, z0, rows, cols, dcols=None, ww=.6, wh=.6, sides='flr', **k):
    """Regular windows on a w x d block, base z0, usable height h."""
    dcols = dcols or max(1, round(cols * d / w))
    for s in sides:
        n, L, off = (cols, w, d / 2) if s in 'fb' else (dcols, d, w / 2)
        cw, ch = L / n, h / rows
        for i in range(n):
            u = -L / 2 + cw * (i + .5)
            for j in range(rows):
                z = z0 + ch * j + ch * (1 - wh) / 2
                p = {'f': (u, -off, z), 'b': (-u, off, z), 'r': (off, u, z), 'l': (-off, -u, z)}[s]
                win(cw * ww, ch * wh, p, s, **k)


def gable(w, d, h, z, c, over=.25, th=.14, f='soft'):
    """Pitched roof with ridge along x."""
    a = math.degrees(math.atan2(h, d / 2))
    L = math.hypot(h, d / 2) + over
    for s in (-1, 1):
        with at(0, 0, z + h, rx=s * a):
            box(w + 2 * over, L, th, (0, s * -L / 2 * -1 * -1 if False else -s * L / 2 * -1 * -1, 0), c, f, .03)
    cyl(.09, w + 2 * over, (-w / 2 - over, 0, z + h + .08), c, f, n=10, rot=(0, 90, 0))


def gable_ends(w, d, h, z, c, f='soft'):
    with at(0, 0, z, rz=90):
        ext([(-d / 2, 0), (d / 2, 0), (0, h)], w, (0, w / 2, 0), c, f, 0, rot=(90, 0, 0))


def hip(w, d, h, z, c, over=.2, k=.35, f='soft'):
    box(w + 2 * over, d + 2 * over, .1, (0, 0, z), c, f, .03)
    bm_box = box(w + 2 * over, d + 2 * over, h, (0, 0, z + .08), c, f, .03, taper=k)
    return bm_box


def flat_roof(w, d, z, c=WHITE, t=.12, h=.22, inner='#c9ced8'):
    for s in (-1, 1):
        box(w + .1, t, h, (0, s * (d / 2 - t / 2 + .05), z), c, 'soft', .03)
        box(t, d + .1, h, (s * (w / 2 - t / 2 + .05), 0, z), c, 'soft', .03)
    box(w - .1, d - .1, .05, (0, 0, z), inner, 'matte', 0)


def ac(x, y, z, s=1):
    with at(x, y, z, s=s):
        box(.6, .45, .35, c='#dfe4ea', b=.05)
        cyl(.15, .05, (0, 0, .34), '#7c8798', n=14, b=0)


def solar(x, y, z, rz=0, s=1):
    with at(x, y, z, rz, s):
        with at(0, 0, .22, rx=25):
            box(1, .6, .05, c='#e6ebf2', b=.01)
            for i in (-.25, .25):
                box(.45, .52, .03, (i, 0, .035), '#2c4f9e', 'gloss', 0)
        box(.05, .05, .3, (0, .12, 0), '#9aa3b5', b=0)


def tank(x, y, z, s=1, c='#c98a56', roof='#7b5a48'):
    with at(x, y, z, s=s):
        for i in range(4):
            a = R(45 + 90 * i)
            cyl(.05, .8, (.38 * math.cos(a), .38 * math.sin(a), 0), '#6b7285', n=8, b=0)
        cyl(.55, .95, (0, 0, .75), c, n=20, b=.04)
        for q in (.95, 1.45):
            cyl(.57, .06, (0, 0, q), '#8a5a3c', n=20, b=0)
        cyl(.66, .5, (0, 0, 1.7), roof, r2=.02, n=20, b=0)


# ------------------------------------------------------------- vegetation --

def tree(x, y, s=1, c='#5fbf5a', trunk='#9a6a45', seed=0):
    rnd = random.Random(seed * 71 + int(x * 13 + y * 7))
    with at(x, y, 0, rnd.uniform(0, 360), s * rnd.uniform(.9, 1.12)):
        cyl(.09 if real.REAL else .11, .9 if real.REAL else .7, c=trunk + '@bark_brown_02:2', f='matte', r2=.06, n=8, b=0)
        if real.REAL:
            return real.leaves([(0, 0, 1.2, .62, .6, .55), (.3, .1, 1.0, .38, .36, .32), (-.27, -.12, 1.05, .36, .36, .32), (.05, -.05, 1.62, .36, .34, .32)], 5200, .042, real_leaf(c), seed)
        c2 = shade(c, 1.1)
        ico(.55, (0, 0, 1.15), c, s=(1, 1, .95), noise=.03, seed=seed)
        ico(.38, (.3, .1, 1.0), shade(c, .93), noise=.03, seed=seed + 1)
        ico(.36, (-.27, -.12, 1.05), c, noise=.03, seed=seed + 2)
        ico(.33, (.05, -.05, 1.6), c2, noise=.03, seed=seed + 3)


def shade(h, k):
    h, at_, tag = h.lstrip('#').partition('@')
    if h == 'tex':
        return '#tex' + at_ + tag
    v = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(v) + at_ + tag


def pine(x, y, s=1, c='#2f9063', snow=False, seed=0):
    rnd = random.Random(seed + int(x * 11 + y * 5))
    with at(x, y, 0, rnd.uniform(0, 360), s * rnd.uniform(.85, 1.15)):
        cyl(.07, 1.6 if real.REAL else .4, c='#6b4a35@bark_brown_01:2', f='matte', n=8, b=0)
        if real.REAL:
            return conifer(c, snow, seed)
        for i, (r, z, h) in enumerate(((.62, .3, .75), (.5, .75, .7), (.36, 1.2, .65))):
            cyl(r, h, (0, 0, z), shade(c, 1 + .08 * i), 'matte', r2=.05, n=14, b=.04, seg=1)
        if snow:
            cyl(.2, .34, (0, 0, 1.55), '#ffffff', 'matte', r2=.02, n=14, b=0)


def real_leaf(c):
    """Toy foliage colour -> natural leaf albedo."""
    r, g, b = kit.lin(c)
    if r > g * 1.6:                       # autumn maple / blossom
        return '#e9b3c4' if b > .3 else ('#b9502a' if g < .12 else '#c47a2c')
    return '#5d7a35' if r > .2 else '#48692e'


def conifer(c, snow, seed):
    import random as _r
    from mathutils import Vector
    rnd = _r.Random(seed)
    vs, fs = [], []
    for k in range(46):                   # whorled drooping branches of needles
        t = k / 46
        z, L = .28 + 1.62 * t, .62 * (1 - t) ** .85 + .05
        for j in range(7):
            a = k * 2.4 + j * .9 + rnd.uniform(-.2, .2)
            ca, sa = math.cos(a), math.sin(a)
            for q in range(7):
                u = (q + rnd.random()) / 7
                p = Vector((ca * L * u, sa * L * u, z - .24 * L * u * u + rnd.uniform(-.02, .02)))
                d = Vector((ca, sa, -.25 + rnd.uniform(-.3, .3))).normalized()
                w = Vector((-sa, ca, rnd.uniform(-.4, .4))) * .05 * (1.15 - u * .6)
                i = len(vs)
                vs += [p - w, p + d * .11, p + w]
                fs.append((i, i + 1, i + 2))
    me = bpy.data.meshes.new('n')
    me.from_pydata([tuple(v) for v in vs], [], fs)
    me.materials.append(real.leaf_mat('#2c4a2c', .4))
    o = bpy.data.objects.new('n', me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = kit._stack[-1].copy()
    kit._cur.append(o)


def palm_crown(seed):
    from mathutils import Vector
    rnd = random.Random(seed)
    vs, fs = [], []
    for i in range(17):
        a, up, L = i * 2.4, rnd.uniform(-.15, .85), rnd.uniform(.85, 1.1)
        ca, sa = math.cos(a), math.sin(a)
        f = lambda t: Vector((.34 + ca * L * t * (1 - .2 * t), sa * L * t * (1 - .2 * t), 2.1 + up * .55 * t - .75 * t * t))
        side = Vector((-sa, ca, 0))
        for k in range(22):
            t = .1 + .9 * k / 22
            p, d = f(t), (f(t + .03) - f(t)).normalized()
            ln = .24 * math.sin(math.pi * min(1, .18 + t * .8)) + .04
            for s in (-1, 1):
                e = p + (side * s * .85 + d * .6 + Vector((0, 0, -.35))).normalized() * ln
                i0 = len(vs)
                vs += [p, p + d * .035, e]
                fs.append((i0, i0 + 1, i0 + 2))
    me = bpy.data.meshes.new('n')
    me.from_pydata([tuple(v) for v in vs], [], fs)
    me.materials.append(real.leaf_mat('#557332', .3, .4))
    o = bpy.data.objects.new('n', me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = kit._stack[-1].copy()
    kit._cur.append(o)


def cypress(x, y, s=1, c='#4d8a45'):
    with at(x, y, 0, s=s):
        cyl(.07, .3, c='#8a6040', f='matte', n=8, b=0)
        if real.REAL:
            return real.leaves([(0, 0, .7, .27, .27, .5), (0, 0, 1.3, .25, .25, .6), (0, 0, 1.85, .15, .15, .55)], 4200, .03, '#33502c', int(x * 7))
        lathe([(0, .2), (.2, .35), (.3, .8), (.26, 1.4), (.14, 2.0), (0, 2.45)], c=c, f='matte', n=12, smooth=180)


def palm(x, y, s=1, c='#4fb05a', seed=0):
    rnd = random.Random(seed + int(x * 9 + y * 3))
    with at(x, y, 0, rnd.uniform(0, 360), s * rnd.uniform(.9, 1.1)):
        pts = spline([(0, 0, 0), (.06, 0, .8), (.18, 0, 1.5), (.34, 0, 2.1)], 3)
        tube(pts, .1, '#8d7355@palm_tree_bark:1.5', 'matte', 8, r2=.065)
        if real.REAL:
            return palm_crown(seed)
        for i in range(8):
            a = 45 * i + 10
            with at(.34, 0, 2.1, rz=a):
                w = .17
                bm_leaf(w, 1.0, shade(c, 1.0 + .1 * (i % 2)))
        sph(.09, (.4, .08, 2.02), '#a8703f', n=8)
        sph(.09, (.28, -.08, 2.0), '#a8703f', n=8)


def bm_leaf(w, L, c):
    bm = bmesh.new()
    n = 5
    rows = []
    for i in range(n + 1):
        t = i / n
        ww = w * math.sin(math.pi * min(1, .15 + t * .85)) + .01
        x, z = L * t, .22 * math.sin(t * 2.2) - .62 * t * t
        rows.append([bm.verts.new((x, -ww, z - ww * .5)), bm.verts.new((x, 0, z + .03)), bm.verts.new((x, ww, z - ww * .5))])
    for a, b_ in zip(rows, rows[1:]):
        for k in (0, 1):
            bm.faces.new((a[k], b_[k], b_[k + 1], a[k + 1]))
    r = bmesh.ops.duplicate(bm, geom=bm.faces[:] + bm.verts[:] + bm.edges[:])
    fs = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.reverse_faces(bm, faces=fs)
    bmesh.ops.translate(bm, verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(0, 0, -.015))
    _e(bm, c)


def _e(bm, c):
    import kit
    return kit._emit(bm, mat(c, 'matte'), smooth=60)


def bush(x, y, s=1, c='#62bb5c', flowers=None):
    with at(x, y, 0, s=s):
        if real.REAL:
            real.leaves([(0, 0, .18, .33, .3, .24), (.27, .05, .13, .22, .2, .17), (-.25, -.03, .12, .2, .2, .16)], 1500, .032, '#46662f', int(x * 5 + y))
            if flowers:
                real.leaves([(0, 0, .22, .36, .33, .25)], 130, .035, flowers, int(x * 3), .15, shell=.05)
            return
        ico(.3, (0, 0, .18), c, s=(1, 1, .8), noise=.03)
        ico(.22, (.27, .05, .13), shade(c, .92), noise=.03)
        ico(.2, (-.25, -.03, .12), shade(c, 1.07), noise=.03)
        if flowers:
            for i in range(5):
                a = 1.3 * i
                sph(.05, (.22 * math.cos(a), .2 * math.sin(a) - .05, .36 - .05 * (i % 2)), flowers, 'soft', n=6)


def lamp(x, y, s=1, c='#4b5468'):
    with at(x, y, 0, s=s):
        cyl(.09, .12, c=c, n=10, b=.02)
        cyl(.035, 1.5, c=c, n=8, b=0)
        cyl(.17, .06, (0, 0, 1.68), c, n=12, b=0)
        sph(.13, (0, 0, 1.58), '#fff1b8', 'emit', n=10)


# --------------------------------------------------------------- vehicles --

def car(c='#ff5a4f', kind='car'):
    """Length along +x, centred."""
    if kind == 'bus':
        box(2.1, .72, .85, (0, 0, .16), c, 'gloss', .12, 3)
        box(1.95, .74, .3, (0, 0, .56), '#28344f', 'win', .04)
        box(2.0, .6, .06, (0, 0, 1.0), WHITE, 'soft', .02)
        xs = (-.62, .62)
    else:
        box(1.25, .62, .3, (0, 0, .13), c, 'gloss', .12, 3)
        box(.72, .54, .28, (-.06, 0, .38), '#2b3a58', 'win', .1, 3, taper=.8)
        box(.5, .46, .05, (-.06, 0, .63), c, 'gloss', .02)
        if kind == 'taxi':
            box(.2, .12, .09, (-.06, 0, .68), '#fff4c2', 'emit', .02)
        xs = (-.38, .38)
    e = 1.05 if kind == 'bus' else .62
    for s in (-1, 1):
        box(.04, .14, .09, (e, s * .19, .25), '#fff6cf', 'emit', .01)
        box(.04, .12, .08, (-e, s * .2, .26), '#ff4438', 'emit', .01)
        for q in xs:
            cyl(.14, .1, (q, s * .31 + .05, .14), '#262a38', 'matte', n=14, b=.02, rot=(90, 0, 0))
            cyl(.07, .11, (q, s * .31 + .055, .14), '#d8dde6', 'metal', n=10, b=0, rot=(90, 0, 0))


def boat(hull=WHITE, kind='sail', sail='#ffffff'):
    prof = [(-.8, -.28), (.35, -.28), (.95, 0), (.35, .28), (-.8, .28)]
    ext(prof, .28, (0, 0, -.06), hull, 'gloss', .06, 2)
    ext([(q * .86, r * .75) for q, r in prof], .04, (0, 0, .21), '#c98f5c', 'soft', 0)
    if kind == 'sail':
        cyl(.03, 1.7, (.1, 0, .2), '#8a6040', n=8, b=0)
        wall([(0, 0), (0, 1.35), (-.75, .05)], .03, (.06, 0, .4), sail, 'matte', 0)
        wall([(0, 0), (0, 1.1), (.5, .02)], .03, (.16, 0, .4), '#ff7a59', 'matte', 0)
    elif kind == 'steam':
        box(1.0, .4, .25, (-.1, 0, .24), WHITE, b=.04)
        box(.7, .34, .2, (-.1, 0, .49), WHITE, b=.04)
        for i in range(4):
            box(.13, .42, .1, (-.45 + .23 * i, 0, .31), '#35506f', 'win', 0)
        cyl(.09, .4, (0, 0, .68), '#e23b32', n=12)
        cyl(.1, .08, (0, 0, .98), INK, n=12)
    elif kind == 'cargo':
        cs = ['#e2574c', '#3f8fd6', '#f2b13c', '#3dae7c']
        for i in range(4):
            box(.28, .36, .18, (-.35 + .3 * i, 0, .24), cs[i], b=.015)
            if i < 3:
                box(.28, .36, .18, (-.35 + .3 * i, 0, .42), cs[(i + 2) % 4], b=.015)
        box(.22, .38, .5, (-.66, 0, .24), WHITE, b=.03)
    elif kind == 'junk':
        for q, h in ((-.35, 1.0), (.25, 1.25)):
            cyl(.03, h + .3, (q, 0, .2), '#7a5236', n=8, b=0)
            wall([(-.05, 0), (.42, .08), (.36, h * .5), (.44, h), (-.05, h * .92)], .03, (q, 0, .4), '#e2574c', 'matte', 0)


def cloud(s=1):
    with at(s=s):
        for x, y, z, r in ((0, 0, 0, .75), (.8, .05, -.12, .55), (-.8, 0, -.15, .52), (.35, -.2, .3, .5), (-.35, .1, .28, .48), (1.3, 0, -.25, .33), (-1.25, 0, -.27, .3)):
            ico(r, (x, y, z), '#ffffff', sub=3, s=(1, .85, .8))


# ----------------------------------------------------------- company sites --

def garage():
    W = '#fff2dc'
    box(4.2, 3.4, 2.0, (-.7, .4, 0), W, b=.04)
    with at(-.7, .4, 0):
        gable_ends(4.2, 3.4, 1.15, 2.0, W)
        gable(4.2, 3.4, 1.15, 2.0, '#ff7d54')
        with at(0, 0, 0):
            pass
    # garage wing with rolling door
    with at(2.0, -.2, 0):
        box(2.5, 3.2, 1.75, c='#ffe2b4', b=.04)
        with at(rz=90):
            gable_ends(3.2, 2.5, .8, 1.75, '#ffe2b4')
            gable(3.2, 2.5, .8, 1.75, '#ff7d54', .22)
        box(1.85, .1, 1.4, (0, -1.6, 0), '#4b5468', b=.03)
        for i in range(3):
            box(1.7, .1, .38, (0, -1.62, .05 + .42 * i + .2), '#e9eef5', b=.03)
        box(1.5, .5, .12, (0, -1.4, .12), '#8a5a3c', b=.02)          # desk inside
        box(.4, .06, .3, (0, -1.68, .02), '#59c6ff', 'emit', .02)
        cyl(.3, .08, (0, -1.6, 2.05), GOLD, 'emit', n=20, rot=(90, 0, 0))
        text('G', .4, (0, -1.71, 2.05), INK)
    # front of house
    box(.75, .12, 1.35, (-.1, -1.32, 0), '#3aa6a0', b=.04)
    sph(.05, (.14, -1.42, .65), GOLD, 'metal', n=8)
    box(1.1, .6, .1, (-.1, -1.5, 0), '#cfc6ba', 'matte', .03)
    with at(-.1, -1.6, 1.5, rx=14):
        box(1.2, .8, .08, c='#ff7d54', b=.03)
    win(1.0, .75, (-1.7, -1.3, .65), sill=True)
    win(.7, .7, (-2.8, .4, .7), 'l', sill=True)
    box(1.1, .22, .16, (-1.7, -1.5, .4), '#a86c42', b=.03)
    for i in range(5):
        sph(.09, (-2.1 + .2 * i, -1.5, .6), ('#ff5d7a', '#ffd34d', '#ff8fb0')[i % 3], n=8)
    box(.4, .4, 1.1, (-2.0, 1.0, 2.6), '#c9694c', b=.03)
    # yard
    cyl(.04, 2.0, (3.7, -2.1, 0), '#6b7285', n=8, b=0)
    box(.8, .06, .55, (3.7, -2.15, 1.75), WHITE, b=.02)
    torus(.16, .025, (3.7, -2.36, 1.82), '#ff6a3c', n=14, m=6)
    box(.08, .08, .6, (-3.3, -2.5, 0), '#8a5a3c', b=0)
    box(.4, .26, .24, (-3.3, -2.5, .6), '#3f8fd6', b=.08)
    for i in range(7):
        box(.09, .05, .42, (-3.7 + .28 * i, -2.75, 0), WHITE, b=.015) if i not in (1, 2) else None
    bush(-2.9, -1.7, .9, flowers='#ff7ea0')


def brick_courses(w, d, z0, h, n):
    for i in range(n):
        z = z0 + h * (i + .5) / n
        box(w + .03, d + .03, .035, (0, 0, z), BRICK2, 'matte', 0)


def loft():
    w, d, h = 5.0, 3.6, 4.4
    with at(-.4, .4, 0):
        box(w, d, h, c=BRICK, f='matte', b=.05)
        brick_courses(w, d, .5, h - .7, 9)
        box(w + .16, d + .16, .4, c='#8f8a92', f='matte', b=.04)
        box(w + .25, d + .25, .2, (0, 0, h - .12), '#f2dcc3', b=.04)
        flat_roof(w, d, h + .08, '#f2dcc3')
        for j, z in enumerate((1.95, 3.15)):
            for i in range(3):
                x = -1.6 + 1.6 * i
                win(1.15, .85, (x, -d / 2, z), frame='#33405c', glass='#a9e0f7')
                box(.05, .13, .85, (x, -d / 2, z), '#33405c', b=0)
                box(1.15, .13, .05, (x, -d / 2, z + .42), '#33405c', b=0)
                box(1.35, .18, .12, (x, -d / 2, z + .92), '#f2dcc3', b=.02)
            for i in range(2):
                win(.95, .85, (w / 2, -.85 + 1.7 * i, z), 'r', frame='#33405c', glass='#a9e0f7')
                win(.95, .85, (-w / 2, .85 - 1.7 * i, z), 'l', frame='#33405c', glass='#a9e0f7')
        # shopfront
        box(3.0, .14, 1.15, (.7, -d / 2, .22), '#33405c', b=.03)
        for i in range(3):
            box(.85, .16, .9, (-.28 + .98 * i, -d / 2 - .01, .34), '#ffe7a8', 'win', 0)
        box(.8, .16, 1.3, (-1.6, -d / 2, .1), '#2f8f86', b=.04)
        for i in range(8):
            with at(-.62 + .38 * i, -d / 2 - .3, 1.5, rx=28):
                box(.38, .75, .06, c=('#ffffff', '#ff6a4d')[i % 2], b=.01)
        # fire escape
        for z in (1.75, 2.95):
            box(1.7, .55, .05, (1.4, -d / 2 - .3, z), '#3c4560', b=0)
            for i in range(6):
                box(.03, .03, .4, (.6 + .32 * i, -d / 2 - .55, z), '#3c4560', b=0)
            box(1.7, .04, .04, (1.4, -d / 2 - .55, z + .4), '#3c4560', b=0)
        tank(1.3, .7, h + .1, .95)
        ac(-1.3, .6, h + .1)
        ac(-1.3, -.4, h + .1, .8)
        box(.9, .8, .7, (-.1, .9, h + .1), '#b9b3bd', b=.04)
        # rooftop sign
        for q in (-1.9, -.3):
            box(.06, .06, .5, (q, -1.45, h + .1), '#3c4560', b=0)
        text('LOFT', .75, (-1.1, -1.5, h + .85), '#ffd34d', 'emit', .07)
    tree(3.0, -.9, .85, seed=2)
    box(.9, .3, .22, (2.9, -2.4, 0), '#a86c42', b=.03)
    lamp(-3.4, -2.3, .9)


def paloalto():
    w, d = 5.6, 3.6
    with at(0, .5, 0):
        for i in range(4):
            z = .25 + i * 1.02
            ww, dd = w - .35 * (i % 2), d - .3 * (i % 2)
            ext(rrect(ww - .3, dd - .3, .5), .82, (0, 0, z), '#86cdf2', 'win', 0)
            n = 9
            for k in range(n):
                x = -(ww - 1.2) / 2 + (ww - 1.2) * k / (n - 1)
                for s in (-1, 1):
                    box(.05, .05, .82, (x, s * (dd / 2 - .14), z), WHITE, b=0)
            for k in range(5):
                y = -(dd - 1.2) / 2 + (dd - 1.2) * k / 4
                for s in (-1, 1):
                    box(.05, .05, .82, (s * (ww / 2 - .14), y, z), WHITE, b=0)
            ext(rrect(ww + .25, dd + .25, .7), .22, (0, 0, z + .81), WHITE, 'soft', .06)
            if i < 3:
                for k in range(5):
                    ico(.17, (-2.1 + 1.05 * k, -dd / 2 - .02, z + 1.08), ('#5fbf5a', '#74cc62')[k % 2], sub=2)
        ext(rrect(w + .5, d + .5, .7), .26, (0, 0, 0), '#e9e4da', 'soft', .05)
        box(1.7, .5, .95, (0, -d / 2 + .1, .24), '#dff4ff', 'win', .03)
        ext(rrect(2.4, 1.0, .3), .12, (0, -d / 2 - .15, 1.12), '#38b6ff', 'gloss', .04)
        for s in (-1, 1):
            cyl(.05, .9, (s * 1.0, -d / 2 - .5, .24), WHITE, n=10, b=0)
        solar(-1.3, .3, 4.35)
        solar(0, .3, 4.35)
        solar(1.3, .3, 4.35)
        box(1.2, .8, .5, (1.6, 1.0, 4.35), '#dfe4ea', b=.05)
    palm(-3.3, -2.2, .95)
    palm(3.3, -2.2, .95, seed=4)
    for s in (-1, 1):
        ext(rrect(1.3, .5, .2), .22, (s * 1.95, -2.25, 0), WHITE, 'soft', .03)
        bush(s * 1.95, -2.25, .8, flowers='#ffd34d')


def campus():
    # three playful pavilions, sawtooth roof, slide
    with at(-2.4, .6, 0):
        box(2.1, 2.8, 2.5, c='#36b98a', b=.12, seg=3)
        grid(2.1, 2.8, 2.0, .3, 2, 2, ww=.6, wh=.62)
        flat_roof(2.0, 2.7, 2.48, '#5fd0a7')
        for i in range(3):
            tree(-.5 + .5 * i, .3 * (-1) ** i, .35, seed=i) if False else ico(.28, (-.55 + .55 * i, .3 * (-1) ** i, 2.7), '#62bb5c')
    with at(.2, .8, 0):
        box(2.9, 2.9, 3.1, c='#3c9cf0', b=.12, seg=3)
        grid(2.9, 2.9, 1.5, 1.5, 1, 3, ww=.72, wh=.75)
        for i in range(4):
            wall([(0, 0), (.7, 0), (.7, .62)], 2.6, (-1.42 + .72 * i, -1.3, 3.08), '#e8f3ff', b=.02)
            box(.05, 2.4, .42, (-1.42 + .72 * i + .72, 0, 3.12), '#8fd3f5', 'win', 0)
        box(1.3, .16, 1.15, (0, -1.45, 0), '#253a63', 'win', .03)
        ext(rrect(1.8, .9, .3), .1, (0, -1.7, 1.2), GOLD, 'gloss', .03)
    with at(2.65, .5, 0):
        box(1.9, 2.6, 2.0, c='#ffb52e', b=.12, seg=3)
        grid(1.9, 2.6, 1.7, .2, 1, 1, dcols=2, ww=.55, wh=.6)
        flat_roof(1.8, 2.5, 1.98, '#ffd070')
        cyl(.55, .3, (0, .2, 2.0), WHITE, n=24)
        sph(.52, (0, .2, 2.28), '#9adcf8', 'win', n=20, cut=0)
    # spiral slide
    pts = spline([(1.2, -.8, 2.75), (2.1, -1.4, 2.35), (2.5, -2.3, 1.6), (1.7, -2.8, .95), (1.0, -2.4, .5), (.7, -2.9, .2)], 6)
    tube(pts, .24, '#ff5d6e', 'gloss', 14)
    torus(.24, .05, (.7, -2.92, .2), WHITE, rot=(80, 0, 10), n=16, m=6)
    # bikes, table, ball
    for i, c in enumerate(('#38b6ff', '#ff5d6e', '#ffc23c')):
        with at(-3.2 + .5 * i, -2.3, 0, 20):
            for q in (-.2, .2):
                torus(.14, .022, (q, 0, .15), INK, rot=(90, 0, 0), n=14, m=5)
            tube([(-.2, 0, .15), (0, 0, .4), (.16, 0, .42), (.2, 0, .15)], .02, c, 'gloss', 6)
            tube([(-.02, 0, .4), (-.02, 0, .5)], .03, INK, n=6)
    cyl(.35, .05, (-1.2, -2.5, .32), WHITE, n=18)
    cyl(.05, .32, (-1.2, -2.5, 0), '#8b93a6', n=8, b=0)
    lathe([(.6, 0), (.55, .06), (.05, .28), (0, .3)], (-1.2, -2.5, 1.0), '#ff8a2a', n=10)
    cyl(.03, 1.0, (-1.2, -2.5, 0), WHITE, n=6, b=0)
    tree(3.5, -2.2, .7, seed=8)


def tower():
    g1, g2 = '#6cb8ee', '#4f97dd'
    ext(rrect(5.0, 4.0, .5), 1.1, (0, .3, 0), '#f1efe9', 'soft', .06)
    with at(0, .3, 0):
        for i in range(7):
            box(.45, .1, .75, (-1.95 + .65 * i, -2.0, .15), '#b7e4fa', 'win', 0)
        box(1.4, .5, .9, (0, -2.05, 0), '#dff4ff', 'win', .04)
        ext(rrect(2.0, .8, .25), .1, (0, -2.25, .95), GOLD, 'metal', .03)
    tiers = [(3.4, 3.0, 1.1, 4.4), (2.9, 2.55, 5.5, 3.3), (2.3, 2.05, 8.8, 2.1)]
    for t, (w, d, z, h) in enumerate(tiers):
        with at(0, .3, z):
            ext(rrect(w, d, .55), h, c=(g1, g2, g1)[t], f='win', b=0)
            fl = round(h / .42)
            for i in range(fl + 1):
                ext(rrect(w + .06, d + .06, .57), .05, (0, 0, i * h / fl - .02), '#e8f4fd', 'soft', 0)
            for k in range(5):
                x = -(w - 1.1) / 2 + (w - 1.1) * k / 4
                for s in (-1, 1):
                    box(.06, .08, h, (x, s * d / 2, 0), WHITE, b=0)
            for k in range(4):
                y = -(d - 1.1) / 2 + (d - 1.1) * k / 3
                for s in (-1, 1):
                    box(.08, .06, h, (s * w / 2, y, 0), WHITE, b=0)
            ext(rrect(w + .2, d + .2, .6), .2, (0, 0, h - .06), WHITE, 'soft', .05)
            for k in range(6) if t < 2 else []:
                ico(.16, (-w / 2 + .25 + k * (w - .5) / 5, -d / 2 + .1, h + .2), '#62bb5c')
    with at(0, .3, 10.95):
        ext(rrect(1.7, 1.5, .4), .7, c='#dff1fc', f='win', b=0)
        ext(rrect(1.9, 1.7, .45), .15, (0, 0, .65), WHITE, b=.05)
        cyl(.55, .12, (0, 0, .8), '#ff8a2a', n=24)
        cyl(.42, .02, (0, 0, .92), WHITE, n=24, b=0)
        cyl(.1, 2.0, (0, .4, .8), '#cfd6e2', 'metal', r2=.03, n=10, b=0)
        sph(.12, (0, .4, 2.85), '#ff5148', 'emit', n=12)
    cyl(.62, .1, (0, -.92, 10.0), GOLD, 'emit', n=28, rot=(90, 0, 0))
    wall([(-.3, .02), (-.08, -.22), (.34, .24), (.22, .34), (-.09, .0), (-.2, .13)], .06, (0, -1.1, 9.95), INK, b=0)
    for x in (-3.1, 3.1):
        tree(x, -1.6, .75, seed=int(x * 3) + 20)
        bush(x * .8, -2.4, .7)


def seattle():
    # cloud campus: glass biospheres + timber hall + rain-cloud logo
    with at(-1.9, .7, 0):
        box(3.0, 2.8, 3.3, c='#4a5f86', b=.08, seg=3)
        grid(3.0, 2.8, 2.9, .25, 3, 4, ww=.68, wh=.6, frame='#e6ecf5', glass='#a5dcf7')
        flat_roof(3.0, 2.8, 3.28, '#e6ecf5')
        for x, y, z, r in ((0, 0, .55, .62), (.62, 0, .4, .45), (-.62, 0, .4, .42), (.2, -.15, .85, .42)):
            ico(r, (x, y, 3.45 + z), '#ffffff', 'soft', sub=3, s=(1, .8, .85))
    box(5.8, 1.5, .5, (.3, -1.3, 0), '#b98458', b=.06)
    box(5.9, 1.6, .1, (.3, -1.3, .5), '#5fbf5a', 'matte', .04)
    for x, y, r in ((1.0, -.9, 1.15), (2.65, -.5, .92), (2.1, 1.1, 1.25)):
        with at(x, y, .1):
            ico(r * .55, (0, 0, r * .5), '#3fa35a', noise=.08)
            ico(r * .4, (.2, -.2, r * 1.0), '#62bb5c', noise=.08)
            sph_dome(r)
    box(.7, .12, .9, (-1.9, -.75, 0), '#dff4ff', 'win', .03)
    lamp(3.6, -2.4, .9)
    pine(-3.6, -1.6, .75, seed=2)
    pine(3.7, 1.8, .9, seed=5)


def sph_dome(r):
    """Geodesic glass sphere: frame struts + dark-glass panels between."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co.z += r * .78
    vs = [v.co.copy() for v in bm.verts]
    es = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
    bmesh.ops.inset_individual(bm, faces=bm.faces[:], thickness=r * .045, depth=0)
    import kit
    kit._emit(bm, mat('#9fe3dc', 'win'), smooth=1)
    for a, b_ in es:
        if max(a.z, b_.z) > .05:
            tube([a, b_], r * .028, WHITE, n=5, caps=False)


def nyc():
    # flatiron wedge
    poly = [(-.35, -2.1), (.35, -2.1), (2.3, 2.2), (-2.3, 2.2)]
    scale = lambda k: [(x * k, (y - .4) * k + .4) for x, y in poly]
    S = '#f0d9b5'
    ext(scale(1.05), 1.2, c='#d9b98d', b=.08, seg=3)
    ext(poly, 5.6, (0, 0, 1.2), S, 'soft', .12, 3)
    ext(scale(1.12), .16, (0, 0, 1.15), '#fff3dc', b=.04)
    ext(scale(1.06), .12, (0, 0, 5.35), '#fff3dc', b=.03)
    ext(scale(1.18), .3, (0, 0, 6.7), '#fff3dc', b=.08, seg=3)
    ext(scale(1.02), .3, (0, 0, 6.95), S, b=.04)
    # windows along the two long faces + back
    for (x0, y0), (x1, y1), n in (((-.35, -2.1), (-2.3, 2.2), 7), ((2.3, 2.2), (.35, -2.1), 7)):
        dx, dy = x1 - x0, y1 - y0
        a = math.degrees(math.atan2(dy, dx))
        for i in range(n):
            t = (i + .75) / (n + .5)
            with at(x0 + dx * t, y0 + dy * t, 0, rz=a + 180 if x0 < 0 else a + 180):
                for j in range(6):
                    win(.34, .5, (0, 0, 1.55 + j * .84 + (.1 if j == 5 else 0)), 'f', frame='#fff3dc', glass='#7fc2e8', fr=.04)
                win(.4, .7, (0, -.08, .2), 'f', frame='#7a4e36', glass='#ffe3a0', fr=.04)
    for j in range(6):
        win(.3, .5, (0, -2.1, 1.55 + j * .84), 'f', frame='#fff3dc', glass='#7fc2e8', fr=.04)
    box(.5, .12, .9, (0, -2.2, .05), '#2f8f86', b=.03)
    grid(4.2, 4.4, 5.0, 1.45, 6, 5, ww=.5, wh=.6, sides='') 
    tank(.7, 1.2, 7.2, .85)
    ac(-.9, 1.2, 7.2)
    box(.7, .7, .5, (0, .2, 7.2), '#c9a878', b=.04)
    # neighbours: brownstone + taxi
    with at(-3.05, .6, 0):
        box(1.3, 2.4, 3.0, c='#b9583f', f='matte', b=.05)
        grid(1.3, 2.4, 2.6, .3, 3, 2, ww=.5, wh=.6, frame='#f0d9b5', sides='fl')
        box(1.45, 2.55, .2, (0, 0, 3.0), '#f0d9b5', b=.04)
    with at(3.1, 1.0, 0):
        box(1.3, 2.0, 3.9, c='#8c93b8', b=.05)
        grid(1.3, 2.0, 3.5, .3, 5, 2, ww=.55, wh=.6, sides='fr')
        flat_roof(1.3, 2.0, 3.88)
    with at(2.2, -2.4, 0, 8):
        car('#ffc21f', 'taxi')
    with at(-2.1, -2.2, 0):
        cyl(.12, .35, c='#e2453c', n=12)
        sph(.12, (0, 0, .36), '#e2453c', n=10)


def orbital():
    ext(ngon(28, 3.1), .35, (0, 0, 0), '#d5dae4', 'soft', .1, 3)
    ext(ngon(28, 2.5), .06, (0, 0, .34), '#414a63', 'matte', .02)
    tube([(2.25 * math.cos(R(a)), 2.25 * math.sin(R(a)), .42) for a in range(0, 360, 12)], .035, '#ffc23c', 'emit', 6, closed=True)
    for a in range(0, 360, 30):
        cyl(.07, .1, (2.8 * math.cos(R(a)), 2.8 * math.sin(R(a)), .33), '#ff8a4a' if a % 60 else '#67e0ff', 'emit', n=10, b=0)
    # rocket
    with at(0, .2, .5):
        rocket_body()
    # gantry
    with at(1.55, .5, .35):
        for x in (-.3, .3):
            for y in (-.3, .3):
                box(.09, .09, 6.2, (x, y, 0), '#ff6a4d', b=0)
        for i in range(9):
            z = .5 + i * .68
            box(.7, .7, .06, (0, 0, z), '#ff8d6e', b=0)
            tube([(-.3, -.3, z), (.3, -.3, z + .68 if i < 8 else z)], .03, '#ff6a4d', n=5, caps=False)
        for z in (2.2, 4.4):
            box(.95, .22, .14, (-.65, 0, z), '#dfe4ea', b=.03)
        sph(.12, (0, 0, 6.35), '#ff4a3d', 'emit', n=10)
    # control dome + dish
    with at(-2.75, -1.5, 0):
        cyl(.95, .45, c=WHITE, n=28, b=.06)
        sph(.88, (0, 0, .42), '#8fd3f5', 'win', n=24, cut=0)
        for i in range(3):
            torus(.88, .03, (0, 0, .42), WHITE, rot=(90, 0, 60 * i), n=28, m=5) if False else None
    with at(2.95, -1.7, 0):
        cyl(.14, .9, c='#aab3c4', n=12)
        with at(0, 0, 1.0, rz=-30, rx=-38):
            lathe([(0, 0), (.4, .06), (.75, .26), (.72, .31), (.38, .12), (0, .07)], c=WHITE, n=24)
            cyl(.02, .5, (0, 0, .1), '#8b93a6', n=6, b=0)
            sph(.07, (0, 0, .62), '#ff5148', 'emit', n=8)


def rocket_body(s=1):
    with at(s=s):
        lathe([(.0, .35), (.62, .35), (.78, 1.2), (.8, 2.4), (.7, 3.6), (.45, 4.5), (.18, 5.05), (0, 5.2)], c=WHITE, f='gloss', n=32, smooth=60)
        lathe([(.585, 3.95), (.45, 4.5), (.18, 5.05), (0, 5.22)], (0, 0, .01), '#ff5a4f', 'gloss', 32, smooth=60)
        lathe([(.79, 1.3), (.825, 1.35), (.825, 1.6), (.79, 1.65)], c='#ff5a4f', f='gloss', n=32)
        for z, r in ((3.05, .3), (2.2, .2)):
            with at(0, -.74, z, rx=90 - 4):
                torus(r, .06, c='#c5ccd8', f='metal', n=22, m=8)
                cyl(r, .06, (0, 0, -.02), '#4fbdf2', 'win', n=22, b=0)
        for i in range(4):
            with at(rz=45 + 90 * i):
                wall([(.62, .5), (.78, 1.5), (1.45, .55), (1.45, -.25), (1.2, -.1)], .1, (0, -.05, 0), '#ff5a4f', 'gloss', .04)
        lathe([(.3, .4), (.5, 0), (.44, 0), (.25, .35)], c='#5b6478', f='metal', n=24)
        sph(.3, (0, 0, .08), '#ffb03a', 'emit', n=14, s=(1, 1, .8))


def for_sale():
    """Empty lot: fence, sign, survey stakes, dirt pile."""
    for s in (-1, 1):
        cyl(.07, 1.5, (s * .85, 0, 0), '#9a6a45', n=8, b=0)
    box(2.3, .12, 1.0, (0, -.06, .95), '#ffb23c', b=.06, seg=3)
    box(2.1, .13, .8, (0, -.07, 1.05), '#fff4dc', b=.04)
    for i in range(3):
        cyl(.05, .02, (0, 0, 0), WHITE, n=8, b=0) if False else None
    with at(0, -.2, 1.44):
        text('$', .85, (0, 0, .02), '#2fae66', 'gloss', .05)
    for x, y in ((-3.3, -2.3), (3.3, -2.3), (-3.3, 2.3), (3.3, 2.3)):
        cyl(.05, .6, (x, y, 0), '#ff6a4d', n=6, b=0)
        sph(.09, (x, y, .62), WHITE, n=8)
    ico(.8, (-1.8, 1.0, -.1), '#b98a5e', s=(1.2, 1, .55), noise=.06, sub=2)
    ico(.5, (-.9, 1.4, -.1), '#a87a50', s=(1.2, 1, .55), noise=.06, sub=2)
    box(.9, .5, .3, (1.6, 1.0, 0), '#d6a46c', b=.02)
    box(.8, .45, .25, (1.65, 1.0, .3), '#c28f58', b=.02)
    cone(2.4, -1.3)
    cone(-2.5, -1.4)


def cone(x, y, s=1):
    with at(x, y, 0, s=s):
        box(.4, .4, .06, c='#ff7a2e', b=.02)
        cyl(.15, .5, (0, 0, .05), '#ff7a2e', r2=.03, n=14, b=0)
        cyl(.115, .11, (0, 0, .22), WHITE, r2=.09, n=14, b=0)


def works():
    """Construction site: concrete frame, scaffolding and a tower crane."""
    for fl in range(3):
        z = fl * 1.25
        box(4.2, 3.0, .16, (-.4, .3, z), '#d8d2c8', 'matte', .02)
        for x in (-2.2, -.4, 1.4):
            for y in (-.95, 1.55):
                box(.24, .24, 1.1, (x, y, z + .16), '#c2bbb0', 'matte', .02) if fl < 2 else box(.06, .06, .7, (x, y, z + .16), '#b0623c', 'matte', 0)
    for x in (-2.7, -1.3, .1, 1.5):
        cyl(.04, 3.3, (x, -1.5, 0), '#ffb52e', n=6, b=0)
    for z in (1.0, 2.1, 3.0):
        box(4.4, .5, .06, (-.6, -1.45, z), '#c28f58', b=0)
        tube([(-2.7, -1.7, z + .4), (1.5, -1.7, z + .4)], .03, '#ffb52e', n=5)
    # crane
    with at(2.75, .6, 0):
        box(1, 1, .3, c='#8b93a6', b=.04)
        for x in (-.2, .2):
            for y in (-.2, .2):
                box(.08, .08, 7, (x, y, .3), '#ffb52e', b=0)
        for i in range(10):
            z = .4 + i * .7
            s = 1 if i % 2 else -1
            tube([(-.2 * s, -.22, z), (.2 * s, -.22, z + .7)], .03, '#ffb52e', n=4, caps=False)
            tube([(-.22, -.2 * s, z), (-.22, .2 * s, z + .7)], .03, '#ffb52e', n=4, caps=False)
        box(.6, .6, .6, (0, -.1, 7.2), '#ff8a2a', b=.05)
        box(.5, .1, .35, (0, -.42, 7.35), '#8fd3f5', 'win', .02)
        box(5.2, .26, .26, (-2.3, 0, 7.85), '#ffb52e', b=.02)
        box(1.6, .3, .26, (1.0, 0, 7.85), '#ffb52e', b=.02)
        box(.6, .5, .6, (1.5, 0, 7.4), '#8b93a6', b=.04)
        cyl(.05, 1.0, (0, 0, 8.0), '#ffb52e', n=6, b=0)
        tube([(0, 0, 9), (-4, 0, 8.05)], .025, INK, n=4)
        tube([(0, 0, 9), (1.6, 0, 8.05)], .025, INK, n=4)
        tube([(-3.6, 0, 7.9), (-3.6, 0, 5.2)], .02, INK, n=4)
        box(1.1, .2, .2, (-3.6, 0, 5.0), '#ff6a4d', b=.02)
    cone(-3.2, -2.3)
    cone(.4, -2.5)
    ico(.6, (-3.1, 1.6, -.1), '#b98a5e', s=(1.2, 1, .6), noise=.06)


SITES = dict(garage=garage, loft=loft, paloalto=paloalto, campus=campus, tower=tower, seattle=seattle, nyc=nyc, orbital=orbital)
