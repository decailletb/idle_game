"""The eight company HQs, modelled after real-world references (1 unit = 4 m)."""
from city_parts import *

LIME = '#d9c7a3@large_sandstone_blocks:.6:.8'
CONC = '#c9c6be@concrete_wall_008:.6'
WHT = '#eceae4@painted_plaster_wall:.6:.5'
DARK = '#2e3138'
PAVE = '#c8c0b2@concrete_pavers_02:.5'
TIMBER = '#a8764a@wood_planks:.8'


def pane(w, h, p, side='f', glass='#8fb9d0', rz=None):
    with at(*p, rz={'f': 0, 'r': 90, 'b': 180, 'l': -90}[side] if rz is None else rz):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(q) for q in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h))])
        return kit._emit(bm, mat(glass, 'win'))


def wallrun(L, h, floors, bays, wall, p, rz, pier=.12, span=.3, dep=.1, glass='#8fb9d0', mull=None, mc=DARK, finish='matte', top=None, sill=False):
    """One facade: recessed glass panes behind real piers and spandrels.
    p = centre bottom of the wall line, outward = local -y."""
    fh, bw = h / floors, L / bays
    with at(*p, rz=rz):
        for j in range(floors):
            for i in range(bays):
                x = -L / 2 + bw * (i + .5)
                pane(bw - pier * .6, fh - span * .6, (x, dep, j * fh + span * .3), 'f', glass)
                if mull:
                    mx, mz = mull
                    for k in range(1, mx):
                        box(.028, .05, fh - span, (x - bw / 2 + pier / 2 + (bw - pier) * k / mx, dep - .02, j * fh + span / 2), mc, 'soft', 0)
                    for k in range(1, mz):
                        box(bw - pier, .05, .028, (x, dep - .02, j * fh + span / 2 + (fh - span) * k / mz), mc, 'soft', 0)
                if sill:
                    box(bw - pier + .06, .1, .05, (x, -.02, j * fh + span / 2 - .05), '#d9d0bf', 'soft', 0)
        for j in range(floors + 1):
            z0 = max(0, j * fh - span / 2)
            z1 = min(h, j * fh + span / 2)
            box(L, dep, z1 - z0, (0, dep / 2, z0), wall, finish, 0)
        for i in range(bays + 1):
            x = max(-L / 2 + pier / 4, min(L / 2 - pier / 4, -L / 2 + bw * i))
            box(pier if 0 < i < bays else pier / 2, dep + .02, h, (x, dep / 2 - .01, 0), wall, finish, 0)


def block(w, d, h, floors, bx, by, wall, z=0, core='#55585f', **k):
    with at(0, 0, z):
        dp = k.get('dep', .1)
        box(w - 2 * dp - .06, d - 2 * dp - .06, h, c=core, f='matte', b=0)
        wallrun(w, h, floors, bx, wall, (0, -d / 2, 0), 0, **k)
        wallrun(w, h, floors, bx, wall, (0, d / 2, 0), 180, **k)
        wallrun(d, h, floors, by, wall, (w / 2, 0, 0), 90, **k)
        wallrun(d, h, floors, by, wall, (-w / 2, 0, 0), -90, **k)


def roof(w, d, z, wall, h=.22, t=.1, deck='#8d8b87@gravel_concrete:.8'):
    box(w, d, .05, (0, 0, z - .02), deck, 'matte', 0)
    for s in (-1, 1):
        box(w, t, h, (0, s * (d / 2 - t / 2), z), wall, 'matte', .01)
        box(t, d, h, (s * (w / 2 - t / 2), 0, z), wall, 'matte', .01)


def hvac(x, y, z, s=1, rz=0):
    with at(x, y, z, rz, s):
        box(.62, .4, .36, (0, 0, .05), '#b7babd', b=.01)
        for q in (-.16, .16):
            cyl(.12, .04, (q, 0, .41), '#3b3e44', n=14, b=0)
        box(.66, .05, .05, (0, .15, 0), '#6b6d70', b=0)
        box(.66, .05, .05, (0, -.15, 0), '#6b6d70', b=0)
        box(.8, .12, .12, (.6, 0, .1), '#a9adb1', b=.02)


def pad(w=7.6, d=6.0, c=PAVE, curb='#b9b4aa@concrete_wall_008:.6'):
    ext(rrect(w, d, .35), .05, (0, 0, .0), curb, 'matte', .01, 1)
    ext(rrect(w - .16, d - .16, .3), .02, (0, 0, .045), c, 'matte', 0)


def lawn(w, d, x, y):
    ext(rrect(w, d, min(w, d) * .3), .035, (x, y, .05), '#6d8240@aerial_grass_rock:.3', 'matte', .01, 1)


def hedge(x0, y0, x1, y1, h=.26, w=.2):
    L = math.hypot(x1 - x0, y1 - y0)
    if real.REAL:
        n = int(L / .22) + 1
        real.leaves([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, h * .5, .17, w * .7, h * .55) for i in range(n + 1)], int(1100 * L), .03, '#3f5c2b', int(x0 * 9 + y0))
    else:
        with at((x0 + x1) / 2, (y0 + y1) / 2, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))):
            box(L, w, h, c='#4f6d34', f='matte', b=0)


def parked(x, y, rz, c, kind='car'):
    with at(x, y, .05, rz):
        vehicle(c, kind)


def vehicle(c='#b8bcc2', kind='car'):
    """Realistic little car, length ~1.12 (4.5 m) along +x."""
    body = [(-.56, .1), (-.56, .24), (-.5, .29), (-.3, .3), (.24, .29), (.5, .25), (.56, .2), (.56, .1)]
    if kind == 'bus':
        box(2.8, .64, .66, (0, 0, .1), c, 'gloss', .05, 3)
        box(2.7, .655, .26, (0, 0, .4), '#1c222b', 'win', .02)
        xs = (-.85, .9)
    elif kind == 'truck':
        box(1.5, .6, .62, (-.25, 0, .16), '#e4e4e0', 'soft', .02)
        box(.45, .56, .42, (.76, 0, .1), c, 'gloss', .06, 3)
        box(.12, .5, .16, (.95, 0, .32), '#1c222b', 'win', .02)
        xs = (-.7, .72)
    else:
        wall(body, .48, (0, -.24, 0), c, 'gloss', .045, 3)
        wall([(-.36, .28), (-.24, .42), (.08, .43), (.28, .28)], .4, (0, -.2, 0), '#161b22', 'win', .03, 2)
        wall([(-.25, .405), (-.22, .435), (.07, .445), (.11, .415)], .37, (0, -.185, 0), c, 'gloss', .01, 1)
        if kind == 'taxi':
            box(.14, .08, .05, (-.08, 0, .44), '#ffe9a6', 'emit', .01)
        xs = (-.35, .34)
    e = {'bus': 1.4, 'truck': 1.0}.get(kind, .56)
    for s in (-1, 1):
        box(.02, .1, .05, (e, s * .16, .19), '#fff3d0', 'emit', 0)
        box(.02, .1, .05, (-e if kind != 'bus' else -1.4, s * .16, .2), '#c81e14', 'emit', 0)
        for q in xs:
            cyl(.095, .07, (q, s * .22 + .035 * (1 if s > 0 else 1), .095), '#17181b', 'matte', n=16, b=.01, rot=(90, 0, 0))
            cyl(.055, .075, (q, s * .22 + .0375, .095), '#a9adb3', 'metal', n=10, b=0, rot=(90, 0, 0))


# ------------------------------------------------------------------- sites --

def garage():
    SID = '#dcd6c6@white_planks_clean:.7'
    RF = '#5b5653@grey_roof_tiles_02:1.1'
    TR = '#f0eee8'
    ext(rrect(7.6, 6.0, .3), .05, c='#6d8240@aerial_grass_rock:.3', f='matte', b=.01, seg=1)
    box(2.2, 3.0, .03, (2.0, -1.55, .05), '#bcb7ac@concrete_pavement:.6', 'matte', 0)     # driveway
    box(.5, 1.3, .03, (-.3, -2.2, .05), '#bcb7ac@concrete_pavers_02:.8', 'matte', 0)
    with at(-.95, .75, .05):
        box(4.1, 3.0, .12, c='#8d877d@stone_brick_wall_001:.9', f='matte', b=0)
        box(4.0, 2.9, 1.0, c=SID, f='matte', b=0)
        gable_ends(4.0, 2.9, .95, 1.0, SID, 'matte')
        gable(4.0, 2.9, .95, 1.0, RF, .2, .07, 'matte')
        for x in (-1.98, 1.98):
            for y in (-1.44, 1.44):
                box(.07, .07, 1.0, (x, y, 0), TR, b=0)
        for x in (-1.45, -.55):
            pane(.52, .5, (x, -1.46, .38), 'f')
            box(.03, .03, .5, (x, -1.465, .38), TR, b=0)
            box(.52, .03, .03, (x, -1.465, .62), TR, b=0)
            for s in (-1, 1):
                box(.05, .04, .6, (x + s * .285, -1.46, .33), TR, b=0)
                box(.13, .03, .56, (x + s * .39, -1.46, .35), '#3c5a68@wood_shutter:2', 'matte', 0)
            for z in (.33, .88):
                box(.66, .05, .05, (x, -1.46, z), TR, b=0)
        box(.36, .05, .78, (.62, -1.45, .1), '#7c2f25@wooden_garage_door:1:.4', 'soft', .01)
        for s in (-1, 1):
            box(.05, .06, .84, (.62 + s * .21, -1.45, .1), TR, b=0)
            box(.06, .06, .85, (.62 + s * .5, -2.0, .06), TR, b=0)                      # porch posts
        box(1.2, .62, .06, (.62, -1.75, .04), '#9b8a74@wood_floor_deck:1', 'matte', 0)
        with at(.62, -1.75, .92, rx=16):
            box(1.35, .8, .05, c=RF, f='matte', b=0)
        pane(.5, .45, (-2.01, .2, .4), 'l')
        box(.34, .34, .8, (-1.1, .7, 1.45), '#8a4a38@red_brick:1.6', 'matte', 0)
        box(.4, .4, .05, (-1.1, .7, 2.25), '#8d877d', 'matte', 0)
        hedge(-1.95, -1.75, -.1, -1.75, .2, .18)
    with at(2.0, .45, .05):
        box(2.2, 2.6, .95, c=SID, f='matte', b=0)
        with at(rz=90):
            gable_ends(2.6, 2.2, .75, .95, SID, 'matte')
            gable(2.6, 2.2, .75, .95, RF, .2, .07, 'matte')
        box(1.72, .06, .84, (0, -1.3, 0), TR, b=0)
        box(1.56, .07, .1, (0, -1.31, .68), '#5d4630@wooden_garage_door:.8', 'matte', 0)     # door rolled up
        box(1.56, .5, .68, (0, -1.08, 0), '#15161a', 'matte', 0)
        box(.95, .22, .04, (.05, -1.36, .3), '#a8764a@wood_planks:1', 'matte', 0)
        for x in (-.32, .45):
            box(.05, .2, .3, (x, -1.36, 0), '#33353a', b=0)
        for x in (-.12, .18):
            box(.24, .02, .15, (x, -1.345, .38), '#9fd8ff', 'emit', 0)
        box(.1, .1, .1, (-.62, -1.38, .98), '#ffe2a8', 'emit', .02)
        box(.1, .1, .1, (.98, -1.38, .7), '#ffe2a8', 'emit', .02)
    parked(1.55, -2.0, 90, '#8c2f2a')
    # basketball hoop, mailbox, bins
    cyl(.025, 1.0, (3.25, -1.7, .05), '#3b3e44', n=8, b=0)
    box(.5, .03, .32, (3.25, -1.74, .95), '#f2f2f0', b=0)
    torus(.1, .012, (3.25, -1.87, 1.0), '#d8542a', n=14, m=5)
    box(.05, .05, .34, (-1.0, -2.75, .05), '#6b4a33', b=0)
    box(.2, .11, .11, (-1.0, -2.75, .39), '#c9ccd0', b=.03)
    for i, c in enumerate(('#2f5b46', '#2d4a73')):
        box(.2, .22, .3, (3.35, -.6 - .28 * i, .05), c, b=.02)
    hedge(-3.6, -2.75, -1.35, -2.75, .22)
    hedge(-3.65, -2.6, -3.65, 2.5, .3)
    tree(-2.9, -1.9, .95, '#5fbf5a', seed=3)
    tree(3.2, 2.35, 1.15, '#5fbf5a', seed=5)
    tree(-3.0, 2.5, 1.2, '#5fbf5a', seed=9)


def loft():
    BR = '#8f4a36@red_brick:.8'
    ST = '#cbbfa9@concrete_wall_008:.7'
    w, d, h = 5.0, 3.7, 4.2
    pad()
    with at(-.7, .75, .06):
        block(w, d, 1.0, 1, 5, 3, ST, pier=.2, span=.22, dep=.14, mull=(2, 1), mc='#2b2f33')
        block(w, d, h - 1.0, 3, 5, 3, BR, z=1.0, pier=.26, span=.34, dep=.13, mull=(4, 4), mc='#23272b', sill=True)
        box(w + .16, d + .16, .1, (0, 0, .95), ST, 'matte', .02)
        box(w + .2, d + .2, .1, (0, 0, h - .02), ST, 'matte', .02)
        for i in range(26):
            box(.09, .14, .12, (-w / 2 + .1 + i * (w - .2) / 25, -d / 2 - .03, h - .16), ST, 'matte', 0)
        roof(w, d, h + .06, BR, .3)
        tank(1.5, .85, h + .08, .82, '#8a6a4c@wood_planks:1.4', '#5a4a3f@roof_3:1')
        hvac(-1.5, .9, h + .08)
        hvac(-1.5, .2, h + .08)
        box(.9, .8, .62, (.1, 1.1, h + .08), '#a3a19c', 'matte', 0)
        for i in range(3):
            with at(-.6 + .62 * i, -.6, h + .08):
                wall([(-.26, 0), (.26, 0), (.26, .32)], .9, (0, -.45, 0), '#9d9a94', 'matte', 0)
                with at(0, 0, .17, ry=-31.6):
                    box(.5, .8, .02, c='#8fb9d0', f='win', b=0)
        # entrance canopy + sign + fire escape
        box(1.5, .55, .05, (-1.0, -d / 2 - .27, .92), '#26292e', b=0)
        text('LOFT WORKS', .2, (-1.0, -d / 2 - .56, 1.05), '#ffd9a0', 'emit', .02)
        for i in range(3):
            z = 1.32 + 1.067 * i
            box(1.5, .42, .03, (1.55, -d / 2 - .22, z), '#2b2f33', b=0)
            for q in (0, .16, .3):
                box(1.5, .015, .015, (1.55, -d / 2 - .43, z + q), '#2b2f33', b=0)
            for k in range(9):
                box(.014, .014, .3, (.8 + .1875 * k, -d / 2 - .43, z), '#2b2f33', b=0)
            if i:
                tube([(1.0, -d / 2 - .3, z - 1.05), (2.0, -d / 2 - .3, z)], .03, '#2b2f33', n=4)
                tube([(1.0, -d / 2 - .2, z - 1.05), (2.0, -d / 2 - .2, z)], .03, '#2b2f33', n=4)
        for x in (-2.0, 0, 1.4):
            with at(x, -d / 2 - .02, .72):
                box(.05, .12, .14, c='#2b2f33', b=0)
                sph(.05, (0, -.09, .05), '#ffdca0', 'emit', n=8)
    tree(3.05, -1.0, 1.05, seed=2)
    tree(3.05, 1.2, 1.1, seed=4)
    lamp(-3.45, -2.5, .85)
    lamp(3.4, -2.5, .85)
    parked(-1.9, -2.45, 0, '#c9ccd0')
    parked(-.4, -2.45, 0, '#22384f')
    for i in range(4):
        box(.6, .05, .04, (1.55, -2.35 + .14 * i, .24), TIMBER, 'matte', 0)
    box(.05, .5, .2, (1.35, -2.14, .05), '#2b2f33', b=0)
    box(.05, .5, .2, (1.75, -2.14, .05), '#2b2f33', b=0)


def paloalto():
    pad()
    w, d, n, fh = 5.8, 3.5, 4, .92
    with at(-.1, .85, .06):
        for i in range(n):
            z = i * fh
            ox = (.0, .22, -.12, .16)[i]
            with at(ox, 0, z):
                wallrun(w - .5, fh - .16, 1, 14, '#d8dadb', (0, -d / 2 + .32, 0), 0, pier=.035, span=.02, dep=.05, finish='soft')
                wallrun(w - .5, fh - .16, 1, 14, '#d8dadb', (0, d / 2 - .2, 0), 180, pier=.035, span=.02, dep=.05, finish='soft')
                wallrun(d - .52, fh - .16, 1, 8, '#d8dadb', (w / 2 - .25, .06, 0), 90, pier=.035, span=.02, dep=.05, finish='soft')
                wallrun(d - .52, fh - .16, 1, 8, '#d8dadb', (-w / 2 + .25, .06, 0), -90, pier=.035, span=.02, dep=.05, finish='soft')
                box(w - .7, d - .8, fh - .2, c='#4a4d52', f='matte', b=0)
                box(w + .1, d + .1, .05, (0, 0, fh - .2), TIMBER, 'matte', 0)      # timber soffit
                box(w + .12, d + .12, .15, (0, 0, fh - .15), WHT, 'matte', .012)
                if i < n - 1:                                                       # terrace glass + planting
                    for k in range(9):
                        x = -w / 2 + .35 + k * (w - .7) / 8
                        pane(.6, .22, (x, -d / 2 - .02, fh), 'f', '#bcd6df')
                    hedge(-w / 2 + .2, -d / 2 + .13, w / 2 - .2, -d / 2 + .13, .16, .12) if i % 2 == 0 else None
        z = n * fh
        for r in range(2):
            for k in range(6):
                with at(-2.2 + .72 * k, -.75 + .85 * r, z, rx=14):
                    box(.66, .68, .03, (0, 0, .14), '#111d38', 'gloss', 0)
                    for q in (-.17, 0, .17):
                        box(.005, .68, .032, (q, 0, .141), '#9aa3b0', b=0)
        box(1.1, 1.4, .5, (2.1, .5, z), '#c7c9ca', 'matte', 0)
        hvac(2.1, -.8, z)
        box(1.9, 1.0, .07, (0, -d / 2 - .4, .78), WHT, 'matte', .01)
        for s in (-1, 1):
            cyl(.03, .78, (s * .85, -d / 2 - .8, 0), '#d8dadb', 'metal', n=10, b=0)
        text('PALO ALTO', .2, (0, -d / 2 - .92, .93), '#f7f7f5', 'emit', .02)
    lawn(2.4, .9, -2.4, -2.35)
    lawn(2.4, .9, 2.4, -2.35)
    for x, s in ((-3.2, 1.35), (-2.1, 1.15), (2.0, 1.2), (3.2, 1.4)):
        palm(x, -2.35, s, seed=int(x * 3) + 9)
    hedge(-3.3, -1.75, -1.5, -1.75, .18)
    hedge(1.5, -1.75, 3.3, -1.75, .18)


def campus():
    """Bay View style: dragon-scale solar canopies over a glass hall."""
    ext(rrect(7.6, 6.0, .3), .05, c='#6d8240@aerial_grass_rock:.3', f='matte', b=.01, seg=1)
    ext(rrect(7.0, 2.0, .6), .03, (0, -1.9, .045), PAVE, 'matte', 0)

    def canopy(x, y, w, d, h, sag, rot=0):
        with at(x, y, 0, rot):
            n, m = 18, 12
            f = lambda u, v: h * (1 - .55 * (2 * u - 1) ** 2) * (1 - .30 * (2 * v - 1) ** 2) - sag * math.exp(-((u - .5) * 6) ** 2) * .0 + .30 * (abs(2 * u - 1) ** 3) * (1 - abs(2 * v - 1))
            P = lambda u, v: ((u - .5) * w * (1 - .1 * (2 * v - 1) ** 2), (v - .5) * d * (1 - .12 * (2 * u - 1) ** 2), f(u, v))
            bm = bmesh.new()
            V = [[bm.verts.new(P(i / n, j / m)) for j in range(m + 1)] for i in range(n + 1)]
            for i in range(n):
                for j in range(m):
                    bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            kit._emit(bm, mat('#d9dadb', 'soft'), smooth=60)
            # solar shingles
            bm = bmesh.new()
            for i in range(n * 2):
                for j in range(m * 2):
                    u0, u1, v0, v1 = i / n / 2 + .003, (i + 1) / n / 2 - .003, j / m / 2 + .004, (j + 1) / m / 2 - .004
                    vs = []
                    for u, v, lift in ((u0, v0, .035), (u1, v0, .035), (u1, v1, .012), (u0, v1, .012)):
                        q = P(u, v)
                        vs.append(bm.verts.new((q[0], q[1], q[2] + lift)))
                    bm.faces.new(vs)
            kit._emit(bm, mat('#8fa0b4', 'win'), smooth=5)
            # glazed hall
            for s in (-1, 1):
                for i in range(1, n - 1):
                    a, b_ = P(i / n, (0 if s < 0 else 1)), P((i + 1) / n, (0 if s < 0 else 1))
                    hh = min(a[2], b_[2]) - .04
                    if hh > .2:
                        pane((b_[0] - a[0]) * .94, hh, ((a[0] + b_[0]) / 2, a[1] * .93, 0), 'f' if s < 0 else 'b')
                        box(.03, .05, hh, (a[0], a[1] * .93, 0), '#e6e6e3', b=0)
            box(w * .82, d * .8, h * .42, c='#4a4d52', f='matte', b=0)
    canopy(-1.95, .95, 3.7, 3.4, 1.85, .2)
    canopy(1.75, 1.1, 3.6, 3.2, 1.6, .2)
    canopy(.1, .1, 2.6, 2.5, 2.35, .2)
    for i, c in enumerate(('#2f7fd6', '#d23b30', '#e8b021', '#2f9a55')):                  # campus bikes
        with at(-3.1 + .36 * i, -1.75, .08, 70):
            for q in (-.13, .13):
                torus(.085, .01, (q, 0, .09), '#17181b', rot=(90, 0, 0), n=14, m=4)
            tube([(-.13, 0, .09), (-.03, 0, .24), (.1, 0, .25), (.13, 0, .09)], .012, c, 'gloss', 5)
            tube([(-.03, 0, .24), (-.05, 0, .31)], .014, '#17181b', n=5)
    for x in (-1.0, .4, 1.8):
        cyl(.16, .02, (x, -2.1, .25), '#d9d4c8', n=16, b=0)
        cyl(.015, .7, (x, -2.1, .05), '#e6e6e3', n=6, b=0)
        cyl(.36, .16, (x, -2.1, .68), ('#c8402f', '#e8b021', '#2f7fd6')[int(x + 1)], 'matte', r2=.01, n=8, b=0)
        for k in range(4):
            a = R(90 * k + 45)
            box(.1, .1, .14, (x + .28 * math.cos(a), -2.1 + .28 * math.sin(a), .05), '#6b4a33', b=0)
    for x, y, s in ((-3.3, -2.5, 1.1), (3.3, -2.4, 1.2), (3.4, -.9, 1.0), (-.3, 2.6, 1.2), (3.2, 2.6, 1.1)):
        tree(x, y, s, seed=int(x * 5) + 30)
    box(1.5, .1, .32, (2.6, -2.75, .05), WHT, 'matte', .01)
    text('campus', .24, (2.6, -2.82, .23), '#2f7fd6', 'gloss', .02)


def tower():
    """Tapered glass skyscraper after Salesforce Tower."""
    pad()
    H, F, n = 13.2, 40, 44
    r0 = 1.62
    k = lambda z: 1 if z < .45 * H else (1 - .52 * ((z / H - .45) / .55) ** 2.3)
    plan = rrect(2 * r0, 2 * r0, .62, 10)
    with at(0, .75, .06):
        N = len(plan)
        # curtain wall: one quad per bay and floor (each its own glass tint)
        bm = bmesh.new()
        fh = H / F
        for j in range(F):
            z0, z1 = j * fh + .035, (j + 1) * fh - .035
            for i in range(N):
                a, b_ = plan[i], plan[(i + 1) % N]
                L = math.hypot(b_[0] - a[0], b_[1] - a[1])
                m = max(1, round(L / .17))
                for q in range(m):
                    p0 = [a[t] + (b_[t] - a[t]) * q / m for t in (0, 1)]
                    p1 = [a[t] + (b_[t] - a[t]) * (q + 1) / m for t in (0, 1)]
                    bm.faces.new([bm.verts.new((p[0] * k(z), p[1] * k(z), z)) for p, z in ((p0, z0), (p1, z0), (p1, z1), (p0, z1))])
        kit._emit(bm, mat('#7fa9c6', 'win'), smooth=5)
        for j in range(F + 1):
            z = j * fh
            ext([(x * k(z) * 1.02, y * k(z) * 1.02) for x, y in plan], .06, (0, 0, z - .03), '#c9ced2', 'soft', 0)
        for i in range(0, N, 1):
            a = plan[i]
            tube([(a[0] * k(z) * 1.012, a[1] * k(z) * 1.012, z) for z in [H * t / 16 for t in range(17)]], .016, '#dfe3e6', 'soft', 4, caps=False)
        # open lattice crown
        for q in range(5):
            z = H + .22 * q
            s = k(H) * (1 - .05 * q)
            pts = [(x * s, y * s, z) for x, y in plan[::2]]
            tube(pts, .02, '#dfe3e6', 'soft', 4, closed=True)
        ext([(x * k(H) * .8, y * k(H) * .8) for x, y in plan], .8, (0, 0, H), '#ffe7c0', 'emit', 0)
        for i in range(0, N, 2):
            a = plan[i]
            tube([(a[0] * k(H), a[1] * k(H), H), (a[0] * k(H) * .8, a[1] * k(H) * .8, H + .95)], .016, '#dfe3e6', n=4)
        # lobby
        with at(0, 0, 0):
            box(4.1, 3.9, .12, (0, 0, .82), WHT, 'matte', .01)
            for s in (-1, 1):
                for i in range(6):
                    cyl(.05, .82, (-1.85 + .74 * i, s * 1.85, 0), '#d8dadb', 'metal', n=10, b=0)
        text('SKYLINE', .3, (0, -2.0, .92), '#ffffff', 'emit', .03)
    # neighbour mid-rise for scale
    with at(-2.85, 1.4, .06):
        block(1.5, 2.6, 4.6, 10, 4, 7, '#b9a88f@concrete_wall_008:.6', pier=.09, span=.16, dep=.07)
        roof(1.5, 2.6, 4.6, '#b9a88f@concrete_wall_008:.6')
        hvac(0, .4, 4.62, .8)
    with at(2.9, 1.5, .06):
        block(1.4, 2.4, 3.2, 7, 4, 6, '#8d949b', pier=.05, span=.12, dep=.05, finish='soft')
        roof(1.4, 2.4, 3.2, '#8d949b')
        hvac(0, -.3, 3.22, .8)
    for x in (-3.2, -1.9, 1.9, 3.2):
        tree(x, -2.2, .85, seed=int(x * 3) + 20)
    parked(-.5, -2.6, 0, '#e2b01e', 'taxi')
    lamp(-2.6, -2.6, .8)
    lamp(2.6, -2.6, .8)


def seattle():
    """The Spheres plus two Denny Triangle blocks."""
    pad()
    with at(-2.35, 1.0, .06):
        block(2.5, 3.0, 6.4, 15, 7, 8, '#5b6672', pier=.05, span=.13, dep=.05, finish='soft')
        roof(2.5, 3.0, 6.4, '#5b6672')
        hvac(-.4, .4, 6.42)
        hvac(-.4, -.4, 6.42)
        box(1.0, .9, .5, (.55, .5, 6.42), '#9aa0a5', 'matte', 0)
        text('cloud', .5, (0, -1.56, 5.9), '#ffffff', 'emit', .03)
    with at(2.2, 2.0, .06):
        block(2.8, 1.6, 4.2, 10, 8, 4, '#b8b2a6@concrete_wall_008:.6', pier=.1, span=.16, dep=.07)
        roof(2.8, 1.6, 4.2, '#b8b2a6@concrete_wall_008:.6')
        hvac(.5, 0, 4.22)
    for x, y, r in ((-.35, -.55, .92), (1.15, -.35, 1.28), (2.65, -.6, .9)):
        with at(x, y, .06):
            if real.REAL:
                real.leaves([(0, 0, r * .55, r * .62, r * .62, r * .5), (.1, .1, r * 1.05, r * .4, r * .4, r * .4)], 3500, .05, '#3f6a30', int(x * 9))
            sphere_lattice(r)
    ext(rrect(5.0, 1.2, .3), .16, (1.1, -1.9, .06), '#8b8378@stone_brick_wall_001:.9', 'matte', .01)
    hedge(-1.2, -1.75, 3.4, -1.75, .34, .24)
    hedge(-1.2, -2.05, 3.4, -2.05, .3, .24)
    for x in (-3.3, -2.2):
        tree(x, -1.9, .95, seed=int(x * 7) + 60)
    pine(3.45, .9, 1.15, seed=5)
    lamp(-1.6, -2.6, .8)
    lamp(3.4, -2.6, .8)


def sphere_lattice(r):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, r * .8))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.12], context='VERTS')
    es = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
    if real.REAL:
        bmesh.ops.split_edges(bm, edges=bm.edges[:])
        m = bpy.data.materials.get('spheres')
        if m is None:
            m = bpy.data.materials.new('spheres')
            m['finish'], m['hex'] = 'win', '#9fb8bd'
            m.use_nodes = True
            nt = m.node_tree
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            g, t, mx, fr = (nt.nodes.new(k) for k in ('ShaderNodeBsdfGlossy', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader', 'ShaderNodeFresnel'))
            g.inputs['Roughness'].default_value = .03
            t.inputs[0].default_value = (.72, .84, .84, 1)
            fr.inputs[0].default_value = 1.9
            nt.links.new(fr.outputs[0], mx.inputs[0])
            nt.links.new(t.outputs[0], mx.inputs[1])
            nt.links.new(g.outputs[0], mx.inputs[2])
            nt.links.new(mx.outputs[0], out.inputs[0])
        kit._emit(bm, m, smooth=5)
        for a, b_ in es:
            tube([a, b_], .016, '#dfe3e3', n=4, caps=False)
    else:
        kit._emit(bm, mat('#7f9a90', 'win'), smooth=5)


def nyc():
    """Flatiron wedge in limestone and terracotta."""
    pad(c='#b3aea5@concrete_pavers_02:.5')
    S = '#cdb892@large_sandstone_blocks:.7:.7'
    S2 = '#bda67f@large_sandstone_blocks:.7:.7'
    P0, P1, P2, P3 = (-.28, -2.2), (.28, -2.2), (2.05, 2.6), (-2.05, 2.6)
    sc = lambda k: [(x * k, (y - .6) * k + .6) for x, y in (P0, P1, P2, P3)]
    levels = [(0, 1.5, 2, 1.0, S2), (1.5, 5.4, 11, 1.0, S), (6.9, 1.3, 2, 1.0, S2)]
    with at(.35, .1, .06):
        ext(sc(.93), 8.2, c='#55585f', f='matte', b=0)
        for z, h, fl, k, c in levels:
            pts = sc(k)
            for a, b_, bays in ((P0, P1, 1), (P1, P2, 11), (P2, P3, 9), (P3, P0, 11)):
                L = math.hypot(b_[0] - a[0], b_[1] - a[1])
                ang = math.degrees(math.atan2(b_[1] - a[1], b_[0] - a[0]))
                wallrun(L, h, fl, bays, c, ((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2, z), ang, pier=.2 if fl > 2 else .16, span=.2 if fl > 2 else .18, dep=.1, mull=(1, 2), mc='#4b4238')
        for z, k, h in ((1.45, 1.045, .1), (1.55, 1.025, .06), (6.85, 1.05, .1), (8.2, 1.07, .12), (8.32, 1.12, .12), (8.44, 1.16, .07), (4.2, 1.015, .05)):
            ext(sc(k), h, (0, 0, z), S, 'matte', .01, 1)
        for a, b_ in ((P1, P2), (P3, P0)):
            for i in range(30):
                t = (i + .5) / 30
                with at((a[0] + (b_[0] - a[0]) * t) * 1.06, ((a[1] + (b_[1] - a[1]) * t) - .6) * 1.06 + .6, 8.18, rz=math.degrees(math.atan2(b_[1] - a[1], b_[0] - a[0]))):
                    box(.07, .16, .14, c=S2, f='matte', b=0)
        ext(sc(.99), .22, (0, 0, 8.5), S2, 'matte', .01)
        tank(.5, 1.7, 8.7, .7, '#7a5d43@wood_planks:1.4', '#4a4038@roof_3:1')
        hvac(-.7, 1.7, 8.72)
        box(.8, .7, .5, (0, .7, 8.7), '#8a5a45@red_brick:1.6', 'matte', 0)
    with at(-3.05, 1.35, .06):
        block(1.4, 2.9, 3.9, 5, 3, 5, '#7d4031@red_brick:.9', pier=.24, span=.36, dep=.08, mull=(1, 2), sill=True)
        roof(1.4, 2.9, 3.9, '#7d4031@red_brick:.9', .28)
        box(1.55, .16, .16, (0, -1.47, 4.05), '#5d5148', 'matte', .01)
        hvac(0, .5, 3.92, .8)
    with at(3.2, 1.8, .06):
        block(1.1, 2.2, 5.4, 9, 3, 5, '#9a8f80@brick_wall_04:.9', pier=.2, span=.28, dep=.08, mull=(1, 2))
        roof(1.1, 2.2, 5.4, '#9a8f80@brick_wall_04:.9')
    for x, y, a, c, k in ((-2.2, -2.45, 0, '#e2b01e', 'taxi'), (-.95, -2.5, 0, '#17181b', 'car'), (2.5, -2.45, 0, '#e2b01e', 'taxi')):
        parked(x, y, a, c, k)
    for x, y in ((-2.2, -1.4), (2.6, -1.2), (-1.9, -.4)):
        tree(x, y, .85, seed=int(x * 11) + 90)
    lamp(-3.3, -1.9, .8)
    lamp(3.4, -1.9, .8)
    cyl(.05, .18, (1.4, -2.0, .06), '#a8291f', n=10)


def orbital():
    """Coastal launch complex: orbital booster, tower and tank farm."""
    ext(rrect(7.6, 6.0, .3), .05, c='#a39d92@concrete_floor_worn_001:.4', f='matte', b=.01, seg=1)
    ext(ngon(8, 1.75, 22.5), .5, (.1, .55, .05), '#8e8a83@concrete_wall_006:.6', 'matte', .03)
    box(.9, 3.0, .34, (.1, -1.0, .05), '#5d5a55@concrete_wall_006:.6', 'matte', .02)
    cyl(.62, .1, (.1, .55, .55), '#2b2c30', n=30, b=.01)
    with at(.1, .55, .72):
        lathe([(.0, 0), (.4, 0), (.42, .06), (.42, 5.3), (.42, 7.2), (.4, 7.9), (.33, 8.6), (.2, 9.15), (.07, 9.42), (0, 9.46)], c='#e4e5e4', f='soft', n=40, smooth=40)
        cyl(.425, .75, (0, 0, 5.25), '#17181b', 'soft', n=40, b=0)
        cyl(.424, .1, (0, 0, .5), '#5b5d61', 'soft', n=40, b=0)
        for z in (1.6, 2.9, 4.1, 6.6, 7.6):
            cyl(.4235, .025, (0, 0, z), '#8a8d90', 'soft', n=40, b=0)
        for i in range(4):
            with at(rz=45 + 90 * i):
                wall([(.41, .1), (.55, .06), (.5, 1.9), (.41, 2.1)], .16, (0, -.08, 0), '#17181b', 'soft', .02)
                box(.24, .2, .03, (.54, 0, 5.75), '#9aa0a5', 'metal', 0)
        with at(0, -.425, 3.6, rx=0):
            text('ISV', .34, (0, 0, .3), '#1d3f7a', 'soft', .01)
        for i in range(9):
            a = 2 * math.pi * i / 8
            q = .24 if i < 8 else 0
            lathe([(.05, 0), (.085, -.16), (.075, -.16), (.04, 0)], (q * math.cos(a), q * math.sin(a), .02), '#3b3d42', 'metal', 12)
    # service tower: real lattice
    with at(1.65, .75, .05):
        C = '#7f3a2c'
        for x in (-.42, .42):
            for y in (-.42, .42):
                box(.075, .075, 10.4, (x, y, 0), C, b=0)
        for i in range(17):
            z = .62 * i + .1
            for s in (-1, 1):
                box(.84, .05, .05, (0, s * .42, z), C, b=0)
                box(.05, .84, .05, (s * .42, 0, z), C, b=0)
                a, b_ = (1, -1) if i % 2 else (-1, 1)
                if i < 16:
                    tube([(a * .42, s * .42, z), (b_ * .42, s * .42, z + .62)], .02, C, n=4, caps=False)
                    tube([(s * .42, a * .42, z), (s * .42, b_ * .42, z + .62)], .02, C, n=4, caps=False)
            if i % 2 == 0:
                box(.8, .8, .03, (0, 0, z), '#6d6f72', 'matte', 0)
        for z in (3.4, 6.0, 8.0):
            box(1.1, .2, .16, (-.86, -.05, z), '#c9ccd0', b=.01)
        cyl(.03, 1.8, (0, 0, 10.4), '#d8dadb', n=8, b=0)
        sph(.06, (0, 0, 12.2), '#ff3b2a', 'emit', n=10)
    for x, y in ((-3.2, 2.4), (3.4, 2.5)):                                               # lightning masts
        lathe([(.12, 0), (.02, 7.4)], (x, y, .05), '#d8dadb', 'soft', 6)
        sph(.05, (x, y, 7.45), '#ff3b2a', 'emit', n=8)
    for x, y in ((-2.9, -1.3), (-2.9, .2)):                                              # cryo tanks
        for k in range(6):
            a = R(60 * k)
            cyl(.035, .6, (x + .48 * math.cos(a), y + .48 * math.sin(a), .05), '#8a8d90', n=6, b=0)
        sph(.62, (x, y, .92), '#e9e9e6', 'soft', n=32)
        torus(.63, .015, (x, y, .92), '#9aa0a5', n=32, m=5)
    for i in range(3):
        cyl(.26, 1.7, (-1.55 - .0 * i, -.75 + .62 * i, .05), '#dfe0de', 'soft', n=22, b=.06)
    with at(2.5, -1.9, .05):
        block(1.9, 1.1, .8, 2, 6, 3, '#d8d5ce@concrete_wall_008:.6', pier=.08, span=.14, dep=.05)
        roof(1.9, 1.1, .8, '#d8d5ce@concrete_wall_008:.6', .1)
        with at(.4, .1, .86, rz=-30, rx=-40):
            lathe([(0, 0), (.2, .03), (.38, .13), (.37, .15), (.2, .05), (0, .02)], c='#f0f0ee', n=26)
            sph(.03, (0, 0, .3), '#8a8d90', n=6)
        text('MISSION CONTROL', .13, (0, -.58, .92), '#ffffff', 'emit', .01)
    parked(-.9, -2.4, 0, '#e9e9e6', 'truck')
    for y in (-2.0, -1.4):
        tube([(-2.4, y + .9, .14), (-.3, y + .9, .14)], .035, '#c9ccd0', 'metal', 8)


def for_sale():
    ext(rrect(7.6, 6.0, .3), .04, c='#a08a68@gravel_ground_01:.35', f='matte', b=.01, seg=1)
    # chain-link fence
    for (x0, y0), (x1, y1) in (((-3.7, -2.9), (-1.2, -2.9)), ((1.2, -2.9), (3.7, -2.9)), ((-3.7, -2.9), (-3.7, 2.9)), ((3.7, -2.9), (3.7, 2.9)), ((-3.7, 2.9), (3.7, 2.9))):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(2, round(L / .8))
        for i in range(n + 1):
            cyl(.018, .5, (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, 0), '#a9adb1', 'metal', n=6, b=0)
        for z in (.1, .22, .34, .48):
            tube([(x0, y0, z), (x1, y1, z)], .006 if z < .4 else .012, '#a9adb1', 'metal', 4)
    # billboard
    for s in (-1, 1):
        box(.09, .09, 1.7, (s * 1.0, -.6, 0), '#6b4a33@wood_planks:1.5', 'matte', 0)
    box(2.7, .08, 1.35, (0, -.68, .85), '#f1efe9', 'soft', .01)
    box(2.74, .05, .3, (0, -.70, 1.92), '#c5372c', 'soft', 0)
    text('$', .85, (0, -.74, 1.4), '#1f7a4d', 'soft', .02)
    for i in range(3):
        sph(.05, (-1 + i, -.95, 2.32), '#ffe2a8', 'emit', n=8)
        tube([(-1 + i, -.66, 2.2), (-1 + i, -.95, 2.34)], .012, '#2b2f33', n=4)
    for x, y, r, s in ((-2.2, 1.2, .8, 1), (-1.2, 1.6, .55, 2), (2.3, 1.3, .7, 3)):
        ico(r, (x, y, -.12), '#8f7a5c@brown_mud_dry:.8', s=(1.4, 1.1, .5), noise=.05, seed=s, sub=3)
    for x, y in ((2.6, -1.5), (-2.8, -1.7), (1.4, 2.2)):
        bush(x, y, .7)
    for i in range(3):
        for j in range(3 - i):
            cyl(.13, 1.2, (1.2 + .27 * j + .135 * i, .7, .16 + .23 * i), '#9d9a94@concrete_wall_008:1', 'matte', n=14, b=0, rot=(90, 0, 0))


def works():
    CC = '#aeaaa2@concrete_wall_006:.6'
    ext(rrect(7.6, 6.0, .3), .04, c='#94805f@brown_mud_dry:.35', f='matte', b=.01, seg=1)
    for fl in range(4):
        z = .05 + fl * .92
        box(4.4, 3.2, .12, (-.7, .6, z), CC, 'matte', 0)
        for x in (-2.7, -1.35, 0, 1.3):
            for y in (-.8, .6, 2.0):
                if fl < 3:
                    box(.17, .17, .8, (x, y, z + .12), CC, 'matte', 0)
                else:
                    for a in (-.05, .05):
                        for b_ in (-.05, .05):
                            cyl(.01, .5, (x + a, y + b_, z + .12), '#8a4a2c', n=4, b=0)
        if fl < 3:
            box(1.0, .7, .8, (-.7, .7, z + .12), CC, 'matte', 0)
    # scaffolding with safety net
    for i in range(6):
        x = -3.0 + .92 * i
        for y in (-1.15, -1.5):
            cyl(.018, 3.6, (x, y, .05), '#a9adb1', 'metal', n=5, b=0)
    for j in range(4):
        z = .85 + .85 * j
        box(4.7, .36, .03, (-.7, -1.32, z), '#9b7a50@wood_planks:1.5', 'matte', 0)
        tube([(-3, -1.5, z + .3), (1.6, -1.5, z + .3)], .012, '#a9adb1', n=4)
    for j in (1, 2):
        box(1.8, .01, .8, (-2.0 + 1.9 * (j - 1), -1.52, .87 + .85 * j), '#2f7a50', 'matte', 0)
    # tower crane
    with at(2.75, 1.3, .05):
        Y = '#d99a1c'
        box(1.0, 1.0, .25, c=CC, f='matte', b=0)
        for x in (-.16, .16):
            for y in (-.16, .16):
                box(.045, .045, 8.6, (x, y, .2), Y, b=0)
        for i in range(24):
            z = .25 + i * .355
            s = 1 if i % 2 else -1
            for q in (-.16, .16):
                tube([(-.16 * s, q, z), (.16 * s, q, z + .355)], .013, Y, n=4, caps=False)
                tube([(q, -.16 * s, z), (q, .16 * s, z + .355)], .013, Y, n=4, caps=False)
        box(.3, .3, .34, (.22, -.2, 8.75), '#e9e9e6', b=.02)
        box(.22, .02, .18, (.22, -.36, 8.84), '#1c222b', 'win', 0)
        for s0, s1, h in ((0, -6.4, .3), (0, 2.0, .3)):
            n = int(abs(s1) / .32)
            for i in range(n):
                xa, xb = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
                xm = (xa + xb) / 2
                tube([(xa, -.12, 8.9), (xm, 0, 9.16), (xb, -.12, 8.9)], .012, Y, n=4, caps=False)
                tube([(xa, .12, 8.9), (xm, 0, 9.16), (xb, .12, 8.9)], .012, Y, n=4, caps=False)
            for y, z in ((-.12, 8.9), (.12, 8.9), (0, 9.16)):
                tube([(s0, y, z), (s1, y, z)], .02, Y, n=4)
        box(.5, .4, .5, (1.75, 0, 8.55), CC, 'matte', 0)
        tube([(0, 0, 9.1), (0, 0, 10.0)], .03, Y, n=5)
        tube([(0, 0, 10.0), (-4.6, 0, 9.18)], .008, '#17181b', n=4)
        tube([(0, 0, 10.0), (1.8, 0, 9.18)], .008, '#17181b', n=4)
        tube([(-4.1, 0, 8.9), (-4.1, 0, 5.4)], .008, '#17181b', n=4)
        box(.9, .14, .14, (-4.1, 0, 5.26), '#8a4a2c', 'soft', 0)
    parked(1.0, -2.3, 0, '#d99a1c', 'truck')
    ico(.7, (3.0, -1.4, -.1), '#8f7a5c@brown_mud_dry:.8', s=(1.2, 1.2, .55), noise=.05, sub=3)
    for i in range(6):
        with at(-3.4 + .5 * i, -2.6, .04):
            box(.44, .03, .34, c=('#c5372c', '#f1efe9')[i % 2], b=0)
    box(1.3, .5, .5, (-3.0, 2.4, .04), '#3f6fa0@corrugated_iron:1', 'matte', 0)
    for i in range(2):
        cone(.1 + .5 * i, -2.75, .6)


SITES = dict(garage=garage, loft=loft, paloalto=paloalto, campus=campus, tower=tower, seattle=seattle, nyc=nyc, orbital=orbital)
