"""Character kit: one GLB with every interchangeable part (hair, eyes, tier gear, ...).

  chars.py glb                       -> raw GLB (nodes named hair0..7, acc-cap, ...)
  chars.py portraits <outdir>        -> founder presets player-01..16 (Cycles)
  chars.py test <out.png>            -> line-up for visual checks

Origin of a character = pelvis; looks towards -y; metres (big-headed, ~1.65 m).
Materials are named slots (skin, hair, shirt, ...) recoloured per person at runtime.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real
from kit import *

SCR = os.environ.get('ISV_TMP', '/tmp')
SLOT = {                                              # colour, roughness, metal, coat, subsurface
    'skin': ('#e8b48c', .48, 0, .12, .18), 'lip': ('#c26a5c', .4, 0, .2, .1), 'hair': ('#3a2a1e', .5, 0, .15, 0),
    'shirt': ('#3b82f6', .8, 0, 0, 0), 'pants': ('#2e3646', .85, 0, 0, 0), 'shoe': ('#f2f2f0', .55, 0, .1, 0),
    'sole': ('#d8d8d4', .7, 0, 0, 0), 'ink': ('#191a1f', .35, 0, .4, 0), 'white': ('#f7f7f5', .35, 0, .4, 0), 'iris': ('#4a2f1d', .2, 0, .8, 0),
    'shine': ('#ffffff', .1, 0, 1, 0), 'gold': ('#eab543', .22, 1, 0, 0), 'red': ('#d8453c', .7, 0, 0, 0), 'slate': ('#39465a', .8, 0, 0, 0),
    'jacket': ('#20242e', .75, 0, 0, 0), 'cloth': ('#f4f3ef', .8, 0, 0, 0), 'steel': ('#c4c9d0', .25, 1, 0, 0), 'glass': ('#20232b', .05, .2, 1, 0),
    'halo': ('#ffe9a3', .4, 0, 0, 0), 'tongue': ('#e2706b', .4, 0, .3, 0), 'mouth': ('#5a1f1f', .5, 0, 0, 0), 'freckle': ('#a8683f', .6, 0, 0, 0),
    'blush': ('#ea8272', .6, 0, 0, 0),
}
_c = {}
DETAIL = False


def slot(name, finish=None):
    if name in _c:
        return _c[name]
    col, ro, me, coat, sss = SLOT[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = ro, me
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .15
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Scale'].default_value = .03
        b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
    if name in ('blush', 'freckle'):
        b.inputs['Alpha'].default_value = .4 if name == 'blush' else .7
    if name == 'halo':
        b.inputs['Emission Color'].default_value = (*lin(col), 1)
        b.inputs['Emission Strength'].default_value = 2.2
    if DETAIL and name in ('hair', 'shirt', 'pants', 'jacket', 'slate', 'cloth', 'red'):
        relief(m, b, *(((55, 55, 5), .55, .010) if name == 'hair' else ((340, 340, 340), .30, .002)))
    _c[name] = m
    return m


def relief(m, bsdf, scale, strength, dist):
    """Hair strands / woven cloth as bump (portrait cards; the game draws its own)."""
    N, L = m.node_tree.nodes, m.node_tree.links
    co, mp, no, bp = (N.new('ShaderNode' + k) for k in ('TexCoord', 'Mapping', 'TexNoise', 'Bump'))
    mp.inputs['Scale'].default_value = scale
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = 1, 4
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = strength, dist
    L.new(co.outputs['Object'], mp.inputs[0])
    L.new(mp.outputs[0], no.inputs['Vector'])
    L.new(no.outputs[0], bp.inputs['Height'])
    L.new(bp.outputs[0], bsdf.inputs['Normal'])


def smooth(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------- head --
HZ = .642                                            # head centre above pelvis
HEAD = (.70, .735, .755)                             # sculpted big, then scaled to natural proportions


def surf(d, off=0.0):
    """Point of the head surface in unit direction d."""
    x, y, z = d
    k = 1 - .13 * smooth(.05, 1.0, -z) + .035 * math.exp(-((z + .25) / .28) ** 2) * abs(x)
    f = 1 - .05 * smooth(0, 1, -y) * smooth(-.4, .3, z)
    back = 1 + .06 * smooth(0, 1, y) * smooth(-.5, .4, z)
    v = Vector((x * .178 * k, y * .178 * f * back * (1 - .08 * smooth(.2, 1, -z)), z * .205))
    n = Vector((x / .178, y / .178, z / .205)).normalized()
    return v + n * off


def ball(fn, c, keep=None, n=56, m=36, solid=0.0, lvl=0):
    """Sphere-parametrised surface; keep(d) culls faces."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=m, radius=1)
    ds = {v: v.co.normalized() for v in bm.verts}
    if keep:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(keep(ds[v]) for v in f.verts)], context='FACES')
    for v in bm.verts:
        v.co = fn(v.co.normalized())
    return kit._emit(bm, slot(c), (0, 0, 0), (0, 0, 0), 180)


def az(d):
    return math.atan2(d[0], -d[1])                    # 0 = face, +-pi = back


def hairline(d, front=.40, side=.02, back=-.62):
    a = abs(az(d))
    if a < 1.05:
        return front + (.10 - .10 * math.cos(a * 3)) * .5 - smooth(.62, 1.05, a) * (front - .18)
    if a < 1.55:
        return .18 + (side - .18) * smooth(1.05, 1.3, a)
    return side + (back - side) * smooth(1.75, 2.3, a)


def cap(thick, line=hairline, c='hair', soft=.12, bump=None, **kw):
    """Vinyl-like hair shell following the skull."""
    def t(d):
        e = d[2] - line(d, **kw)
        k = smooth(-.02, soft, e)
        h = thick(d) if callable(thick) else thick
        return -.004 + (h + .004) * k ** .6 + (bump(d) * k if bump else 0)
    return ball(lambda d: surf(d, t(d)), c, lambda d: d[2] > line(d, **kw) - .05, 72, 48)


def on(a, z, off=0.0):
    """Head-surface point from azimuth (rad, 0 = front) and unit height z."""
    q = math.sqrt(max(0, 1 - z * z))
    return surf((math.sin(a) * q, -math.cos(a) * q, z), off)


def face_arc(a0, a1, z0, bend, r, c, off=.002, n=10, r2=None):
    pts = [tuple(on(a0 + (a1 - a0) * i / n, z0 + bend * math.sin(math.pi * i / n), off)) for i in range(n + 1)]
    return tube(pts, r, c, n=8)


def head_parts():
    P = {}

    def part(name):
        o = take(name)
        for v in o.data.vertices:
            v.co = Vector(tuple(c * k for c, k in zip(v.co, HEAD)))
        P[name] = o
        return o
    ball(lambda d: surf(d), 'skin')
    for s in (-1, 1):
        sph(.04, (s * .178, .012, -.02), 'skin', s=(.45, .85, 1.15), n=20, rot=(0, 0, s * -18))
        sph(.022, (s * .191, .004, -.02), 'lip', s=(.3, .7, 1.1), n=14, rot=(0, 0, s * -18))
    tube(spline([tuple(on(0, .22, -.006)), tuple(on(0, .06, .006)), tuple(on(0, -.10, .020))], 6), .0125, 'skin', n=14, r2=.021)
    sph(.0235, tuple(on(0, -.115, .017)), 'skin', s=(1, .95, .8), n=20)
    for s in (-1, 1):
        sph(.0145, tuple(on(s * .095, -.135, .006)), 'skin', s=(1, .9, .85), n=14)
    lathe([(.112, -.36), (.096, -.30), (.089, -.22), (.086, -.14), (.088, -.08)], (0, .012, 0), 'skin', n=28)
    part('head')
    EA, EZ = .37, .10

    def open_eye(s, k=.80):
        p = on(s * EA, EZ, -.008)
        with at(*p, rz=math.degrees(s * EA)):
            sph(.041 * k, (0, 0, 0), 'white', s=(.86, .42, 1.08), n=24)
            sph(.0425 * k, (0, 0, 0), 'skin', s=(.88, .50, 1.10), n=24, cut=.0275 * k, rot=(0, 0, 0))
            sph(.0290 * k, (0, -.0105 * k, -.002), 'iris', s=(1, .32, 1.05), n=20)
            sph(.0175 * k, (0, -.0160 * k, -.002), 'ink', s=(1, .3, 1.08), n=16)
            sph(.0078 * k, (.009 * k, -.0208 * k, .009 * k), 'shine', s=(1, .5, 1), n=10)
            tube([(.0335 * k * math.cos(t), -.0085 * k - .0110 * k * math.sin(t), .0285 * k + .0125 * k * math.sin(t)) for t in [math.pi * (.0 + 1.0 * i / 10) for i in range(11)]], .0042, 'ink', n=6)
    for s in (-1, 1):
        open_eye(s)
        part(f'eye0-{"lr"[s > 0]}')
        open_eye(s, .95)
        part(f'eye2-{"lr"[s > 0]}')
        face_arc(s * EA - .2, s * EA + .2, EZ - .05, .15, .0062, 'ink')
        part(f'eye1-{"lr"[s > 0]}')
        face_arc(s * EA - .2, s * EA + .2, EZ + .05, -.13, .0062, 'ink')
        for q in (-.2, .2):
            tube([tuple(on(s * EA + q, EZ + .05, .002)), tuple(on(s * EA + q * 1.32, EZ + .10, .004))], .004, 'ink', n=6)
        part(f'eye3-{"lr"[s > 0]}')
    for i, (z0, tilt, r) in enumerate(((.43, 0, .008), (.47, .09, .0075), (.41, -.055, .0095))):
        for s in (-1, 1):
            pts = [tuple(on(s * (EA + q), z0 + tilt * (-q * 3.2) * (1 if i else 0) + .05 * math.cos(q * 6), .003)) for q in [-.2 + .04 * k for k in range(11)]]
            tube(pts, r, 'hair', n=8)
        part(f'brow{i}')
    M = -.46
    face_arc(-.26, .26, M, -.09, .0066, 'lip')
    part('mouth0')

    def grin(w, h, top, tongue):
        bm = bmesh.new()
        n = 16
        vs = []
        for i in range(n + 1):
            a = -w + 2 * w * i / n
            k = 1 - (a / w) ** 2
            vs.append([bm.verts.new(on(a, top - .03 * k - j / 4 * h * k ** .6, .003)) for j in range(5)])
        for i in range(n):
            for j in range(4):
                bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
        kit._emit(bm, slot('mouth'), smooth=180)
        bm = bmesh.new()
        vs = []
        for i in range(n + 1):
            a = (-w + 2 * w * i / n) * .86
            k = 1 - (a / w) ** 2
            vs.append([bm.verts.new(on(a, top - .035 * k - j * .30 * h * k ** .6, .0055)) for j in range(2)])
        for i in range(n):
            bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]))
        kit._emit(bm, slot('white'), smooth=180)
        if tongue:
            sph(.028, tuple(on(0, top - h * .86, -.002)), 'tongue', s=(1.15, .3, .55), n=16)
        rim = [tuple(on(-w + 2 * w * i / 20, top - .03 * (1 - (-1 + 2 * i / 20) ** 2) - h * (1 - (-1 + 2 * i / 20) ** 2) ** .6, .003)) for i in range(21)]
        tube(rim, .005, 'lip', n=6)
        tube([tuple(on(-w + 2 * w * i / 20, top - .03 * (1 - (-1 + 2 * i / 20) ** 2), .003)) for i in range(21)], .005, 'lip', n=6)
    grin(.34, .19, -.40, False)
    part('mouth1')
    face_arc(-.2, .2, M, -.012, .0066, 'lip')
    part('mouth2')
    sph(.022, tuple(on(0, M - .02, -.003)), 'mouth', s=(1, .3, 1.15), n=18)
    torus(.022, .0055, tuple(on(0, M - .02, .002)), 'lip', n=24, m=8, rot=(80, 0, 0), s=1)
    part('mouth3')
    grin(.38, .28, -.38, True)
    part('mouth4')
    pts = [tuple(on(-.2 + .46 * i / 10, M - .05 * math.sin(math.pi * i / 10) + .08 * smooth(.45, 1, i / 10), .003)) for i in range(11)]
    tube(pts, .0066, 'lip', n=8)
    part('mouth5')
    # beards
    for s in (-1, 1):
        pts = spline([tuple(on(s * a, z, .010)) for a, z in ((.0, -.30), (.13, -.31), (.27, -.40), (.36, -.44))], 5)
        tube(pts, .0135, 'hair', n=10, r2=.004)
    part('beard1')

    def beard_line(d):
        a = abs(az(d))
        return -.33 + .10 * smooth(.35, .9, a) + .42 * smooth(.95, 1.45, a) - (.16 * math.exp(-(a / .30) ** 2))
    ball(lambda d: surf(d, -.004 + .024 * smooth(-.02, .14, beard_line(d) - d[2]) * smooth(1.75, 1.45, abs(az(d))) * (1 if (d[2] > -.52 or abs(az(d)) > .3) or d[2] < -.56 else 1)),
         'hair', lambda d: d[2] < beard_line(d) + .04 and abs(az(d)) < 1.75 and d[2] > -.96 and not (abs(az(d)) < .30 and -.60 < d[2] < -.36), 72, 48)
    for s in (-1, 1):
        tube(spline([tuple(on(s * a, z, .009)) for a, z in ((.0, -.30), (.15, -.31), (.30, -.40), (.36, -.52))], 5), .0125, 'hair', n=10)
    part('beard2')
    ball(lambda d: surf(d, -.004 + .024 * smooth(.42, .22, math.hypot(az(d), (d[2] + .72) * 1.7))), 'hair', lambda d: abs(az(d)) < .5 and -.96 < d[2] < -.52, 72, 48)
    part('beard3')
    for a, z in ((.42, -.12), (.52, -.17), (.33, -.18), (.60, -.10), (.45, -.23)):
        for s in (-1, 1):
            sph(.0055, tuple(on(s * a, z, .0005)), 'freckle', s=(1, .5, 1), n=8)
    part('skin1')
    for s in (-1, 1):
        bm = bmesh.new()
        c0 = bm.verts.new(on(s * .60, -.20, .0035))
        ring = [bm.verts.new(on(s * .60 + .17 * math.cos(t), -.20 + .15 * math.sin(t), .0012)) for t in [2 * math.pi * i / 28 for i in range(28)]]
        for i in range(28):
            f = (c0, ring[i], ring[(i + 1) % 28])
            bm.faces.new(f if s else f[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit._emit(bm, slot('blush'), smooth=180)
    part('skin2')
    hairs(part)
    gear(part)
    return P


def hairs(part):
    rnd = random.Random(4)
    # 0 short crop with a little quiff
    cap(lambda d: .020 + .022 * smooth(.3, 1, d[2]) + .016 * math.exp(-(az(d) / .55) ** 2) * smooth(.35, .8, d[2]))
    part('hair0')
    # under a hat: only the lower rim of the hair
    def under(d):
        return .016 * smooth(.62, .34, d[2])
    cap(under)
    part('hair-hat')
    # 1 side part, swept
    def sweep(d):
        x, y, z = d
        t = x - .30
        g = -.018 * math.exp(-(t / .05) ** 2) * smooth(-.6, .1, -y + .3)
        return .028 + .034 * smooth(.25, .95, z) * smooth(.30, -.25, x) + .030 * math.exp(-((az(d) + .15) / .5) ** 2) * smooth(.3, .7, z) + g + .004 * math.sin(x * 34 + z * 9 + y * 8)
    cap(sweep, front=.36)
    part('hair1')
    # 2 bun
    cap(lambda d: .018 + .008 * smooth(.2, 1, d[2]) + .0022 * math.sin(az(d) * 26))
    sph(.078, (0, .055, .245), 'hair', s=(1, 1, .92), n=28)
    torus(.045, .012, (0, .045, .196), 'red', n=28, m=10, rot=(-14, 0, 0))
    for s in (-1, 1):
        tube(spline([tuple(on(s * 1.12, .22, .012)), tuple(on(s * 1.2, -.02, .018)), tuple(on(s * 1.12, -.26, .014))], 5), .0095, 'hair', n=8, r2=.002)
    part('hair2')
    # 3 curls
    cap(.014)
    k = 0
    for i in range(420):
        z = rnd.uniform(-.5, 1)
        a = rnd.uniform(-math.pi, math.pi)
        d = (math.sin(a) * math.sqrt(1 - z * z), -math.cos(a) * math.sqrt(1 - z * z), z)
        if z < hairline(d) + .06:
            continue
        p = surf(d, rnd.uniform(.012, .034))
        if any((p - q).length < .034 for q in _cu):
            continue
        _cu.append(p)
        sph(rnd.uniform(.031, .042), tuple(p), 'hair', n=12)
    part('hair3')
    # 4 long
    cap(lambda d: .030 + .016 * smooth(.3, 1, d[2]) - .014 * math.exp(-(d[0] / .035) ** 2) * smooth(.2, .7, d[2]), front=.38, side=-.10)
    n, m = 40, 14
    bm = bmesh.new()
    rows = []
    for j in range(m + 1):
        t = j / m
        row = []
        for i in range(n + 1):
            a = 1.18 + (2 * math.pi - 2.36) * i / n
            e = min(1, min(i, n - i) / 4)
            z = .10 - t * (.40 + .03 * math.sin(i * 1.7))
            r = .196 + .018 * math.sin(t * math.pi) + .016 * t + .004 * math.sin(i * 2.1)
            taper = 1 - .28 * smooth(.8, 1, t)
            r_ = r * (.9 + .1 * taper)
            row.append((math.sin(a) * r_ * .98, -math.cos(a) * r_ * 1.0 + .008, z, e))
        rows.append(row)
    outer = [[bm.verts.new(v[:3]) for v in r] for r in rows]
    inner = [[bm.verts.new((v[0] * .84, (v[1] - .008) * .84 + .008, v[2] + (.012 if j == m else 0))) for v in r] for j, r in enumerate(rows)]
    for j in range(m):
        for i in range(n):
            bm.faces.new((outer[j][i], outer[j + 1][i], outer[j + 1][i + 1], outer[j][i + 1]))
            bm.faces.new((inner[j][i], inner[j][i + 1], inner[j + 1][i + 1], inner[j + 1][i]))
    for i in range(n):
        bm.faces.new((outer[m][i], inner[m][i], inner[m][i + 1], outer[m][i + 1]))
    for j in range(m):
        bm.faces.new((outer[j][0], inner[j][0], inner[j + 1][0], outer[j + 1][0]))
        bm.faces.new((outer[j][n], outer[j + 1][n], inner[j + 1][n], inner[j][n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kit._emit(bm, slot('hair'), smooth=75)
    part('hair4')
    # 5 mohawk
    cap(.0035, soft=.02)
    for i in range(25):
        i /= 2
        t = .72 + 1.95 * i / 12
        d = (0, -math.cos(t), math.sin(t))
        p = surf(d, .02)
        h = .07 + .05 * math.sin(math.pi * i / 12)
        q = Vector(d)
        sph(1, tuple(p + q * h * .35), 'hair', s=(.026, .036, h), n=16, rot=(-math.degrees(math.atan2(d[1], d[2])), 0, 0))
    part('hair5')
    # 6 afro
    cap(lambda d: .085 + .03 * smooth(-.2, .8, d[2]), soft=.42, front=.34, bump=lambda d: .0045 * math.sin(d[0] * 41 + 3) * math.sin(d[1] * 37) * math.sin(d[2] * 39 + 1))
    part('hair6')
    # 7 bald with fringe
    def band(d):
        a = abs(az(d))
        lo = hairline(d, side=-.02)
        return smooth(0, .1, d[2] - lo) * smooth(0, .12, .36 - d[2]) * smooth(1.12, 1.35, a)
    ball(lambda d: surf(d, -.004 + .028 * band(d) ** .6), 'hair', lambda d: band(d) > 0 or (abs(az(d)) > 1.1 and hairline(d, side=-.02) - .05 < d[2] < .42), 72, 48)
    part('hair7')


_cu = []


def gear(part):
    def crown_cap(c, brim):
        ball(lambda d: surf(d, .042 + .012 * smooth(.3, 1, d[2])), c, lambda d: d[2] > .30, 48, 40)
        torus(1, .009, (0, .004, .066), c, n=48, m=8)
        o = kit._cur[-1]
        for v in o.data.vertices:
            v.co = Vector((v.co.x * .209, v.co.y * .213, v.co.z))
        sph(.014, (0, .0, .262), c, n=12)
        bm = bmesh.new()
        n = 20
        a, b = [], []
        for i in range(n + 1):
            t = -1.05 + 2.1 * i / n
            x, y = .214 * math.sin(t), -.214 * math.cos(t)
            r = .115 * math.cos(t * 1.45) ** .8 if abs(t) < 1.05 else 0
            a.append((x, y * brim, .066))
            b.append((x * 1.04, (y - max(0, r)) * brim, .050 - .012 * abs(t)))
        va, vb = [bm.verts.new(p) for p in a], [bm.verts.new(p) for p in b]
        vc, vd = [bm.verts.new((p[0], p[1], p[2] + .012)) for p in a], [bm.verts.new((p[0], p[1], p[2] + .010)) for p in b]
        for i in range(n):
            bm.faces.new((va[i], va[i + 1], vb[i + 1], vb[i]))
            bm.faces.new((vc[i], vd[i], vd[i + 1], vc[i + 1]))
            bm.faces.new((vb[i], vb[i + 1], vd[i + 1], vd[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit._emit(bm, slot(c), smooth=60)
    with at(0, .006, .022, rx=-9):
        crown_cap('red', 1)
    part('acc-cap')
    with at(0, -.004, .016, rx=5):
        crown_cap('red', -1)
    part('acc-cap-back')

    def specs(lens):
        for s in (-1, 1):
            c = on(s * .37, .09, .022)
            with at(*c, rz=math.degrees(s * .30)):
                pts = [(.056 * math.copysign(abs(math.cos(t)) ** .8, math.cos(t)), 0, .050 * math.copysign(abs(math.sin(t)) ** .8, math.sin(t))) for t in [2 * math.pi * i / 32 for i in range(32)]]
                tube(pts, .0062, 'ink', n=8, closed=True, caps=False)
                if lens:
                    ext([(p[0], p[2]) for p in pts], .004, (0, .002, 0), 'glass', b=0, rot=(90, 0, 0), smooth=20)
            tube([tuple(Vector(c) + Vector((s * .052, .012, .012))), (s * .186, -.05, .022), (s * .194, .02, .012)], .0055, 'ink', n=8)
        tube(spline([tuple(on(-.12, .13, .024)), tuple(on(0, .16, .028)), tuple(on(.12, .13, .024))], 5), .0055, 'ink', n=8)
    specs(False)
    part('acc-glasses')
    specs(True)
    part('acc-sunglasses')
    pts = [(.232 * math.sin(t), .012, .262 * math.cos(t) - .012) for t in [-1.45 + 2.9 * i / 24 for i in range(25)]]
    tube(pts, .013, 'slate', n=10)
    for s in (-1, 1):
        cyl(.058, .04, (s * .200 - (.0 if s > 0 else .04) + (0 if s > 0 else 0), .012, -.018), 'slate', n=28, b=.014, seg=3, rot=(0, 90, 0))
        cyl(.040, .012, (s * .243 - .006, .012, -.018), 'steel', n=28, b=.004, rot=(0, 90, 0))
    part('acc-headphones')
    with at(.018, .005, .150, rx=-10, ry=12):
        lathe([(.165, -.015), (.225, .015), (.235, .045), (.18, .082), (.08, .098), (0, .10)], c='red', n=40, smooth=80)
        cyl(.009, .035, (0, 0, .095), 'red', b=.003, n=10)
        torus(.178, .010, (0, 0, -.012), 'red', n=40, m=8)
    part('acc-beret')
    with at(0, -.004, .160, rx=-6):
        n = 60
        bm = bmesh.new()
        lo, hi, li, hh = [], [], [], []
        for i in range(n):
            t = 2 * math.pi * i / n
            tri = abs(((i / n * 6) % 1) - .5) * 2
            z = .035 + .075 * tri
            for arr, r_, zz in ((lo, .150, 0), (hi, .166, z), (li, .142, 0), (hh, .158, z)):
                arr.append(bm.verts.new((r_ * math.sin(t), -r_ * math.cos(t), zz)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            bm.faces.new((li[i], hh[i], hh[j], li[j]))
            bm.faces.new((hi[i], hi[j], hh[j], hh[i]))
            bm.faces.new((lo[i], li[i], li[j], lo[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit._emit(bm, slot('gold'), smooth=50)
        torus(.149, .010, (0, 0, .006), 'gold', n=48, m=10)
        for i in range(6):
            t = 2 * math.pi * i / 6
            sph(.013, (.168 * math.sin(t), -.168 * math.cos(t), .118), 'gold', n=14)
            t += math.pi / 6
            sph(.011, (.157 * math.sin(t), -.157 * math.cos(t), .02), 'red' if i % 2 else 'white', n=12)
    part('acc-crown')
    torus(.135, .013, (0, .0, .315), 'halo', n=56, m=12, rot=(-10, 0, 0))
    part('acc-halo')


# --------------------------------------------------------------------- body --

def tprof(off=0.0, z0=-.10, z1=.47):
    P = [(-.060, .146), (-.03, .154), (.06, .151), (.18, .161), (.30, .178), (.38, .173), (.425, .140), (.452, .096), (.468, .070)]
    out = []
    for z, r in P:
        if z0 <= z <= z1:
            out.append((r + off, z))
    return out


def torso_shell(prof, c, a0=None, a1=None, n=48):
    """Lathed torso, squashed front to back; optional open angle range (rad from front)."""
    if a0 is None:
        o = lathe([(0, prof[0][1])] + prof, c=c, n=n, smooth=80)
        for v in o.data.vertices:
            v.co.y *= .72
        return o
    bm = bmesh.new()
    prof = [(p.x, p.z) for p in (Vector((r, 0, z)) for r, z in prof)]
    k = 22
    outer = [[bm.verts.new((r * math.sin(a), -r * math.cos(a) * .72, z)) for a in [a0 + (a1 - a0) * i / k for i in range(k + 1)]] for r, z in prof]
    inner = [[bm.verts.new((v.co.x * .93, v.co.y * .93, v.co.z)) for v in row] for row in outer]
    m = len(prof) - 1
    for j in range(m):
        for i in range(k):
            bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1]))
        for i in (0, k):
            bm.faces.new((outer[j][i], outer[j + 1][i], inner[j + 1][i], inner[j][i]))
    for i in range(k):
        bm.faces.new((outer[0][i], inner[0][i], inner[0][i + 1], outer[0][i + 1]))
        bm.faces.new((outer[m][i], outer[m][i + 1], inner[m][i + 1], inner[m][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit._emit(bm, slot(c), smooth=80)


def fine(prof, k=5):
    pts = spline([(r, 0, z) for r, z in prof], k)
    return [(p[0], p[2]) for p in pts]


def arm(shoulder, elbow, wrist, s, sleeve=.62, c='shirt'):
    """Sleeve + forearm + mitten hand."""
    S_, E, W = map(Vector, (shoulder, elbow, wrist))
    path = [Vector(p) for p in spline([tuple(S_), tuple(S_.lerp(E, .55)), tuple(E), tuple(E.lerp(W, .5)), tuple(W)], 6)]
    k = int(len(path) * sleeve) + 1
    n = len(path)
    r = lambda i: .058 - .020 * i / n
    for a, b, col, g in ((0, k, c, .006), (k - 1, n, 'skin', -.004)):
        bm = bmesh.new()
        rings = []
        for i in range(a, b):
            t = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            u = t.orthogonal().normalized()
            v = t.cross(u)
            rad = r(i) + g
            rings.append([bm.verts.new(path[i] + (u * math.cos(q) + v * math.sin(q)) * rad) for q in [2 * math.pi * j / 18 for j in range(18)]])
        for x, y in zip(rings, rings[1:]):
            for j in range(18):
                bm.faces.new((x[j], x[(j + 1) % 18], y[(j + 1) % 18], y[j]))
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit._emit(bm, slot(col), smooth=60)
    sph(.062, tuple(S_), c, n=20)
    e = path[k - 1]
    t = (path[k - 1] - path[k - 2]).normalized()
    q = t.to_track_quat('Z', 'Y').to_euler()
    torus(r(k) + .004, .0065, tuple(e), c, n=20, m=8, rot=tuple(math.degrees(a) for a in q))
    d = (W - E).normalized()
    h = W + d * .028
    q = d.to_track_quat('Z', 'Y').to_euler()
    sph(1, tuple(h), 'skin', s=(.040, .028, .050), n=18, rot=tuple(math.degrees(a) for a in q))
    for i in range(4):
        side = d.cross(Vector((0, 0, 1))).normalized()
        if side.length < .1:
            side = Vector((1, 0, 0))
        b = h + d * .03 + side * (-.027 + .018 * i)
        tube([tuple(b), tuple(b + d * .038 + Vector((0, 0, -.008)))], .0105, 'skin', n=8)
        sph(.0105, tuple(b + d * .038 + Vector((0, 0, -.008))), 'skin', n=8)
    th = d.cross(Vector((0, 0, 1))).normalized() * (-s if d.z > -.6 else 0) + (Vector((0, -1, 0)) if d.z <= -.6 else Vector())
    tube([tuple(h + th * .03), tuple(h + th * .046 + d * .03)], .0115, 'skin', n=8)
    sph(.0115, tuple(h + th * .046 + d * .03), 'skin', n=8)


SH = .182


def body_parts(P):
    def part(name):
        P[name] = take(name)
    pr = fine(tprof())
    torso_shell(pr, 'shirt')
    torus(.072, .010, (0, 0, .463), 'shirt', n=32, m=10)
    o = kit._cur[-1]
    for v in o.data.vertices:
        v.co.y *= .86
    part('torso')
    # tier outfits
    o = torus(.105, .030, (0, .018, .435), 'shirt', n=36, m=12, rot=(14, 0, 0))
    sph(.10, (0, .115, .40), 'shirt', s=(1.05, .55, .75), n=24)
    tube([(0, -.122 - .003, z) for z in (-.06, .05, .2, .32, .40)] if False else [(0, -(r + .004) * .72, z) for r, z in pr if z < .43], .0045, 'steel', n=6)
    for s in (-1, 1):
        tube(spline([(s * .035, -.108, .425), (s * .042, -.128, .36), (s * .040, -.133, .30)], 5), .0045, 'white', n=6)
        sph(.0075, (s * .040, -.133, .295), 'steel', n=8)
    torso_shell(fine([(.170, -.05), (.176, 0), (.170, .08)]), 'shirt', -.75, .75)
    part('fit-mid')
    for s in (-1, 1):
        ext([(0, 0), (.075, .012), (.082, -.030), (.030, -.066)] if s > 0 else [(0, 0), (-.030, -.066), (-.082, -.030), (-.075, .012)], .010, (0, -.100, .458), 'cloth', b=.003, rot=(74, 0, 0))
    for z in (.33, .25, .17, .09, .01):
        r = next(q for q, zz in pr if zz >= z)
        cyl(.0085, .006, (0, -(r + .001) * .72, z), 'cloth', n=14, b=.002, rot=(90, 0, 0))
    part('fit-senior')
    for s in (-1, 1):
        a = (.42, 2.9) if s > 0 else (-2.9, -.42)
        torso_shell([(r + .010, z) for r, z in pr if z < .44], 'slate', *a)
    for z in (.05, .13, .21):
        sph(.009, (.092, -.122, z), 'gold', s=(1, .5, 1), n=10)
    part('fit-architect')
    for s in (-1, 1):
        a = (.30, 3.14) if s > 0 else (-3.14, -.30)
        torso_shell([(r + .013, z) for r, z in pr if z < .455], 'jacket', *a)
        tube([(s * (r + .016) * math.sin(.30), -(r + .016) * math.cos(.30) * .72, z) for r, z in pr if z < .455], .0055, 'gold', n=6)
        sph(.012, (s * .115, -.118, .30), 'gold', s=(1, .4, 1), n=12)
    part('fit-principal')
    wall([(-.020, .435), (.020, .435), (.014, .40), (.026, .16), (0, .125), (-.026, .16), (-.014, .40)], .012, (0, -.140, 0), 'ink', b=.004)
    o = kit._cur[-1]
    part('fit-tie')
    # legs
    def leg(pts, s):
        path = spline(pts, 6)
        n = len(path)
        P_ = [Vector(p) for p in path]
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(P_):
            t = (P_[min(n - 1, i + 1)] - P_[max(0, i - 1)]).normalized()
            u = Vector((1, 0, 0))
            v = t.cross(u).normalized()
            r_ = .083 - .030 * i / n
            rings.append([bm.verts.new(p + (u * math.cos(q) + v * math.sin(q)) * r_) for q in [2 * math.pi * j / 18 for j in range(18)]])
        for x, y in zip(rings, rings[1:]):
            for j in range(18):
                bm.faces.new((x[j], x[(j + 1) % 18], y[(j + 1) % 18], y[j]))
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit._emit(bm, slot('pants'), smooth=60)
        f = P_[-1]
        sph(1, (f.x, f.y - .035, f.z - .02), 'shoe', s=(.052, .105, .050), n=22)
        box(.10, .215, .022, (f.x, f.y - .035, f.z - .062), 'sole', b=.010, seg=3)
    def hips():
        sph(1, (0, 0, -.06), 'pants', s=(.150, .102, .095), n=28)
    def belt():
        o = torus(.1575, .0125, (0, 0, -.052), 'ink', n=40, m=8)
        for v in o.data.vertices:
            v.co.y *= .74
        box(.036, .012, .028, (0, -.127, -.066), 'steel', b=.003)
    hips()
    belt()
    for s in (-1, 1):
        leg([(s * .080, 0, -.06), (s * .088, -.18, -.045), (s * .092, -.34, -.055), (s * .092, -.385, -.13), (s * .092, -.375, -.29), (s * .092, -.36, -.425)], s)
    part('legs-sit')
    hips()
    belt()
    for s in (-1, 1):
        leg([(s * .078, 0, -.08), (s * .082, -.008, -.27), (s * .086, .004, -.47), (s * .088, .012, -.655)], s)
    part('legs-stand')
    for s in (-1, 1):
        k = 'lr'[s > 0]
        with at(0, 0, 0):
            arm((0, 0, 0), (s * .055, -.045, -.225), (s * -.055, -.265, -.165), s)
        part(f'arm-type-{k}')
        arm((0, 0, 0), (s * .062, .012, -.215), (s * .050, -.052, -.40), s)
        part(f'arm-idle-{k}')
        arm((0, 0, 0), (s * .115, -.035, -.16), (s * .165, -.09, .075), s)
        part(f'arm-wave-{k}')


def build():
    kit.mat = slot
    P = head_parts()
    body_parts(P)
    return P


ORDER_ACC = ['none', 'cap', 'glasses', 'sunglasses', 'headphones', 'beret', 'crown', 'halo']


STAND = .73


def person(P, x, look, pose='stand', y=0, z=None, rz=0, fit=None):
    """Instance of the kit for Cycles; look = dict(skin hair shirt hairstyle eye brow mouth beard acc blemish)."""
    root = Matrix.Translation((x, y, (STAND if pose == 'stand' else .5) if z is None else z)) @ Matrix.Rotation(R(rz), 4, 'Z')
    hd = Matrix.Translation((0, 0, HZ))
    e = look.get('eye', 0)
    names = [('head', hd), ('hair-hat' if look.get('acc') in ('cap', 'cap-back', 'beret') and look['hairstyle'] not in (4, 7) else f'hair{look["hairstyle"]}', hd), (f'brow{look.get("brow", 0)}', hd), (f'mouth{look.get("mouth", 0)}', hd)]
    names += [(f'eye{0 if e == 4 else e}-l', hd), (f'eye{3 if e == 4 else e}-r', hd)]
    if look.get('beard'):
        names.append((f'beard{look["beard"]}', hd))
    if look.get('blemish'):
        names.append((f'skin{look["blemish"]}', hd))
    if look.get('acc', 'none') != 'none':
        names.append((f'acc-{look["acc"]}', hd))
    names += [('torso', Matrix()), (f'legs-{pose}', Matrix())]
    if fit:
        names.append((f'fit-{fit}', Matrix()))
    a = look.get('arms', 'idle')
    for s, k in ((-1, 'l'), (1, 'r')):
        kind = ('wave' if s > 0 else 'idle') if a == 'wave' else a
        names.append((f'arm-{kind}-{k}', Matrix.Translation((s * SH, 0, .375))))
    col = {}
    out = []
    for n, m in names:
        src = P[n]
        o = bpy.data.objects.new(n, src.data)
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = root @ m
        for i, sl in enumerate(o.material_slots):
            nm = src.data.materials[i].name
            if nm in ('skin', 'hair', 'shirt', 'pants') and nm in look:
                key = (nm, look[nm])
                if key not in col:
                    q = src.data.materials[i].copy()
                    next(b for b in q.node_tree.nodes if b.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*lin(look[nm]), 1)
                    col[key] = q
                sl.link = 'OBJECT'
                sl.material = col[key]
        out.append(o)
    return out


SKINS = ['#f7d0b0', '#e8b48c', '#c98a5e', '#a5683f', '#7a4a2b', '#5a3520']


def stage(world=.7):
    real.sky('studio_small_08', world, 40)
    area((-1.6, -2.4, 2.9), (0, 0, 1.2), 1.4, 90, '#fff1e0')
    area((2.2, -1.4, 1.9), (0, 0, 1.1), 1.2, 32, '#dfeaff')
    area((.6, 2.2, 2.6), (0, 0, 1.3), 1.0, 80, '#ffffff')


def test(out):
    reset()
    P = build()
    looks = [dict(skin=SKINS[i % 6], hair=('#2b211b', '#6b4423', '#d9b36a', '#1a1a1d', '#a5502a', '#b9bcc2', '#3a2a1e', '#7a5a3a')[i], shirt=('#ec4899', '#3b82f6', '#10b981', '#f59e0b')[i % 4], hairstyle=i, eye=(0, 0, 1, 2, 0, 3, 0, 4)[i],
                  brow=i % 3, mouth=(0, 1, 4, 2, 5, 3, 1, 0)[i], beard=(0, 2, 0, 0, 0, 1, 0, 3)[i], blemish=(0, 0, 2, 1, 2, 0, 0, 0)[i]) for i in range(8)]
    fits = [None, 'mid', None, 'senior', None, 'architect', 'principal', 'tie']
    accs = ['none', 'none', 'glasses', 'headphones', 'none', 'sunglasses', 'none', 'none']
    obs = []
    for i, l in enumerate(looks):
        l['acc'] = accs[i]
        obs += person(P, (i % 4 - 1.5) * .72, l, 'stand', y=0 if i < 4 else 0, z=.86 if i >= 4 else 2.55, fit=fits[i], rz=(-12, 8, 0, 14)[i % 4])
    for i, a in enumerate(('cap', 'cap-back', 'beret', 'crown', 'halo')):
        l = dict(looks[(i * 3 + 1) % 8], acc=a, arms='type' if i % 2 else 'wave', beard=0, eye=0)
        l['hairstyle'] = (0, 4, 2, 1, 7)[i]
        obs += person(P, (i - 2) * .62, l, 'sit', z=-1.05, rz=(20, -20)[i % 2])
    for o in P.values():
        o.hide_render = True
    real.sky('studio_small_08', .8, 40)
    area((-3, -6, 7), (0, 0, 1.2), 3, 700, '#fff1e0')
    area((4, -5, 3), (0, 0, 1.1), 3, 200, '#dfeaff')
    s = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.angle = R(22)
    co = bpy.data.objects.new('c', cam)
    co.location = (0, -12.2, 1.75)
    co.rotation_euler = (R(90), 0, 0)
    s.collection.objects.link(co)
    s.camera = co
    render(out, 900, 1250, 24, False, 0)


def glb():
    reset()
    P = build()
    n = sum(len(o.data.polygons) for o in P.values())
    print('PARTS', len(P), 'faces', n)
    for m in bpy.data.materials:
        m['slot'] = m.name
    bpy.ops.object.select_all(action='DESELECT')
    export(f'{SCR}/raw-chars.glb', list(P.values()))


if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'test':
        test(a[2])
    elif a[1] == 'glb':
        glb()
