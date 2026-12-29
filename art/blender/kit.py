"""Procedural modelling kit for Idle Silicon Valley (Blender `bpy` module).

Every asset is built from the primitives below, then either
  * rendered with Cycles to a transparent image (icons, portraits), or
  * flattened to a GLB: material colour x baked ambient occlusion goes into a
    vertex-colour layer, so a whole building needs only a handful of draw
    calls (one per finish: matte / soft / gloss / metal / win / emit).
Axes: x right, y away from the camera, z up.
"""
import bpy, bmesh, math, os, random
from contextlib import contextmanager
from mathutils import Matrix, Vector

R = math.radians
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
# finish -> (roughness, metallic, coat)
FINISH = {
    'matte': (0.8, 0, 0), 'soft': (0.45, 0, 0.15), 'gloss': (0.18, 0, 0.6),
    'metal': (0.28, 1, 0), 'win': (0.08, 0.35, 0.5), 'emit': (0.5, 0, 0),
    # tinted at runtime (characters)
    'skin': (0.5, 0, 0.1), 'hair': (0.42, 0, 0.2), 'shirt': (0.75, 0, 0), 'trim': (0.7, 0, 0),
}
_stack = [Matrix()]
_cur = []


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _cur.clear()
    _stack[:] = [Matrix()]
    _mats.clear()


def lin(h):
    h = h.partition('@')[0].lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


_mats = {}


def mat(color, finish='soft'):
    key = f'{finish}:{color}'
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(key)
    m['finish'], m['hex'] = finish, color
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    rough, metal, coat = FINISH[finish]
    rgb = (*lin(color), 1)
    b.inputs['Base Color'].default_value = rgb
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.1
    if finish == 'skin':
        b.inputs['Subsurface Weight'].default_value = 0.12
        b.inputs['Subsurface Radius'].default_value = (0.12, 0.05, 0.03)
    if finish == 'emit':
        b.inputs['Emission Color'].default_value = rgb
        b.inputs['Emission Strength'].default_value = 1.6
    _mats[key] = m
    return m


@contextmanager
def at(x=0, y=0, z=0, rz=0, s=1, rx=0, ry=0):
    """Nested local frame; angles in degrees."""
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(rz), 4, 'Z') @ Matrix.Rotation(R(ry), 4, 'Y') @ Matrix.Rotation(R(rx), 4, 'X')
    m = m @ (Matrix.Diagonal((*s, 1)) if isinstance(s, tuple) else Matrix.Scale(s, 4))
    _stack.append(_stack[-1] @ m)
    try:
        yield
    finally:
        _stack.pop()


def _emit(bm, m, p=(0, 0, 0), rot=(0, 0, 0), smooth=35):
    me = bpy.data.meshes.new('m')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    for poly in me.polygons:
        poly.use_smooth = True
    me.set_sharp_from_angle(angle=R(smooth))
    o = bpy.data.objects.new('o', me)
    bpy.context.scene.collection.objects.link(o)
    local = Matrix.Translation(p) @ Matrix.Rotation(R(rot[2]), 4, 'Z') @ Matrix.Rotation(R(rot[1]), 4, 'Y') @ Matrix.Rotation(R(rot[0]), 4, 'X')
    o.matrix_world = _stack[-1] @ local
    _cur.append(o)
    return o


def _bevel(bm, w, seg, angle=30):
    if w <= 0:
        return
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > R(angle)]
    bmesh.ops.bevel(bm, geom=es, offset=w, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)


def box(w, d, h, p=(0, 0, 0), c='#ffffff', f='soft', b=0.04, seg=2, rot=(0, 0, 0), taper=1, base=True):
    """Bevelled box; p = centre of its base (or its centre when base=False)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        top = v.co.z > 0
        k = taper if top else 1
        v.co = Vector((v.co.x * w * k, v.co.y * d * k, (v.co.z + (.5 if base else 0)) * h))
    _bevel(bm, min(b, w * .49, d * .49, h * .49), seg)
    return _emit(bm, _mat(c, f), p, rot, 50 if seg > 1 else 35)


def cyl(r, h, p=(0, 0, 0), c='#ffffff', f='soft', r2=None, n=24, b=0.03, seg=2, rot=(0, 0, 0)):
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r2, depth=h)
    if r2 == 0 or r2 < 1e-4:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    _bevel(bm, min(b, h * .45, max(r, r2) * .45), seg, 50)
    return _emit(bm, _mat(c, f), p, rot, 45)


def sph(r, p=(0, 0, 0), c='#ffffff', f='soft', s=(1, 1, 1), n=20, rot=(0, 0, 0), cut=None):
    """UV sphere; cut=z keeps only the part above that local height (unscaled)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(6, n // 2), radius=r)
    if cut is not None:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_inner=True)
        es = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        bmesh.ops.contextual_create(bm, geom=es)
    bmesh.ops.scale(bm, verts=bm.verts, vec=s)
    return _emit(bm, _mat(c, f), p, rot, 60)


def ico(r, p=(0, 0, 0), c='#ffffff', f='matte', s=(1, 1, 1), sub=2, rot=(0, 0, 0), noise=0, seed=0, smooth=180):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if noise:
        rnd = random.Random(seed)
        for v in bm.verts:
            v.co *= 1 + rnd.uniform(-noise, noise)
    bmesh.ops.scale(bm, verts=bm.verts, vec=s)
    return _emit(bm, _mat(c, f), p, rot, smooth)


def lathe(prof, p=(0, 0, 0), c='#ffffff', f='soft', n=28, rot=(0, 0, 0), smooth=40):
    """Revolve [(radius, z), ...] around z (radius 0 closes a pole)."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r < 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b_ in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            q = [a[i % len(a)], a[j % len(a)], b_[j % len(b_)], b_[i % len(b_)]]
            u = []
            [u.append(v) for v in q if v not in u]
            if len(u) > 2:
                bm.faces.new(u)
    for ring, up in ((rings[0], False), (rings[-1], True)):
        if len(ring) > 1:
            bm.faces.new(ring if up else ring[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit(bm, _mat(c, f), p, rot, smooth)


def ext(poly, h, p=(0, 0, 0), c='#ffffff', f='soft', b=0.03, seg=2, rot=(0, 0, 0), smooth=35):
    """Extrude a 2D polygon (xy) by h along z."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in poly]
    face = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, h))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _bevel(bm, b, seg, 40)
    return _emit(bm, _mat(c, f), p, rot, smooth)


def wall(poly, d, p=(0, 0, 0), c='#ffffff', f='soft', b=0.03, seg=2, rz=0):
    """Extrude an elevation polygon (x,z) with depth d along +y."""
    with at(*p, rz=rz):
        return ext([(x, z) for x, z in poly], d, (0, d, 0), c, f, b, seg, (90, 0, 0))


def tube(pts, r, c='#ffffff', f='soft', n=10, closed=False, caps=True, r2=None):
    """Sweep a circle along a polyline (3D points)."""
    bm = bmesh.new()
    P = [Vector(q) for q in pts]
    N = len(P)
    rings = []
    up = None
    for i, q in enumerate(P):
        if closed:
            t = P[(i + 1) % N] - P[i - 1]
        else:
            t = P[min(i + 1, N - 1)] - P[max(i - 1, 0)]
        t.normalize()
        if up is None:
            up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        rr = r if r2 is None else r + (r2 - r) * i / max(1, N - 1)
        rings.append([bm.verts.new(q + (up * math.cos(2 * math.pi * k / n) + side * math.sin(2 * math.pi * k / n)) * rr) for k in range(n)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b_ in pairs:
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((a[k], a[j], b_[j], b_[k]))
    if caps and not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        for q, rr in ((0, r), (-1, r if r2 is None else r2)):
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit(bm, _mat(c, f), smooth=60)


def arc(cx, cz, r, a0, a1, n=12, y=0, plane='xz'):
    out = []
    for i in range(n + 1):
        a = R(a0 + (a1 - a0) * i / n)
        u, v = cx + r * math.cos(a), cz + r * math.sin(a)
        out.append((u, y, v) if plane == 'xz' else (u, v, y) if plane == 'xy' else (y, u, v))
    return out


def torus(R_, r, p=(0, 0, 0), c='#ffffff', f='soft', n=28, m=10, rot=(0, 0, 0), s=1):
    with at(*p, rz=rot[2], rx=rot[0], ry=rot[1], s=s):
        return tube([(R_ * math.cos(2 * math.pi * i / n), R_ * math.sin(2 * math.pi * i / n), 0) for i in range(n)], r, c, f, m, closed=True)


def spline(pts, n=6):
    """Catmull-Rom through points -> dense polyline."""
    P = [Vector(p) for p in pts]
    P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n
            a, b_, c_, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(0.5 * ((2 * b_) + (c_ - a) * t + (2 * a - 5 * b_ + 4 * c_ - d) * t * t + (3 * b_ - a - 3 * c_ + d) * t ** 3))
    out.append(P[-2])
    return out


_font = None


def text(s, size, p=(0, 0, 0), c='#ffffff', f='soft', depth=0.04, rot=(90, 0, 0), b=0.0):
    """Extruded text, centred, facing -y by default."""
    global _font
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.extrude, cu.bevel_depth = s, size, depth, b
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.resolution_u = 3
    fp = os.environ.get('ISV_FONT')
    if fp:
        cu.font = bpy.data.fonts.load(fp, check_existing=True)
    o = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return _emit(bm, _mat(c, f), p, rot, 40)


def heart(n=28, s=1):
    return [(s * .062 * 16 * math.sin(t) ** 3, s * .062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in [2 * math.pi * i / n for i in range(n)]]


def star(n=5, r=1, k=.45):
    return [((r if i % 2 == 0 else r * k) * math.sin(math.pi * i / n), (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / n)) for i in range(2 * n)]


def ngon(n, r, a=0):
    return [(r * math.cos(2 * math.pi * i / n + R(a)), r * math.sin(2 * math.pi * i / n + R(a))) for i in range(n)]


def rrect(w, d, r, n=5):
    out = []
    for cx, cy, a in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        out += [(cx + r * math.cos(R(a + 90 * i / n)), cy + r * math.sin(R(a + 90 * i / n))) for i in range(n + 1)]
    return out


# ---------------------------------------------------------------- grouping --

def take(name=None):
    """Join everything built since the last take() into one object."""
    if not _cur:
        return None
    obs = list(_cur)
    _cur.clear()
    bm = bmesh.new()
    mats, idx = [], {}
    for o in obs:
        me = o.data
        m = me.materials[0]
        if m.name not in idx:
            idx[m.name] = len(mats)
            mats.append(m)
        n0 = len(bm.faces)
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for i in range(n0, len(bm.faces)):
            bm.faces[i].material_index = idx[m.name]
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name or 'g')
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    ob = bpy.data.objects.new(name or 'g', out)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def discard():
    o = take()
    if o:
        bpy.data.objects.remove(o)


# --------------------------------------------------------------- flattening --

def cpu(samples):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.cycles.device = 'CPU'
    if s.world is None:
        s.world = bpy.data.worlds.new('w')
    return s


def bake_ao(objs, dist=2.0, samples=48, ground=True, isolate=True, floor=.32, power=1.25):
    """Vertex-AO each object (alone, or with everything else when isolate=False)."""
    s = cpu(samples)
    s.world.light_settings.distance = dist
    g = None
    if ground:
        me = bpy.data.meshes.new('gnd')
        me.from_pydata([(-60, -60, -.02), (60, -60, -.02), (60, 60, -.02), (-60, 60, -.02)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new('gnd', me)
        s.collection.objects.link(g)
    allo = [o for o in s.objects if o.type == 'MESH' and o is not g]
    for o in objs:
        if isolate:
            for q in allo:
                q.hide_render = q is not o
        me = o.data
        ca = me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
        me.color_attributes.active_color = ca
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        for d in me.color_attributes['AO'].data:
            v = max(0, min(1, d.color[0]))
            v = floor + (1 - floor) * v ** (1 / power)
            d.color = (v, v, v, 1)
    for q in allo:
        q.hide_render = False
    if g:
        bpy.data.objects.remove(g)


def flatten(o):
    """Material colour x AO -> vertex colour; one material per finish."""
    me = o.data
    ao = me.color_attributes.get('AO')
    aov = [d.color[0] for d in ao.data] if ao else [1.0] * len(me.vertices)
    fin, cols = [], []
    for m in me.materials:
        fin.append(m['finish'])
        cols.append(lin(m['hex']))
    order = sorted(set(fin))
    col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    new_idx = []
    for poly in me.polygons:
        mi = poly.material_index
        c = cols[mi]
        for li in poly.loop_indices:
            a = aov[me.loops[li].vertex_index]
            if fin[mi] == 'emit':
                a = 1
            col.data[li].color = (c[0] * a, c[1] * a, c[2] * a, 1)
        new_idx.append(order.index(fin[mi]))
    if ao:
        me.color_attributes.remove(me.color_attributes['AO'])
    me.color_attributes.active_color = me.color_attributes['Col']
    me.materials.clear()
    for f in order:
        me.materials.append(_flat(f))
    me.polygons.foreach_set('material_index', new_idx)
    me.update()


def _flat(f):
    m = bpy.data.materials.get(f)
    if m is None:
        m = bpy.data.materials.new(f)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = FINISH[f][:2]
        vc = m.node_tree.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        m.node_tree.links.new(vc.outputs[0], b.inputs['Base Color'])
    return m


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False,
                              export_texcoords=False, export_yup=True, export_vertex_color='ACTIVE',
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
                              export_animations=False, export_cameras=False, export_lights=False)


# --------------------------------------------------------------- rendering --

def area(p, tgt, size, power, color='#ffffff'):
    l = bpy.data.lights.new('a', 'AREA')
    l.size, l.energy, l.color = size, power, lin(color)
    o = bpy.data.objects.new('a', l)
    o.location = p
    o.rotation_euler = (Vector(tgt) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def studio(world='#dfe9ff', strength=0.55):
    s = cpu(64)
    s.world.use_nodes = True
    bg = next((n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg is None:
        bg = s.world.node_tree.nodes.new('ShaderNodeBackground')
        out = next((n for n in s.world.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or s.world.node_tree.nodes.new('ShaderNodeOutputWorld')
        s.world.node_tree.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (*lin(world), 1)
    bg.inputs[1].default_value = strength


def bounds(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
    return lo, hi


def camera(objs, az=-28, el=22, fov=24, pad=1.06, aspect=1.0):
    """Frame objs tightly from azimuth/elevation (degrees)."""
    s = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.angle = R(fov)
    co = bpy.data.objects.new('c', cam)
    s.collection.objects.link(co)
    s.camera = co
    d = Vector((math.sin(R(az)) * math.cos(R(el)), -math.cos(R(az)) * math.cos(R(el)), math.sin(R(el))))
    q = (-d).to_track_quat('-Z', 'Y')
    inv = q.inverted()
    pts = [inv @ (o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    t = math.tan(R(fov) / 2) / pad
    tx, ty = (t, t / aspect) if aspect >= 1 else (t * aspect, t)
    # solve for camera position so all points fit
    # x_cam: for each p need |p.x-cx| <= tx*(cz-p.z)
    a1 = max(p.x + tx * p.z for p in pts)
    a2 = min(p.x - tx * p.z for p in pts)
    b1 = max(p.y + ty * p.z for p in pts)
    b2 = min(p.y - ty * p.z for p in pts)
    cz = max((a1 - a2) / (2 * tx), (b1 - b2) / (2 * ty))
    cx, cy = (a1 + a2) / 2, (b1 + b2) / 2
    co.rotation_euler = q.to_euler()
    co.location = q @ Vector((cx, cy, cz))
    return co, cz


def render(path, w=256, h=None, samples=64, transparent=True, exposure=0.0, look='AgX - Medium High Contrast'):
    s = cpu(samples)
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.threads_mode = 'FIXED'
    s.render.threads = int(os.environ.get('ISV_THREADS', '4'))
    s.render.resolution_x, s.render.resolution_y = w, h or w
    s.render.film_transparent = transparent
    s.view_settings.view_transform = 'Standard' if look == 'std' else 'AgX'
    if look != 'std':
        s.view_settings.look = look
    s.view_settings.exposure = exposure
    if path.endswith('.webp'):
        s.render.image_settings.file_format = 'WEBP'
        s.render.image_settings.quality = 88
    s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    s.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)


def _mat(c, f):
    return mat(c, f)
