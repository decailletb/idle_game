"""Item icons, app icon, Gabriel and the player's portrait cards (transparent or
studio-backed PNGs in $ISV_TMP/ico, packed by scripts/gen-emoji-font.py).

  icons.py item <name> | gabriel <pose> | player <1..16> | app
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real
from kit import *
import numpy as np
import office, chars

SCR = os.path.join(os.environ.get('ISV_TMP', '/tmp'), 'ico')
PUB = os.path.join(ROOT, 'public/portraits')
os.makedirs(SCR, exist_ok=True)

STATIONS = ('basic', 'standing', 'dual', 'corner')
UPGRADES = ('coffee', 'fiber', 'agile', 'hr', 'chairs', 'synergy', 'mentorship', 'talent', 'moonshot', 'aura')


def rig(k=1.0):
    real.sky('studio_small_08', .75 * k, 40)
    area((-3, -4, 5), (0, 0, .6), 2, 330 * k, '#fff1e0')
    area((4, -3, 2.5), (0, 0, .6), 2, 90 * k, '#dfeaff')
    area((1, 4, 4), (0, 0, .8), 2, 260 * k, '#ffffff')


def coin(r=1.0):
    cyl(r, .2, (0, 0, 0), '#f59a00', 'gloss', n=96, b=.045, seg=4, rot=(90, 0, 0))
    for y in (-.2, 0):
        torus(r * .86, .05, (0, y, 0), '#ffb400', 'gloss', 96, 14, (90, 0, 0))
    text('$', 1.35, (0, -.2, 0), '#ffd447', 'gloss', .07, b=.02)


def item(name):
    reset()
    real.REAL = True
    az, el = -28, 20
    if name == 'coin':
        coin()
        az, el = -24, 8
    elif name in STATIONS:
        office.station(name, True)
        az, el = 148, 24
    else:
        getattr(office, 'p_' + name)()
        if name == 'aura':
            az = -10
    o = take('i')
    rig()
    camera([o] if o else [x for x in bpy.data.objects if x.type == 'MESH'], az, el, 24, 1.02)
    render(f'{SCR}/{name}.png', 256, 256, 64, True, .1)


SKY = [('#c9dcec', '#7d9ab8'), ('#f6d9b8', '#c98a5b'), ('#d5e7d6', '#7ba284'), ('#e2d7f0', '#9184b5'), ('#f3d3cf', '#c07f7c'), ('#cfe6ea', '#6d9faa'), ('#efe3c4', '#b59a5e'), ('#d6d9e2', '#767e92')]


def backed(src, dst, pal):
    """Soft studio backdrop behind a transparent render."""
    from PIL import Image
    im = Image.open(src).convert('RGBA')
    w = im.width
    y, x = np.mgrid[0:w, 0:w] / w
    d = np.clip(np.hypot(x - .42, y - .36) / .85, 0, 1)[..., None] ** 1.2
    a, b = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in pal)
    bg = Image.fromarray((a * (1 - d) + b * d).astype('uint8')).convert('RGBA')
    bg.alpha_composite(im)
    bg.convert('RGB').save(dst, quality=88, method=6)


#           skin       hair      style eye brow mouth beard acc           shirt      fit
PLAYERS = [('#f3c6a3', '#5b3a1e', 1, 0, 1, 1, 0, 'none', '#2b3345', 'senior'),
           ('#8a5a3b', '#1b1a1e', 4, 0, 0, 0, 0, 'none', '#c8443c', 'architect'),
           ('#e0a878', '#17181d', 0, 0, 1, 1, 1, 'glasses', '#e8e6e0', 'architect'),
           ('#ffe0c4', '#a8432a', 2, 0, 0, 1, 0, 'none', '#1f6f5c', None),
           ('#5d3a24', '#121214', 6, 0, 1, 1, 0, 'none', '#f0b429', 'principal'),
           ('#f7cdb4', '#d9b56a', 4, 0, 0, 0, 0, 'glasses', '#33415c', 'mid'),
           ('#c98a5e', '#2b2b2b', 3, 0, 2, 1, 2, 'none', '#3b82f6', 'mid'),
           ('#eebc95', '#8c9099', 0, 0, 1, 0, 3, 'none', '#23262e', 'principal'),
           ('#a9714b', '#3a2416', 2, 0, 0, 1, 0, 'headphones', '#8b5cf6', 'mid'),
           ('#7a4a2b', '#e5e7eb', 7, 0, 1, 1, 3, 'glasses', '#ece8df', 'principal'),
           ('#f9d5b3', '#be185d', 5, 0, 2, 1, 0, 'none', '#1f2937', 'principal'),
           ('#f1c7a8', '#17181d', 4, 0, 0, 1, 0, 'none', '#ec4899', 'senior'),
           ('#d19a6b', '#5b3a1e', 1, 0, 1, 1, 2, 'sunglasses', '#0f766e', None),
           ('#4a2c1a', '#1a1512', 3, 0, 0, 1, 0, 'none', '#ef6b3a', 'architect'),
           ('#ffdcc2', '#c7ccd4', 2, 0, 0, 0, 0, 'glasses', '#7a5cc2', 'senior'),
           ('#eec39c', '#17181d', 6, 0, 2, 1, 0, 'beret', '#e9e4d8', None)]


def shoot(path, obs, look_z, dist, w, exposure=0.0, samples=128, x=0):
    s = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.angle = R(20)
    co = bpy.data.objects.new('c', cam)
    co.location = (x, -dist, look_z + .12)
    co.rotation_euler = (Vector((x, 0, look_z)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    s.collection.objects.link(co)
    s.camera = co
    render(path, w, w, samples, True, exposure)


def player(n):
    reset()
    chars.DETAIL = True
    P = chars.build()
    k = dict(zip(('skin', 'hair', 'hairstyle', 'eye', 'brow', 'mouth', 'beard', 'acc', 'shirt'), PLAYERS[n - 1]))
    obs = chars.person(P, 0, k, 'stand', z=0, rz=(16, -16)[n % 2], fit=PLAYERS[n - 1][9])
    for o in P.values():
        o.hide_render = True
    real.sky('studio_small_08', .45, 40)
    area((-1.7, -2.3, 1.9), (0, 0, .6), .9, 62, '#ffeedd')
    area((1.9, .9, 1.3), (0, 0, .7), .8, 60, '#d9e8ff')
    area((-1.4, 1.5, 1.5), (0, 0, .7), .6, 36, '#fff3dd')
    p = f'{SCR}/player-{n:02d}.png'
    shoot(p, obs, .628, 1.78, 384, .1)
    backed(p, f'{PUB}/player-{n:02d}.webp', SKY[(n - 1) % 8])


def gabriel(pose):
    reset()
    C, G, B = '#f4eee2', '#eab33e', '#4cc4ff'
    dark = '#0c1c30'
    think, cheer, point = pose == 'think', pose == 'cheer', pose == 'point'
    # body
    sph(.33, (0, 0, -.44), C, 'gloss', (1, .88, .96), 64)
    torus(.255, .022, (0, 0, -.2), G, 'metal', 64, 14)
    sph(.075, (0, -.28, -.42), G, 'metal', (1, .5, 1), 32)
    sph(.052, (0, -.305, -.42), '#ffe9a8', 'emit', (1, .5, 1), 32)
    with at(0, 0, 0, 0, 1, 0, (0, 0, 0, 9)[('idle', 'point', 'cheer', 'think').index(pose)]):
        box(.98, .74, .74, (0, 0, -.18), C, 'gloss', .3, 12)
        box(.8, .1, .54, (0, -.345, -.08), dark, 'gloss', .05, 8)
        # face
        up = .035 if think else 0
        sx = .045 if think else 0
        for s in (-1, 1):
            if cheer:
                tube(spline([(s * .19 - .085, -.402, .2), (s * .19, -.402, .285), (s * .19 + .085, -.402, .2)], 10), .021, B, 'emit')
            else:
                sph(.072, (s * .19 + sx, -.39, .22 + up), B, 'emit', (1, .22, 1.18 if not think else 1), 32)
                sph(.022, (s * .19 + sx + .024, -.41, .255 + up), '#ffffff', 'emit', (1, .3, 1), 20)
        if think:
            tube([(-.06, -.402, .06), (.07, -.402, .075)], .015, B, 'emit')
        elif cheer or point:
            w = .12 if cheer else .09
            ext([(math.cos(a) * w, math.sin(a) * w * .95) for a in np.linspace(math.pi, 2 * math.pi, 20)], .012, (0, -.39, .1), B, 'emit', .003, rot=(90, 0, 0))
        else:
            tube(spline([(-.085, -.402, .095), (0, -.402, .045), (.085, -.402, .095)], 10), .017, B, 'emit')
        for s in (-1, 1):
            cyl(.13, .07, (s * .475 + (0 if s > 0 else -.07), 0, .19), G, 'metal', n=48, b=.02, rot=(0, 90, 0))
            sph(.03, (s * .33, -.392, .06), '#ff9db5', 'emit', (1.3, .2, .7), 20)
        cyl(.014, .16, (0, 0, .54), '#c9ccd1', 'metal')
        sph(.045, (0, 0, .72), G, 'metal', n=32)
        with at(0, 0, .86, 0, 1, -12):
            torus(.27, .026, (0, 0, 0), '#ffd970', 'emit', 72, 16)
    # floating mitten hands
    H = dict(idle=[(-.5, -.12, -.5), (.6, -.2, .0)], point=[(-.5, -.12, -.5), (.66, -.34, -.2)], cheer=[(-.66, -.16, .12), (.66, -.16, .12)], think=[(-.5, -.12, -.5), (.2, -.5, -.21)])[pose]
    for x, y, z in H:
        sph(.115, (x, y, z), C, 'gloss', (1, .9, 1), 40)
        torus(.075, .02, (x * .93, y + .05, z - .09), G, 'metal', 40, 12)
    if point:
        cyl(.042, .17, (.74, -.36, -.17), C, 'gloss', n=32, b=.04, seg=6, rot=(0, 78, 0))
    if cheer:
        rnd = random.Random(2)
        for i in range(9):
            a = R(200 + i * 20 + 180)
            ext(star(4, .05, .3), .012, (math.cos(a * 1.0) * .78, -.1, .32 + abs(math.sin(a)) * .5), ('#ffd970', '#ff9db5', '#8fdcff')[i % 3], 'emit', 0, rot=(90, rnd.uniform(0, 60), 0))
    take('g')
    k = .7 if think else 1
    real.sky('studio_small_08', .4 * k, 40)
    area((-2.4, -3.2, 2.4), (0, 0, .1), 1.4, 120 * k, '#ffeedd')
    area((2.6, 1.4, 1.6), (0, 0, .2), 1, 130, '#bfe0ff')
    area((-2, 2, 2), (0, 0, .2), 1, 60, '#fff3dd')
    p = f'{SCR}/gabriel-{pose}.png'
    shoot(p, None, .14, 5.5, 384, 0)
    backed(p, f'{PUB}/gabriel-{pose}.webp', dict(idle=('#8ecbf0', '#2b6aa8'), point=('#9fd8e8', '#2f7f9c'), cheer=('#ffdf9a', '#d98a3a'), think=('#8f94cf', '#363a73'))[pose])


def app():
    reset()
    W = '#fff3d6'
    box(1.5, 1.3, 3.0, (-.3, 0, 0), '#ff8a2a', 'gloss', .16, 8)
    box(1.2, 1.1, 1.9, (.95, .1, 0), '#2f9df0', 'gloss', .15, 8)
    for i in range(2):
        for j in range(3):
            box(.42, .06, .5, (-.62 + i * .64, -.655, .95 + j * .64), W, 'emit', .05, 5)
    for j in range(2):
        for i in range(2):
            box(.27, .06, .34, (.86 + i * .4, -.455, .55 + j * .56), W, 'emit', .04, 5)
    box(.5, .08, .66, (-.3, -.66, 0), '#2a3142', 'gloss', .05, 4)
    box(1.62, 1.42, .14, (-.3, 0, 2.98), '#e66f12', 'gloss', .06, 5)
    cyl(.035, 1.0, (-.3, 0, 3.1), '#e9ecef', 'metal')
    ext([(0, 0), (.72, .22), (0, .46)], .05, (-.28, -.02, 3.56), '#27b765', 'gloss', .015, rot=(90, 0, 0))
    ext(ngon(64, 2.0), .22, (.2, 0, -.22), '#7cc653', 'soft', .08, 5)
    for x, y, r_ in ((-1.35, -.75, .3), (1.6, -.85, .24)):
        cyl(.06, .35, (x, y, 0), '#8a5a35', 'soft')
        sph(r_, (x, y, .52), '#3fa04a', 'soft', n=40)
    o = take('a')
    rig(1.1)
    camera([o], -24, 16, 24, 1.0)
    render(f'{SCR}/app.png', 640, 640, 128, True, .1)


if __name__ == '__main__':
    a = sys.argv
    {'item': item, 'gabriel': gabriel, 'player': lambda n: player(int(n))}.get(a[1], lambda *_: app())(*(a[2:3] or ['']))
