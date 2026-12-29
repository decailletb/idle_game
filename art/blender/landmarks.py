"""Country landmarks, terrain features, local houses and animals."""
from city_parts import *


# ---------------------------------------------------------------- terrain --

def mountain(r, h, c='#8d93a8', snow=.45, seed=1, squash=1.0, snowc='#ffffff', sharp=1.0):
    """Faceted peak with a snow cap following the ridges."""
    rnd = random.Random(seed)
    n, m = 18, 9
    phase = [rnd.uniform(0, 6.28) for _ in range(4)]
    def rad(a, t):
        k = 1 + .16 * math.sin(3 * a + phase[0]) + .10 * math.sin(5 * a + phase[1]) + .05 * math.sin(9 * a + phase[2])
        return r * (1 - t) ** sharp * (k * (1 - t * .3) + t * .3)
    for part in (0, 1):
        bm = bmesh.new()
        vs = []
        rnd2 = random.Random(seed)
        for j in range(m + 1):
            t = j / m
            row = []
            for i in range(n):
                a = 2 * math.pi * i / n
                q = rad(a, t) * (1 + rnd2.uniform(-.05, .05))
                z = h * t + (rnd2.uniform(-.03, .03) * h if 0 < j < m else 0)
                row.append(bm.verts.new((q * math.cos(a), q * math.sin(a) * squash, z)))
            vs.append(row)
        for j in range(m):
            for i in range(n):
                t = (j + .5) / m
                line = 1 - snow + .13 * math.sin(i * 2.1 + seed) + .06 * math.sin(i * 4.7)
                if (t > line) == bool(part):
                    k = (i + 1) % n
                    bm.faces.new((vs[j][i], vs[j][k], vs[j + 1][k], vs[j + 1][i]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        if len(bm.faces):
            import kit
            kit._emit(bm, mat(snowc if part else c, 'matte'), smooth=28)
        else:
            bm.free()


def hill(r, h, c, sy=1.0, seed=0):
    prof = [(r, -.05), (r * .93, h * .12), (r * .75, h * .42), (r * .5, h * .74), (r * .25, h * .94), (0, h)]
    with at(s=(1, sy, 1), rz=seed * 37 % 360 if sy == 1 else 0):
        lathe(prof, c=c, f='matte', n=26, smooth=180)


def dune(w, d, h, c='#efcf8d'):
    bm = bmesh.new()
    n, m = 14, 8
    V = []
    for i in range(n + 1):
        u = i / n
        row = []
        for j in range(m + 1):
            v = j / m
            ridge = .62 + .18 * math.sin(u * 5)
            prof = (v / ridge) ** 1.6 if v < ridge else ((1 - v) / (1 - ridge)) ** 1.1
            row.append(bm.verts.new(((u - .5) * w, (v - .5) * d, h * prof * math.sin(math.pi * u) ** .8 - .02)))
        V.append(row)
    for i in range(n):
        for j in range(m):
            bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    import kit
    kit._emit(bm, mat(c, 'matte'), smooth=60)


def bridge(L=4.4, w=3.2, c='#f1ece2', rail='#d9d2c4'):
    """Road bridge along y, arching over a river running along x."""
    n = 10
    for i in range(n):
        y0, y1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        zf = lambda y: .5 * math.cos(math.pi * y / L) ** 1.0
        a = math.degrees(math.atan2(zf(y1) - zf(y0), y1 - y0))
        zc = (zf(y0) + zf(y1)) / 2
        with at(0, (y0 + y1) / 2, zc, rx=a):
            box(w, L / n + .06, .16, (0, 0, -.14), c, 'matte', 0)
            box(w * .62, L / n + .06, .03, (0, 0, .01), '#69718a', 'matte', 0)
            for s in (-1, 1):
                box(.14, L / n + .06, .28, (s * (w / 2 - .07), 0, 0), rail, 'soft', 0)
            if i % 2 == 0:
                box(.08, L / n * .8, .012, (0, 0, .035), WHITE, 'matte', 0)
    for s in (-1, 1):
        for q in (-.42, 0, .42):
            sph(.11, (s * (w / 2 - .07), q * L, .5 * math.cos(math.pi * q) + .36), rail, n=10)
        box(w * .9, .35, .5, (0, s * L * .2, -.5), rail, 'matte', .05)


# ------------------------------------------------------------ local houses --

def house(style, w=1.8, d=1.5, c=None, seed=0, s=1):
    with at(s=s):
        if style == 'us':       # painted ladies
            c = c or ('#c9a08f@white_planks_clean:.8', '#9fb4c0@white_planks_clean:.8', '#d6c79a@white_planks_clean:.8', '#a9b89f@white_planks_clean:.8')[seed % 4]
            box(w, d, 1.7, c=c, b=.04)
            with at(rz=90):
                gable_ends(d, w, .85, 1.7, c)
                gable(d, w, .85, 1.7, '#565a63@grey_roof_tiles_02:1.1', .12, .1)
            box(.65, .3, 1.4, (-.42, -d / 2 - .1, 0), WHITE, b=.04)
            win(.4, .5, (-.42, -d / 2 - .25, .75))
            win(.4, .45, (.42, -d / 2, 1.05))
            box(.38, .1, .8, (.42, -d / 2 - .02, 0), '#8a4b3a', b=.03)
            cyl(.18, .05, (0, -d / 2 + .02, 2.0), GLASS, 'win', n=14, rot=(90, 0, 0))
        elif style == 'ch':     # chalet
            box(w, d, .6, c='#f4efe6', b=.03)
            box(w + .08, d + .08, .95, (0, 0, .6), '#7d5433@wood_planks:1.2', 'matte', .03)
            with at(rz=90):
                gable_ends(d + .08, w + .08, .7, 1.55, '#7d5433@wood_planks:1.2')
                gable(d, w, .7, 1.55, '#4d3426@roof_planks:1.2', .42, .12)
            box(w + .25, .35, .07, (0, -d / 2 - .15, .95), '#7d4e31', b=.01)
            box(w + .25, .04, .24, (0, -d / 2 - .32, 1.0), '#8d5a38', b=.01)
            for x in (-.45, .45):
                win(.34, .36, (x, -d / 2 - .04, 1.15), frame='#ffffff')
                win(.34, .3, (x, -d / 2, .18), frame='#7d5433@wood_planks:1.2')
            for i in range(6):
                sph(.07, (-.75 + .3 * i, -d / 2 - .36, 1.28), ('#ff4f5e', '#ff86a0')[i % 2], n=6)
        elif style == 'ca':     # log cabin
            for j in range(6):
                for s2 in (-1, 1):
                    cyl(.13, w + .3, (-w / 2 - .15, s2 * d / 2, .13 + .23 * j), '#8d6440@bark_brown_01:1.5:.6' if j % 2 else '#7d5636@bark_brown_01:1.5:.6', 'matte', n=8, b=0, rot=(0, 90, 0))
                    cyl(.13, d + .3, (s2 * w / 2, d / 2 + .15, .2 + .23 * j), '#7d5636@bark_brown_01:1.5:.6', 'matte', n=8, b=0, rot=(90, 0, 0))
            with at(rz=90):
                gable_ends(d, w, .75, 1.4, '#8d6440@bark_brown_01:1.5:.6')
                gable(d, w, .75, 1.4, '#3f5a49@roof_3:1', .25, .12)
            box(.4, .1, .85, (.35, -d / 2 - .12, 0), '#e2453c', b=.02)
            win(.4, .36, (-.4, -d / 2 - .1, .6), frame='#e8d8bd')
            box(.3, .3, .9, (-.5, .3, 1.7), '#8f8a92', b=.03)
        elif style == 'it':     # terracotta villa
            c = c or ('#dcb27a@yellow_plaster:.6', '#cf9468@yellow_plaster:.6', '#e3cfa2@yellow_plaster:.6', '#d3ac8a@yellow_plaster:.6')[seed % 4]
            h = 1.7 + .5 * (seed % 2)
            box(w, d, h, c=c, f='matte', b=.03)
            hip(w, d, .5, h, '#b0521f@clay_roof_tiles_03:1.4', .15, .3)
            for x in (-.45, .45):
                for z in ([.95, 1.6] if seed % 2 else [.95]):
                    win(.28, .42, (x, -d / 2, z), frame=None)
                    for s2 in (-1, 1):
                        box(.13, .08, .44, (x + s2 * .22, -d / 2, z), '#3f8f6a', b=0)
            box(.38, .1, .7, (0, -d / 2, 0), '#8a4b2f', b=.03)
        elif style == 'fr':     # haussmann
            h = 2.6
            box(w, d, h, c='#f3e6cf', b=.03)
            grid(w, d, h - .7, .7, 3, 3, ww=.45, wh=.68, frame=None, glass='#7fa9c8')
            for z in (.62, 1.5, 2.1):
                box(w + .12, d + .12, .05, (0, 0, z), '#e2d1b2', b=0)
            box(w + .16, d + .16, .1, (0, 0, h), '#e2d1b2', b=.02)
            box(w + .04, d + .04, .65, (0, 0, h + .1), '#5a6472@roof_slates_02:1.2', 'soft', .04, taper=.78)
            for x in (-.5, 0, .5):
                box(.26, .3, .34, (x, -d / 2 + .1, h + .2), '#f3e6cf', b=.02)
                box(.16, .1, .22, (x, -d / 2 - .03, h + .24), '#7fa9c8', 'win', 0)
            for x in (-.6, .6):
                box(.18, .3, .35, (x, .1, h + .65), '#b0521f@clay_roof_tiles_03:1.4', b=.02)
            with at(0, -d / 2 - .18, .5, rx=20):
                box(w * .8, .4, .05, c=('#e2453c', '#2f6fbf', '#3f8f6a')[seed % 3], b=.01)
        elif style == 'de':     # half-timbered
            box(w, d, 1.75, c='#fff6e4', f='matte', b=.02)
            with at(rz=90):
                gable_ends(d, w, 1.0, 1.75, '#fff6e4')
                gable(d, w, 1.0, 1.75, '#96401b@clay_roof_tiles_03:1.4', .18, .1)
            T = '#6b4230'
            f = -d / 2 - .02
            for x in (-w / 2 + .05, 0, w / 2 - .05):
                box(.09, .06, 1.75, (x, f, 0), T, 'matte', 0)
            for z in (.02, .85, 1.7):
                box(w, .06, .09, (0, f, z), T, 'matte', 0)
            for s2 in (-1, 1):
                tube([(s2 * .85, f, .1), (s2 * .08, f, .85)], .04, T, 'matte', 4)
                tube([(s2 * .75, f, 1.8), (0, f, 2.65)], .045, T, 'matte', 4)
                win(.3, .34, (s2 * .43, f, 1.1), frame='#6b4230')
            box(.34, .1, .66, (.43, f, 0), '#3f8f6a', b=.02)
            for i in range(4):
                sph(.06, (-.6 + .12 * i, f - .08, 1.08), '#ff5d6e', n=6)
        elif style == 'sa':     # adobe
            c = c or ('#cfa673@clay_plaster:.5', '#bd935f@clay_plaster:.5')[seed % 2]
            h = 1.5 + .5 * (seed % 2)
            box(w, d, h, c=c, f='matte', b=.08, seg=3, taper=.94)
            for x in range(5):
                box(.2, .2, .26, (-w / 2 + .2 + x * (w - .4) / 4, -d / 2 + .14, h - .03), c, 'matte', .03, taper=.6)
                box(.2, .2, .26, (-w / 2 + .2 + x * (w - .4) / 4, d / 2 - .14, h - .03), c, 'matte', .03, taper=.6)
            box(.36, .1, .75, (0, -d / 2 + .02, 0), '#2f8fa0', b=.03)
            for x in (-.5, .5):
                box(.2, .1, .3, (x, -d / 2 + .06, .8), '#7b4e2e', 'matte', 0)
            for x in (-.6, -.2, .2, .6):
                cyl(.045, .3, (x, -d / 2 + .12, h - .25), '#8a5a35', n=6, b=0, rot=(90, 0, 0))
        elif style == 'cn':
            c = c or '#fff1e2'
            box(w + .3, d + .3, .18, c='#cfc8c0', f='matte', b=.03)
            box(w, d, 1.15, (0, 0, .18), c, b=.02)
            for x in (-w / 2, -w / 6, w / 6, w / 2):
                cyl(.07, 1.15, (x, -d / 2 - .06, .18), '#d8362f', n=10, b=0)
            box(.45, .08, .8, (0, -d / 2, .18), '#b32a26', b=.02)
            for x in (-.6, .6):
                win(.34, .4, (x, -d / 2, .55), frame='#b32a26', glass='#ffe6a8')
            curved_roof(w + .1, d + .1, .75, 1.33, '#4b5560')


def curved_roof(w, d, h, z, c, up=.18, trim=None):
    """East-Asian flared hip roof."""
    n = 6
    bm = bmesh.new()
    rings = []
    per = []
    m = 5
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for a, b_ in zip(corners, corners[1:] + corners[:1]):
        for i in range(m):
            t = i / m
            per.append((a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t, abs(2 * t - 1) ** 3))
    for j in range(n + 1):
        t = j / n
        k = 1.32 - 1.0 * t
        kx = max(k, .32) if w > d else k
        hz = h * t ** 1.7
        rings.append([bm.verts.new((x * w / 2 * (1.28 - .92 * t if w <= d * 1.15 else 1.28 - .7 * t), y * d / 2 * (1.32 - 1.25 * t), z + hz + up * q * (1 - t) ** 2)) for x, y, q in per])
    for a, b_ in zip(rings, rings[1:]):
        for i in range(len(per)):
            k = (i + 1) % len(per)
            bm.faces.new((a[i], a[k], b_[k], b_[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    import kit
    kit._emit(bm, mat(c, 'soft'), smooth=40)
    if trim:
        box(w * .62, .1, .1, (0, 0, z + h), trim, b=.02)


# -------------------------------------------------------------- landmarks --

def golden_gate(L=30):
    C = '#b5391f'
    tx = (-L * .24, L * .24)
    deck = 1.5
    box(L, 1.0, .14, (0, 0, deck), '#5c647c', 'matte', 0)
    for s in (-1, 1):
        box(L, .1, .26, (0, s * .52, deck - .05), C, b=0)
        def zc(x):
            m = tx[1]
            if abs(x) <= m:
                return deck + .45 + (4.4) * (x / m) ** 2 * .97
            t = (abs(x) - m) / (L / 2 - m)
            return deck + 4.7 * (1 - t) ** 1.35 + .1
        xs = [-L / 2 + L * i / 60 for i in range(61)]
        tube([(x, s * .5, zc(x)) for x in xs], .07, C, n=6)
        for i in range(2, 59):
            x = xs[i]
            if zc(x) - deck > .35:
                box(.03, .03, zc(x) - deck, (x, s * .5, deck), C, b=0)
    for x in tx:
        for s in (-1, 1):
            box(.42, .34, 6.6, (x, s * .55, -.3), C, b=.05, taper=.8)
        for z in (2.6, 3.9, 5.2, 6.0):
            box(.3, 1.0, .3, (x, 0, z), C, b=.03)
        box(1.2, 2.0, .5, (x, 0, -.45), '#d5cfc4', 'matte', .06)


def pyramid_tower():
    box(1.5, 1.5, 6.5, c='#f3f1ea', b=.03, taper=.08)
    for i in range(12):
        z = .5 + i * .42
        k = 1.5 * (1 - .92 * z / 6.5) + .02
        box(k, k, .16, (0, 0, z), '#5d86b8', 'win', 0)
    box(.35, .9, 2.4, (0, 0, 2.6), '#f3f1ea', b=.03, taper=.7)


def valley_sign():
    hill(4.2, 2.2, '#79c063', .6)
    for i, ch in enumerate('VALLEY'):
        with at(-2.0 + .8 * i, -1.55 + .05 * abs(i - 2.5), 1.35 - .05 * abs(i - 2.5) ** 2, rx=-12):
            text(ch, 1.05, (0, 0, .3), WHITE, depth=.05)


def matterhorn():
    mountain(4.6, 7.6, '#8a92aa', .5, 7, .8, sharp=1.15)
    with at(-4.3, .4, 0):
        mountain(3.2, 4.4, '#98a0b5', .4, 3, .8)
    with at(4.4, .5, 0):
        mountain(3.4, 4.8, '#929ab0', .42, 11, .8)


def clock_tower():
    box(1.4, 1.4, 3.4, c='#f1e4c9', f='matte', b=.04)
    for z in (.9, 2.1, 3.3):
        box(1.52, 1.52, .12, (0, 0, z), '#d8c49c', b=.02)
    for r in (0, 90, 180, 270):
        with at(rz=r):
            cyl(.48, .08, (0, -.68, 2.75), '#23407a', n=24, rot=(90, 0, 0))
            torus(.48, .05, (0, -.76, 2.75), GOLD, 'metal', rot=(90, 0, 0), n=24, m=6)
            box(.05, .04, .32, (0, -.79, 2.72), GOLD, b=0)
            with at(0, -.79, 2.75, ry=110):
                box(.05, .04, .26, c=GOLD, b=0)
    box(1.7, 1.7, .9, (0, 0, 3.42), '#96401b@clay_roof_tiles_03:1.4', b=.05, taper=.55)
    box(.7, .7, .45, (0, 0, 4.3), '#f1e4c9', b=.02)
    cyl(.6, 1.3, (0, 0, 4.72), '#96401b@clay_roof_tiles_03:1.4', r2=.02, n=4, b=0, rot=(0, 0, 45))
    sph(.1, (0, 0, 6.05), GOLD, 'metal', n=10)


def swiss_flag(h=2.4):
    cyl(.05, h, c='#cfd6e2', f='metal', n=8, b=0)
    box(1.0, .05, 1.0, (.55, 0, h - 1.05), '#e2272f', b=.02)
    for a, b_ in ((.62, .2), (.2, .62)):
        box(a, .08, b_, (.55, 0, h - .55), WHITE, b=0, base=False)


def cow(c=WHITE):
    box(.75, .36, .4, (0, 0, .28), c, b=.12, seg=3)
    for x in (-.24, .24):
        for y in (-.11, .11):
            cyl(.055, .34, (x, y, 0), c, n=8, b=0)
    sph(.12, (.05, -.16, .52), '#5a4038', s=(1.3, .5, 1), n=8)
    sph(.1, (-.22, -.17, .45), '#5a4038', s=(1, .4, 1), n=8)
    box(.26, .24, .24, (.46, 0, .52), c, b=.07, seg=3)
    box(.12, .2, .13, (.59, 0, .52), '#ffb3ae', b=.05)
    sph(.06, (.36, -.12, .42), GOLD, 'metal', n=8)
    for y in (-.1, .1):
        cyl(.025, .1, (.42, y, .74), '#e8dcc4', r2=.01, n=6, b=0)


def cn_tower():
    lathe([(.75, 0), (.42, .8), (.3, 2.5), (.22, 6.0)], c='#dcdfe6', n=6, smooth=20)
    lathe([(.25, 5.7), (.75, 6.0), (.9, 6.25), (.85, 6.5), (.45, 6.75), (.24, 6.85)], c='#eef1f6', n=28)
    cyl(.88, .16, (0, 0, 6.26), '#e2453c', 'emit', n=28, b=0)
    cyl(.2, 1.2, (0, 0, 6.8), '#dcdfe6', r2=.14, n=12, b=0)
    cyl(.32, .2, (0, 0, 7.9), '#eef1f6', n=18)
    cyl(.09, 1.9, (0, 0, 8.1), '#ffffff', r2=.02, n=8, b=0)


def lighthouse():
    ico(.9, (0, 0, .05), '#a09a94', s=(1.2, 1, .45), noise=.08, sub=2, smooth=25)
    for i in range(5):
        r0, r1 = .5 - .045 * i, .5 - .045 * (i + 1)
        cyl(r0, .55, (0, 0, .3 + .55 * i), (WHITE, '#e2453c')[i % 2], r2=r1, n=20, b=0)
    cyl(.42, .1, (0, 0, 3.05), INK, n=20)
    cyl(.22, .4, (0, 0, 3.15), '#fff0a8', 'emit', n=14, b=0)
    cyl(.34, .3, (0, 0, 3.55), '#e2453c', r2=.03, n=18, b=0)


def moose():
    C = '#8a5a3c'
    box(.8, .36, .42, (0, 0, .5), C, b=.14, seg=3)
    for x in (-.27, .27):
        for y in (-.11, .11):
            cyl(.05, .55, (x, y, 0), '#d9c3a6', n=8, b=0)
    box(.34, .2, .24, (.55, 0, .85), C, b=.08, seg=3)
    for s in (-1, 1):
        with at(.6, s * .08, 1.08, rx=-s * 10):
            for k in range(4):
                tube([(0, 0, 0), (.02 * k - .05, s * .22, .06), (.1 * k - .15, s * .36, .28)], .035, '#ecd9b8', n=6)


def colosseum():
    R1, R2, C = 2.6, 1.7, '#f0d7ab'
    n = 28
    for lvl in range(3):
        z = lvl * .85
        for i in range(n):
            a = 2 * math.pi * i / n
            if lvl == 2 and 12 < i < 21:
                continue
            with at(R1 * math.cos(a), R1 * .82 * math.sin(a), z, rz=math.degrees(a) + 90):
                L = 2 * math.pi * R1 / n
                box(L * .36, .36, .85, (0, 0, 0), C, 'matte', 0)
                box(L * 1.06, .4, .2, (0, 0, .66), shade(C, 1.05), 'matte', .02, 1)
    with at(s=(1, .82, 1)):
        lathe([(R1 - .2, 0), (R1 - .2, 1.7), (R1 - .5, 1.5), (R2, .4), (R2, .15), (0, .15)], c='#dcbb88', f='matte', n=n * 2, smooth=20)
        for k in range(4):
            torus(R2 + .15 + .2 * k, .035, (0, 0, .5 + .28 * k), '#f3dfba', 'matte', n=n * 2, m=5)
        lathe([(R1 + .3, -.02), (R1 + .3, .08), (0, .08)], c='#e6cfa4', f='matte', n=n)


def pisa():
    with at(0, 0, 0, ry=6):
        cyl(.85, .15, c='#e9e2d2', n=28)
        cyl(.62, 4.2, (0, 0, .1), '#f8f3e8', n=24, b=0)
        for i in range(6):
            z = .75 + .62 * i
            cyl(.84, .1, (0, 0, z), '#fffdf6', n=28, b=.02)
            for k in range(14):
                a = 2 * math.pi * k / 14
                cyl(.045, .55, (.76 * math.cos(a), .76 * math.sin(a), z - .54), '#fffdf6', n=6, b=0)
        cyl(.58, .7, (0, 0, 4.35), '#f8f3e8', n=22)
        for k in range(6):
            a = 2 * math.pi * k / 6
            box(.2, .12, .4, (.55 * math.cos(a), .55 * math.sin(a), 4.45), '#8f97ab', b=0, rot=(0, 0, math.degrees(a) + 90))
        cyl(.66, .1, (0, 0, 5.03), '#fffdf6', n=24)


def duomo():
    box(3.0, 1.7, 1.7, c='#fbf3e3', b=.03)
    with at(-.55, 0, 0):
        gable(1.8, 1.7, .5, 1.7, '#b0521f@clay_roof_tiles_03:1.4', .1, .08)
        gable_ends(1.8, 1.7, .5, 1.7, '#fbf3e3')
    with at(.9, 0, 0):
        cyl(1.15, 2.3, c='#fbf3e3', n=8, b=.03, rot=(0, 0, 22.5))
        lathe([(1.2, 2.3), (1.12, 2.9), (.85, 3.5), (.45, 3.95), (.2, 4.1)], c='#b0521f@clay_roof_tiles_03:1.4', n=8, rot=(0, 0, 22.5), smooth=20)
        for k in range(8):
            a = R(45 * k + 22.5)
            tube([(q * math.cos(a), q * math.sin(a), z) for q, z in ((1.22, 2.3), (1.14, 2.9), (.87, 3.5), (.47, 3.95))], .045, WHITE, n=5)
        cyl(.2, .5, (0, 0, 4.05), WHITE, n=8)
        cyl(.24, .35, (0, 0, 4.5), '#b0521f@clay_roof_tiles_03:1.4', r2=.01, n=8, b=0)
        sph(.08, (0, 0, 4.9), GOLD, 'metal', n=8)
    with at(-1.9, .2, 0):
        box(.75, .75, 4.0, c='#fbf3e3', b=.03)
        for z in (1.0, 2.0, 3.0, 3.85):
            box(.85, .85, .1, (0, 0, z), '#e5a58c', b=.02)
        for z in (1.35, 2.35, 3.3):
            win(.2, .5, (0, -.375, z), frame='#7fae94')
    cyl(.32, .05, (-1.0, -.86, 1.25), '#7fae94', n=20, rot=(90, 0, 0))
    box(.5, .1, .9, (-1.0, -.86, 0), '#8a4b2f', b=.03)


def eiffel():
    C, C2 = '#6f5139', '#5f4430'
    legs = lambda z: 1.75 * (1 - z / 8.2) ** 2.3 + .1
    zs = [0, .5, 1.0, 1.5, 2.1, 2.7, 3.4, 4.2, 5.0, 6.0, 7.2]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for off in (0, 1):
                f = lambda z: (legs(z) - off * .42 * (1 - z / 8.2) ** 1.5)
                tube([(sx * f(z), sy * f(z), z) for z in zs], .075, C, n=5)
            tube([(sx * legs(z), sy * (legs(z) - .42 * (1 - z / 8.2) ** 1.5), z) for z in zs], .06, C, n=5)
            tube([(sx * (legs(z) - .42 * (1 - z / 8.2) ** 1.5), sy * legs(z), z) for z in zs], .06, C, n=5)
            for a, b_ in zip(zs[:-3], zs[1:-2]):
                k = lambda z: .42 * (1 - z / 8.2) ** 1.5
                tube([(sx * legs(a), sy * legs(a), a), (sx * (legs(b_) - k(b_)), sy * legs(b_), b_)], .035, C2, n=4, caps=False)
                tube([(sx * (legs(a) - k(a)), sy * legs(a), a), (sx * legs(b_), sy * legs(b_), b_)], .035, C2, n=4, caps=False)
                tube([(sx * legs(a), sy * legs(a), a), (sx * legs(b_), sy * (legs(b_) - k(b_)), b_)], .035, C2, n=4, caps=False)
                tube([(sx * legs(a), sy * (legs(a) - k(a)), a), (sx * legs(b_), sy * legs(b_), b_)], .035, C2, n=4, caps=False)
            box(.75, .75, .25, (sx * 1.6, sy * 1.6, 0), '#e3d9c6', 'matte', .05)
    for z, w in ((1.75, 2.5), (3.7, 1.35), (7.0, .5)):
        box(w, w, .18, (0, 0, z), C, b=.03)
        box(w + .12, w + .12, .06, (0, 0, z + .16), '#d3a877', b=0)
    for r in range(4):
        with at(rz=90 * r):
            tube([(1.05 * math.cos(R(a)), -1.22, .75 + .95 * math.sin(R(a))) for a in range(0, 181, 15)], .05, C, n=5)
    cyl(.06, 1.1, (0, 0, 7.2), C, r2=.02, n=6, b=0)
    sph(.09, (0, 0, 8.3), '#fff0a8', 'emit', n=8)


def arc_triomphe():
    C = '#efe0c2@large_sandstone_blocks:.7:.7'
    for s in (-1, 1):
        box(.85, 1.3, 2.2, (s * .95, 0, 0), C, b=.03)
        box(.6, .12, .9, (s * .95, -.66, .5), shade(C, .92), b=.04)
    wall([(-.55, 0)] + [(.55 * math.cos(R(180 - a)), .55 * math.sin(R(180 - a))) for a in range(0, 181, 15)][1:-1] + [(.55, 0), (.55, .75), (-.55, .75)], 1.3, (0, -.65, 1.45), C, b=0)
    box(2.95, 1.45, .14, (0, 0, 2.15), shade(C, 1.05), b=.03)
    box(2.75, 1.3, .65, (0, 0, 2.28), C, b=.03)
    for i in range(9):
        cyl(.1, .06, (-1.15 + .29 * i, -.66, 2.6), shade(C, .9), n=10, b=0, rot=(90, 0, 0))
    box(2.95, 1.45, .12, (0, 0, 2.92), shade(C, 1.05), b=.03)


def louvre():
    box(1.9, 1.9, .06, c='#d9d2c4', f='matte', b=0)
    cyl(1.15, 1.25, (0, 0, .05), '#9fdcf5', 'win', r2=0, n=4, b=0, rot=(0, 0, 45))
    for k in range(4):
        a = R(45 + 90 * k)
        tube([(1.16 * math.cos(a), 1.16 * math.sin(a), .05), (0, 0, 1.33)], .03, WHITE, n=5)
        b_ = a + math.pi / 2
        for t in (.25, .5, .75):
            q = [(1.16 * (1 - t) * math.cos(x), 1.16 * (1 - t) * math.sin(x), .05 + 1.28 * t) for x in (a, b_)]
            tube(q, .014, WHITE, n=4)
            u = [(1.16 * ((1 - t) * math.cos(a) + t * math.cos(b_)), 1.16 * ((1 - t) * math.sin(a) + t * math.sin(b_)), .06)]
            tube([u[0], tuple(1.16 * (1 - t) * v for v in (math.cos(a), math.sin(a))) + (.05 + 1.28 * t,)], .014, WHITE, n=4)
            tube([u[0], tuple(1.16 * t * v for v in (math.cos(b_), math.sin(b_))) + (.05 + 1.28 * (1 - t),)], .014, WHITE, n=4)


def windmill():
    cyl(.75, 2.3, c='#fff3dd', r2=.52, n=20)
    cyl(.68, .7, (0, 0, 2.3), '#96401b@clay_roof_tiles_03:1.4', r2=.05, n=20, b=0)
    box(.36, .1, .7, (0, -.68, 0), '#8a4b2f', b=.03)
    with at(0, -.72, 2.35, ry=20):
        cyl(.1, .3, (0, .1, 0), '#8a5a3c', n=10, rot=(90, 0, 0))
        for k in range(4):
            with at(ry=90 * k):
                box(.08, .05, 1.7, (0, -.12, 0), '#8a5a3c', b=0)
                box(.36, .03, 1.2, (.2, -.12, .45), WHITE, 'matte', 0)


def lavender(w=3, rows=4, L=2.4, c='#9a78e0'):
    for i in range(rows):
        for k in range(int(L / .26)):
            ico(.15, (-w / 2 + w * (i + .5) / rows, -L / 2 + .26 * k, .12), c if k % 2 else shade(c, 1.12), sub=1, s=(1, 1, 1.15))


def castle():
    hill(4.2, 2.6, '#6fb765', .8)
    W, B = '#fbf6ec', '#46586e@roof_slates_02:1.2'
    def tw(x, y, z, r, h, rh):
        cyl(r, h, (x, y, z), W, n=18)
        cyl(r * 1.18, .1, (x, y, z + h - .1), '#e8dcc6', n=18)
        cyl(r * 1.3, rh, (x, y, z + h), B, r2=.02, n=18, b=0)
        for a in (-60, -100, -20):
            with at(x + r * math.cos(R(a)), y + r * math.sin(R(a)), z + h * .62, rz=a + 90):
                box(r * .35, .06, .26, c='#46597f', f='win', b=0)
    with at(0, 0, 2.2):
        box(2.6, 1.3, 1.6, c=W, b=.03)
        gable(2.6, 1.3, .8, 1.6, B, .08, .08)
        gable_ends(2.6, 1.3, .8, 1.6, W)
        for i in range(4):
            for z in (.35, .95):
                win(.18, .32, (-.95 + .63 * i, -.65, z), frame='#e8dcc6', glass='#6d8fc0')
        tw(1.35, -.2, -.4, .42, 3.6, 1.3)
        tw(-1.4, -.4, -.4, .36, 2.5, 1.0)
        tw(-1.0, .6, 0, .3, 3.6, 1.1)
        tw(.55, .75, 0, .24, 3.9, .9)
        box(1.0, .7, 1.1, (-.1, -1.0, -.4), '#d9785a', b=.03)
        box(.36, .1, .6, (-.1, -1.37, -.35), '#6b4230', b=.03)
        for s in (-1, 1):
            tw(-.1 + s * .5, -1.2, -.6, .18, 1.5, .5)


def brandenburg():
    C = '#eddcb8@large_sandstone_blocks:.7:.7'
    box(4.2, 1.5, .18, c='#d9c9a5', f='matte', b=.03)
    for i in range(6):
        x = -1.75 + .7 * i
        for y in (-.5, .5):
            cyl(.15, 1.75, (x, y, .18), C, n=14, b=0)
            box(.4, .4, .1, (x, y, 1.9), C, b=.02)
            box(.4, .4, .08, (x, y, .16), C, b=.02)
        box(.14, 1.0, 1.7, (x, 0, .2), shade(C, .95), b=0)
    box(4.2, 1.5, .35, (0, 0, 1.98), C, b=.03)
    box(3.3, 1.3, .4, (0, 0, 2.32), C, b=.03)
    box(4.35, 1.6, .08, (0, 0, 2.28), shade(C, 1.05), b=.02)
    box(1.4, .9, .22, (0, 0, 2.7), shade(C, 1.05), b=.03)
    G = '#5fae98'
    for i in range(4):
        with at(-.45 + .3 * i, -.2, 2.92):
            box(.13, .42, .2, (0, 0, .2), G, 'metal', .05)
            box(.1, .16, .26, (0, -.24, .32), G, 'metal', .04)
            for y in (-.14, .14):
                box(.05, .05, .22, (0, y, 0), G, 'metal', 0)
    cyl(.1, .5, (0, .3, 2.92), G, 'metal', n=10)
    sph(.11, (0, .3, 3.5), G, 'metal', n=10)


def fernsehturm():
    lathe([(.6, 0), (.34, .5), (.24, 2), (.18, 5.2)], c='#e4e6ec', n=20)
    sph(.72, (0, 0, 5.6), '#c9d2e0', 'metal', n=26)
    cyl(.735, .16, (0, 0, 5.52), '#5d86b8', 'win', n=26, b=0)
    cyl(.14, .5, (0, 0, 6.2), '#e4e6ec', n=12, b=0)
    for i in range(6):
        cyl(.08 - .008 * i, .36, (0, 0, 6.7 + .36 * i), ('#ff5a4f', WHITE)[i % 2], n=10, b=0)


def turbine(s=1):
    with at(s=s):
        cyl(.1, 3.4, c=WHITE, r2=.06, n=12, b=0)
        box(.16, .4, .16, (0, 0, 3.4), WHITE, b=.05)
        with at(0, -.24, 3.48, ry=15):
            for k in range(3):
                with at(ry=120 * k):
                    wall([(-.05, 0), (.07, 0), (.12, .35), (.02, 1.6), (-.02, 1.6)], .04, (0, 0, .05), WHITE, b=0)
            sph(.1, (0, 0, 0), WHITE, n=10)


def kingdom_centre():
    w = 1.15
    poly = [(-w, 0), (w, 0), (w * .95, 5.2)]
    # inverted parabolic arch cut
    arch = [(w * .9, 7.6)] + [(.62 * math.cos(R(a)), 6.9 - 1.75 * math.sin(R(a))) for a in range(0, 181, 15)] + [(-w * .9, 7.6), (-w * .95, 5.2)]
    wall(poly + arch, .95, (0, -.475, 0), '#4f9fd0', 'win', 0)
    box(1.35, .5, .22, (0, 0, 7.05), '#dfe7f0', b=.05)
    for z in [.4 + .42 * i for i in range(12)]:
        box(2 * w * (1 - z * .0095) + .03, 1.0, .05, (0, 0, z), '#dbeefa', b=0)
    box(3.0, 1.6, .7, c='#eadcc0', b=.05)


def faisaliah():
    for k in range(4):
        a = R(45 + 90 * k)
        tube([(q * math.cos(a), q * math.sin(a), z) for q, z in ((1.05, 0), (.95, 1.8), (.7, 3.6), (.3, 5.4), (.03, 6.6))], .09, '#dfe4ec', n=6)
    cyl(1.25, 4.1, c='#6fb3d8', f='win', r2=.72, n=4, b=0, rot=(0, 0, 45)) 
    for i in range(9):
        z = .3 + .44 * i
        cyl(1.27 - .128 * z, .07, (0, 0, z), WHITE, n=4, b=0, rot=(0, 0, 45))
    sph(.42, (0, 0, 4.75), GOLD, 'metal', n=22)


def fort():
    C = '#deb27b@large_sandstone_blocks:.7:.7'
    box(3.6, 2.4, 1.3, c=C, f='matte', b=.06, taper=.97)
    for x in (-1.75, 1.75):
        for y in (-1.15, 1.15):
            cyl(.6, 2.2, (x, y, 0), C, 'matte', r2=.48, n=18, b=.05)
            for k in range(8):
                a = 2 * math.pi * k / 8
                box(.16, .12, .22, (x + .42 * math.cos(a), y + .42 * math.sin(a), 2.15), C, 'matte', .02, rot=(0, 0, math.degrees(a) + 90))
    for i in range(7):
        box(.24, .16, .24, (-1.05 + .35 * i, -1.1, 1.28), C, 'matte', .03, taper=.6)
    box(.75, .12, .95, (0, -1.2, 0), '#7b4e2e', 'matte', .03)
    for x in (-.9, .9):
        for i in range(3):
            box(.1, .1, .1, (x + .16 * (i - 1), -1.2, .85), '#7b4e2e', 'matte', 0)


def camel():
    C = '#d9a566'
    box(.85, .36, .36, (0, 0, .6), C, b=.13, seg=3)
    sph(.24, (-.02, 0, .95), C, s=(1, .75, 1), n=12)
    for x in (-.28, .28):
        for y in (-.11, .11):
            cyl(.05, .65, (x, y, 0), C, n=8, b=0)
    tube(spline([(.36, 0, .75), (.6, 0, .72), (.7, 0, 1.0), (.72, 0, 1.25)], 4), .08, C, n=8)
    box(.3, .17, .17, (.82, 0, 1.2), C, b=.06, seg=3)
    box(.36, .42, .06, (-.02, 0, .98), '#d8433a', b=.02)
    box(.2, .44, .03, (-.02, 0, 1.05), GOLD, b=.01)


def elephant_rock():
    C = '#b9784d@rock_face_03:.25'
    ico(1.5, (0, .2, 1.7), C, s=(1.25, .8, .8), noise=.06, sub=3, smooth=60)
    ico(.75, (-1.0, .2, .55), C, s=(1, 1, 1.4), noise=.06, seed=2, smooth=60)
    ico(.7, (.9, .3, .5), C, s=(1.1, 1, 1.3), noise=.06, seed=3, smooth=60)
    tube(spline([(1.6, 0, 1.9), (2.35, 0, 1.6), (2.5, 0, .8), (2.4, 0, -.1)], 4), .5, C, 'matte', 9, r2=.3)
    ico(1.6, (0, .2, .05), '#c99a68@sand_01:.3', s=(1.6, 1, .22), noise=.05, seed=4, smooth=60)


def pagoda():
    cyl(1.35, .25, c='#d9d2c8', f='matte', n=8)
    z = .25
    for i in range(5):
        r = 1.0 - .13 * i
        cyl(r * .78, .75, (0, 0, z), '#c93a30', n=8, b=0)
        for k in range(8):
            a = R(45 * k)
            cyl(.05, .75, (r * .8 * math.cos(a), r * .8 * math.sin(a), z), '#8f231f', n=6, b=0)
            if k % 2 == 0:
                with at(r * .74 * math.cos(a + R(22.5)), r * .74 * math.sin(a + R(22.5)), z + .18, rz=45 * k + 22.5 + 90):
                    box(.22, .06, .36, c='#ffe3a0', f='win', b=0)
        prof = [(r * 1.5, z + .78), (r * 1.52, z + .84), (r * 1.15, z + .94), (r * .82, z + 1.12), (r * .6, z + 1.16)]
        lathe(prof, c='#3e7a6b', n=8, smooth=20)
        for k in range(8):
            a = R(45 * k)
            tube([(r * 1.1 * math.cos(a), r * 1.1 * math.sin(a), z + .96), (r * 1.5 * math.cos(a), r * 1.5 * math.sin(a), z + .84), (r * 1.68 * math.cos(a), r * 1.68 * math.sin(a), z + .96)], .04, GOLD, n=5)
        z += 1.05
    lathe([(.3, z + .05), (.12, z + .3), (.2, z + .45), (.08, z + .6), (.03, z + 1.3), (0, z + 1.32)], c=GOLD, f='metal', n=14)


def pearl_tower():
    for k in range(3):
        a = R(90 + 120 * k)
        tube([(1.35 * math.cos(a), 1.35 * math.sin(a), 0), (.42 * math.cos(a), .42 * math.sin(a), 2.0)], .1, '#d5dbe6', n=8)
        cyl(.13, 5.2, (.3 * math.cos(a), .3 * math.sin(a), .4), '#d5dbe6', n=10, b=0)
    for z, r in ((1.9, .85), (5.2, .62), (6.7, .28)):
        sph(r, (0, 0, z), '#e0457b', 'gloss', n=26)
        cyl(r * 1.02, r * .16, (0, 0, z - r * .08), '#ffd9e6', 'win', n=26, b=0)
    for z in (3.0, 3.5, 4.0, 4.5):
        sph(.2, (0, 0, z), '#e0457b', 'gloss', n=14)
    cyl(.15, 1.0, (0, 0, 5.7), '#d5dbe6', n=10, b=0)
    cyl(.07, 1.9, (0, 0, 6.8), '#d5dbe6', r2=.015, n=8, b=0)


def great_wall(pts, h=.9):
    C = '#a89a80@stone_brick_wall_001:.7'
    P = spline(pts, 5)
    for i, (a, b_) in enumerate(zip(P, P[1:])):
        d = b_ - a
        L = math.hypot(d.x, d.y)
        ang = math.degrees(math.atan2(d.y, d.x))
        m = (a + b_) / 2
        with at(m.x, m.y, m.z - .7, rz=ang):
            box(L + .16, .62, h + .7, c=C, f='matte', b=0)
            for s in (-1, 1):
                box(L * .5, .1, .2, (0, s * .26, h + .7), shade(C, 1.06), 'matte', 0)
    for i in range(0, len(P), 5):
        q = P[i]
        with at(q.x, q.y, q.z - .8):
            box(1.05, 1.05, h + 1.6, c=shade(C, .97), f='matte', b=.03)
            for k in (-.35, 0, .35):
                for s in (-1, 1):
                    box(.2, .12, .2, (k, s * .47, h + 1.6), C, 'matte', 0)
                    box(.12, .2, .2, (s * .47, k, h + 1.6), C, 'matte', 0)
            for s in (-.22, .22):
                box(.18, .06, .3, (s, -.53, h + .95), '#5d4a3c', 'matte', 0)


def paifang():
    for x in (-1.5, -.6, .6, 1.5):
        h = 2.3 if abs(x) < 1 else 1.75
        cyl(.13, h, (x, 0, .1), '#d8362f', n=14, b=0)
        box(.42, .5, .25, (x, 0, 0), '#cfc8c0', 'matte', .04)
    box(1.5, .18, .4, (0, 0, 1.95), '#2f6f8f', b=.02)
    box(.9, .22, .28, (0, 0, 2.0), GOLD, b=.02)
    for s in (-1, 1):
        box(1.05, .16, .3, (s * 1.05, 0, 1.45), '#2f6f8f', b=.02)
        with at(s * 1.08, 0, 0):
            curved_roof(1.0, .5, .32, 1.85, '#3e7a6b', .1, GOLD)
    curved_roof(1.5, .6, .42, 2.42, '#3e7a6b', .14, GOLD)


def lantern(z=0):
    lathe([(0, .0), (.14, .02), (.24, .16), (.24, .3), (.14, .44), (0, .46)], (0, 0, z), '#ff4338', 'emit', n=12)
    cyl(.1, .05, (0, 0, z + .44), GOLD, n=10, b=0)
    cyl(.02, .2, (0, 0, z - .18), GOLD, n=5, b=0)


def lantern_post():
    cyl(.05, 1.7, c='#8f231f', n=8, b=0)
    box(.9, .07, .07, (0, 0, 1.65), '#8f231f', b=.01)
    for s in (-.36, .36):
        with at(s, 0, 1.1):
            lantern()


def bamboo(seed=0):
    rnd = random.Random(seed)
    for i in range(6):
        x, y, h = rnd.uniform(-.45, .45), rnd.uniform(-.3, .3), rnd.uniform(1.5, 2.4)
        cyl(.05, h, (x, y, 0), '#7fbf4d', 'matte', n=6, b=0)
        for k in range(4):
            ico(.17, (x + rnd.uniform(-.2, .2), y + rnd.uniform(-.2, .2), h - .28 * k), '#69b04a', sub=1, s=(1.4, 1, .55))


def market(c='#e2453c'):
    box(1.3, .7, .6, c='#c98f5c', b=.03)
    for i in range(6):
        sph(.1, (-.5 + .2 * i, -.15, .64), ('#ff8a2a', '#e2453c', '#7fbf4d')[i % 3], n=8)
    for x in (-.65, .65):
        for y in (-.35, .35):
            cyl(.03, 1.3, (x, y, 0), WHITE, n=6, b=0)
    for i in range(6):
        with at(-.625 + .25 * i, 0, 1.3, rx=12):
            box(.25, 1.0, .06, c=(c, WHITE)[i % 2], b=.01)


def fountain():
    cyl(.95, .3, c='#e6dcc8', n=28)
    cyl(.82, .06, (0, 0, .27), '#59c3f0', 'win', n=28, b=0)
    cyl(.12, .8, (0, 0, .25), '#e6dcc8', n=12)
    lathe([(0, 1.0), (.42, 1.1), (.45, 1.18), (0, 1.14)], c='#e6dcc8', n=20)
    for k in range(6):
        a = R(60 * k)
        tube([(q * math.cos(a), q * math.sin(a), z) for q, z in ((.02, 1.45), (.2, 1.5), (.4, 1.25), (.55, .8), (.62, .32))], .03, '#d6f3ff', 'gloss', 5)


def vineyard(rows=4, L=2.6, c='#7bb04a'):
    for i in range(rows):
        for k in range(int(L / .3)):
            ico(.17, (-.9 + .6 * i, -L / 2 + .3 * k, .22), shade(c, 1 + .1 * (k % 2)), sub=1, s=(.8, 1, 1.2))


def cablecar():
    box(1.5, .7, .3, (0, 0, .15), '#b3312a', b=.05)
    box(1.35, .6, .55, (0, 0, .45), '#f8e7c0', b=.04)
    for i in range(4):
        box(.25, .62, .34, (-.5 + .33 * i, 0, .55), GLASS, 'win', 0)
    box(1.6, .78, .1, (0, 0, 1.0), '#b3312a', b=.03)
    box(.8, .4, .12, (0, 0, 1.1), GOLD, b=.03)
