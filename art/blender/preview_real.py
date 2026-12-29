import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, real
from kit import *
import importlib, time
out, mod, fns = sys.argv[1:4]
az, el, w = (list(map(float, sys.argv[4:7])) + [-28, 25, 420][len(sys.argv[4:7]):])
real.REAL = True
real.DUSK = os.environ.get('DUSK') == '1'
m = importlib.import_module(mod)
for fn in fns.split(','):
    reset()
    real.sky('qwantani_dusk_2_puresky' if real.DUSK else 'kloofendal_48d_partly_cloudy_puresky', .9, 200)
    t = time.time()
    getattr(m, fn)()
    o = take(fn)
    camera([o], az, el, 24)
    bpy.ops.mesh.primitive_plane_add(size=80)
    bpy.context.object.data.materials.append(real.mat('#8a8f5a@aerial_grass_rock:.12', 'matte'))
    render(out.replace('%', fn), int(w), samples=40, transparent=False, exposure=.3 if real.DUSK else 0)
    print('BUILT', fn, len(o.data.vertices), round(time.time() - t))
