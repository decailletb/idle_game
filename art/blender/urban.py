"""Dense city fabric around the company lots: mid-rises, shops, towers, people."""
import os
import sites as S
from landmarks import *

GL, GL2 = '#7fa3b8', '#6d8796'
BRICK, LIMEST, PLAST, CONCR = '@red_brick:1.0', '@large_sandstone_blocks:.6:.5', '@painted_plaster_wall:.6:.5', '@concrete_wall_008:.6'
# wall colours, share of modern blocks, pitched roof colour (None = flat), tallest tower
STYLE = {
    'us': dict(walls=['#a8543c' + BRICK, '#c9b89a' + PLAST, '#8d4a38' + BRICK, '#d8d2c4' + PLAST], modern=.45, roof=None, top=6.2),
    'ch': dict(walls=['#e6dfd0' + PLAST, '#d9c9a8' + PLAST, '#c7cbc6' + PLAST, '#e9e6de' + PLAST], modern=.25, roof='#6d4a38', top=3.8),
    'ca': dict(walls=['#9b4a36' + BRICK, '#b8a68c' + CONCR, '#7d4235' + BRICK, '#a9adaf' + CONCR], modern=.5, roof=None, top=6.0),
    'it': dict(walls=['#d9a566' + PLAST, '#cf8a5c' + PLAST, '#e3c48c' + PLAST, '#c97b5e' + PLAST], modern=.08, roof='#b0593a', top=3.4),
    'fr': dict(walls=['#dccfb4' + LIMEST, '#e2d8c2' + LIMEST, '#d2c4a6' + LIMEST, '#e6dcc8' + LIMEST], modern=.1, roof='#59636e', top=3.4),
    'de': dict(walls=['#d8c9a4' + PLAST, '#b8664a' + BRICK, '#cfd2cc' + PLAST, '#d6ab7c' + PLAST], modern=.3, roof='#9c4b36', top=4.4),
    'sa': dict(walls=['#d8bd93' + CONCR, '#e6d3b0' + PLAST, '#c9a878' + CONCR, '#eadfc8' + PLAST], modern=.35, roof=None, top=5.8),
    'cn': dict(walls=['#b9b3a6' + CONCR, '#c98f74' + PLAST, '#d5cfc2' + PLAST, '#9da5a8' + CONCR], modern=.45, roof=None, top=6.6),
}
AWN = ('#b8413a', '#2f6f5a', '#2d5f94', '#d19a3a')
KEEP = []                                      # prototypes parked far below the scene


def shopfront(w, d, i):
    for s in (-1, 1):
        S.pane(w * .4, .42, (s * w * .24, -d / 2 - .015, .08), 'f', '#d8c08a')
        box(w * .42, .26, .035, (s * w * .24, -d / 2 - .13, .55), AWN[(i + (s > 0)) % 4], 'matte', 0, rot=(14, 0, 0))
    box(.3, .04, .5, (0, -d / 2 - .02, 0), '#2e3138', 'soft', 0)


def classic(st, i, w, d, fl):
    fh = .72
    slab(w + .55, d + .55)
    wall = st['walls'][i % 4]
    z = .62
    box(w, d, z, c=wall, f='matte', b=0)
    shopfront(w, d, i)
    h = fl * fh
    S.block(w, d, h, fl, max(3, round(w / .55)), max(3, round(d / .55)), wall, z=z, pier=.26, span=.3, dep=.06, glass=GL2, finish='matte')
    box(w + .1, d + .1, .06, (0, 0, z - .03), '#d9d0bf' + CONCR, 'soft', 0)
    top = z + h
    box(w + .14, d + .14, .08, (0, 0, top), '#d9d0bf' + CONCR, 'soft', 0)
    if st['roof']:
        hip(w, d, .62 if i % 2 else .78, top + .07, st['roof'], .1, .42)
        for q in (-1, 1):
            box(.16, .2, .55, (q * w * .28, d * .1, top + .2), '#a08a78' + BRICK, 'matte', 0)
    else:
        S.roof(w, d, top + .06, wall)
        S.hvac(-w * .15, 0, top + .1, .8, 90 * (i % 2))
        if i % 3 == 0:
            tank(w * .25, d * .2, top + .06, .55)


def modern(st, i, w, d, h):
    fl = max(3, round(h / .68))
    slab(w + .6, d + .6)
    wall = ('#c4c8ca' + CONCR, '#5a6068', '#d8d3c8' + CONCR, '#7b5f4c@wood_planks:.8')[i % 4]
    S.block(w, d, h, fl, max(3, round(w / .5)), max(3, round(d / .5)), wall, pier=.07, span=.16, dep=.05, glass=(GL, '#86b0b4', '#6f8fae')[i % 3], finish='soft')
    S.roof(w, d, h, wall, h=.18)
    if i % 2:
        box(w * .5, d * .5, .5, (0, 0, h), wall, 'soft', .01)
        S.hvac(w * .2, -d * .3, h + .03, .6)
    else:
        S.hvac(-w * .2, 0, h + .03, .8)
        if h > 5:
            cyl(.03, 1.5, (w * .2, d * .2, h), '#c9ccd0', b=0, n=8)


def pavilion(st, i):
    """One-storey cafe or shop with a terrace; low enough to stand in front of a lot."""
    w, d = 2.3, 1.2
    wall = st['walls'][(i + 1) % 4]
    slab(2.9, 2.1, -.25)
    box(w, d, .95, c=wall, f='matte', b=0)
    shopfront(w, d, i)
    S.roof(w, d, .95, wall, h=.12)
    S.hvac(.5, .1, .97, .7)
    for k, x in enumerate((-.8, .1, .9)):
        with at(x, -d / 2 - .55, .03):
            cyl(.015, .5, (0, 0, 0), '#e8e6e0', b=0, n=6)
            lathe([(.27, .42), (.14, .5), (0, .56)], c=AWN[(i + k) % 4] if k != 1 else '#efe9dc', n=8, smooth=10)
            cyl(.11, .02, (0, 0, .19), '#a8764a', b=0, n=10)


def slab(w, d, y=0):
    box(w, d, .05, (0, y, -.01), S.PAVE, 'matte', 0)
    box(w + .08, d + .08, .04, (0, y, -.02), '#a9a49a' + CONCR, 'matte', 0)


def person(i):
    """1.75 m pedestrian, a dozen pixels tall in the picture."""
    c = ('#2f4f7a', '#8c2f2a', '#e4e0d6', '#3b3f45', '#c79a3c', '#4d7a56')[i % 6]
    sk = ('#e0b08c', '#8a5a3c', '#c98f68')[i % 3]
    for s in (-1, 1):
        box(.045, .05, .2, (s * .03, .03 * s, 0), '#2a303b', 'matte', .01)
        box(.03, .04, .15, (s * .075, -.02 * s, .2), c, 'matte', .01)
    box(.12, .075, .17, (0, 0, .19), c, 'matte', .02)
    sph(.04, (0, 0, .405), sk, n=10)
    sph(.043, (0, .008, .416), ('#2a1d14', '#5a3a22', '#b98a4a')[(i // 2) % 3], s=(1, 1, .8), n=10)


def _proto(name):
    o = take(name)
    o.location = (0, 0, -500)
    KEEP.append(o)
    return o


def _inst(src, x, y, z, rz, s=1.0, sz=1.0):
    o = bpy.data.objects.new('u', src.data)
    o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, R(rz)), (s, s, s * sz)
    bpy.context.scene.collection.objects.link(o)


def fabric(cc, h, used, free, dry, streets, ave):
    """Blocks of buildings on both sides of the lots and behind them.
    used = [(x, y, r)] landmarks; free(x, y, r) = may something stand here."""
    st = STYLE[cc]
    rnd = random.Random(31 + sum(map(ord, cc)))
    low, mid, tall = [], [], []
    for i in range(6):
        classic(st, i, (1.9, 2.2, 2.0)[i % 3], 1.9, 2 + i % 3)
        (low if i % 3 == 0 else mid).append((_proto(f'ul{i}'), .62 + (2 + i % 3) * .72))
    for i in range(6):
        hh = st['top'] * (.5 + .1 * i)
        modern(st, i, (1.8, 2.0, 1.7)[i % 3], (1.8, 1.7, 1.9)[i % 3], hh)
        (mid if hh < 3.4 else tall).append((_proto(f'ut{i}'), hh))
    pav = []
    for i in range(4):
        pavilion(st, i)
        pav.append(_proto(f'pv{i}'))
    ppl = []
    for i in range(6):
        person(i)
        ppl.append(_proto(f'pp{i}'))

    def roomy(x, y, hgt):
        """Do not hide a landmark standing further back."""
        return all(r == 0 or y > b or abs(x - a) > r + 1.3 or hgt < 1.5 for a, b, r in used if b > 17)
    n = 0
    for i, x in enumerate((-10.2, -7.1, -4.1, 4.2, 7.3, 10.3)):      # cafes at the near edge
        if dry(x, -19.4) and (i + len(cc + cc[0])) % 6 != ord(cc[0]) % 6:
            used.append((x, -19.4, 1.5))
            _inst(pav[i % 4], x, -19.4, h(x, -19.4), rnd.choice((0, 0, 180)))
    rows = [y for y in (-18.4, -16.0, -13.6, -7.3, -4.9, 2.9, 5.3, 7.0, 11.8, 14.2, 16.6)] + [19.0, 21.6, 24.2, 26.8, 29.2]
    for y in rows:
        far = y > 17
        cols = ([c for c in range(-10, 11)] if far else [-9, -8, -7, -6, -5, 5, 6, 7, 8, 9])
        for c in cols:
            x = c * 2.5 + (1.2 if far and rows.index(y) % 2 else 0) + rnd.uniform(-.12, .12)
            if not far:
                x = math.copysign(12.55 + (abs(c) - 5) * 2.45, c)
            if cc == 'ch' and far and rnd.random() < .45 or rnd.random() < .10:
                continue                                      # gardens
            if not free(x, y, 1.15) or any(abs(y - s) < 2.35 for s in streets) or far and abs(x - ave(y)) < 2.3 or h(x, y) > 1.6 or cc == 'us' and y > 23 and -6.5 < x < 6.5:
                continue
            if far:
                pool = tall + mid if y > 24 and rnd.random() < .6 else mid + low
            else:
                pool = low + mid if y < -10 or x < 0 and y < 8 else mid + (tall if abs(x) > 14 or y > 8 else low)
            src, hgt = rnd.choice(pool)
            if not roomy(x, y, hgt):
                src, hgt = rnd.choice(low)
                if not roomy(x, y, 1.4) and rnd.random() < .6:
                    continue
            used.append((x, y, 1.0))
            _inst(src, x, y, h(x, y) - .03, rnd.choice((0, 0, 90, -90)) if not far else rnd.choice((0, 0, 0, 90)), 1.0, rnd.uniform(.94, 1.08))
            n += 1
    m = 0
    for _ in range(400):                                      # people on the pavements
        if m >= 90:
            break
        if rnd.random() < .5:
            y = rnd.uniform(-19, 16)
            x = ave(y) + rnd.choice((-1, 1)) * rnd.uniform(1.1, 1.38)
            if any(abs(y - s) < 1.3 for s in streets) or abs(y + .75) < 2.6:
                continue
            a = rnd.choice((0, 180))
        else:
            x = rnd.uniform(-15, 15)
            y = rnd.choice(streets) + rnd.choice((-1, 1)) * rnd.uniform(.98, 1.22)
            if abs(x - ave(y)) < 1.4:
                continue
            a = rnd.choice((90, -90))
        if not dry(x, y):
            continue
        _inst(rnd.choice(ppl), x, y, .02, a + rnd.uniform(-25, 25), rnd.uniform(.95, 1.12))
        m += 1
    print('URBAN', cc, n, 'buildings', m, 'people')
