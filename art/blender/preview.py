"""preview.py out.png module fn [az el w] — quick look at one or several builders (comma separated)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import importlib
out, mod, fns = sys.argv[1:4]
az, el, w = (list(map(float, sys.argv[4:7])) + [-28, 25, 420][len(sys.argv[4:7]):])
m = importlib.import_module(mod)
for fn in fns.split(','):
    reset(); studio()
    getattr(m, fn)()
    o = take(fn)
    nv = len(o.data.vertices)
    camera([o], az, el, 24)
    area((-9, -12, 16), (0, 0, 1), 7, 2600, '#fff1dc'); area((12, -6, 8), (0, 0, 2), 8, 700, '#cfe2ff')
    bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(mat('#86cf74', 'matte'))
    render(out.replace('%', fn), int(w), samples=24, transparent=False)
    print('BUILT', fn, nv)
