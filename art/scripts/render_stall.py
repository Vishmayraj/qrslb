"""The oden stall, alive: the vendor stirs his pot and looks up at his customer; the customer eats and nods back.
Rendered as an opaque patch of the plate (same scene, signs in their steady state), looped on the page.
blender -b --factory-startup art/street.blend --python render_stall.py -- <out_dir> [test]"""
import bpy, os, sys, math, json, importlib.util
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('people', os.path.join(HERE, 'people.py'))
people = importlib.util.module_from_spec(spec); spec.loader.exec_module(people)
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
LOOP = 96                                                # 4 s at 24 fps; rendered at 12

# the signs in the state the steady plate shows them (dimmed flicker groups)
for m in bpy.data.materials:
    if 'flick' in m and m.node_tree and 'Emission' in m.node_tree.nodes:
        m.node_tree.nodes['Emission'].inputs['Strength'].default_value = m['s0'] * 0.03

for o in sc.objects:                                     # the glass is its own layer on the page (render_glass.py)
    if o.name.startswith('magnifier') and not o.name.startswith('magnifier_string'): o.hide_render = True
rigs = {}
for o in sc.objects:
    if o.type == 'ARMATURE':
        for c in o.users_collection:
            pass
        if o.name.split('.')[0] in ('oden_vendor', 'customer'): rigs[o.name.split('.')[0]] = o
print("RIGS", sorted(rigs))


def key_pose(rig, frame, spec):
    sc.frame_set(frame)
    people.pose(rig, spec)
    for bone, _ in spec:
        pb = rig.pose.bones['mixamorig:' + bone]
        pb.rotation_mode = 'QUATERNION'; pb.keyframe_insert('rotation_quaternion', frame=frame)


def stills(rig):
    """Keep his whole pose as it is now (so the keys below only change what they name)."""
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        for f in (0, LOOP): pb.keyframe_insert('rotation_quaternion', frame=f)


v = rigs.get('oden_vendor'); c = rigs.get('customer')
if v:
    v.animation_data_create(); stills(v)
    # stirring: the ladle hand goes round the pot; at 48–72 he looks up at the customer
    for i, f in enumerate(range(0, LOOP + 1, 12)):
        a = i * math.pi / 2
        look_up = 44 <= f <= 74
        key_pose(v, f, [('RightArm', (0.45, -0.15 + 0.1 * math.sin(a), -0.95)),
                        ('RightForeArm', (1, -0.25 + 0.3 * math.sin(a), 0.1 + 0.15 * math.cos(a))),
                        ('Head', (0.1, -0.35, 1) if look_up else (0.45, 0.05 * math.sin(a), 1))])
if c:
    c.animation_data_create(); stills(c)
    # eating: chopsticks up to the mouth twice; at 52–68 he nods to the vendor
    for f, up, nod in [(0, 0, 0), (12, 1, 0), (22, 1, 0), (32, 0, 0), (44, 0, 0), (52, 0, 1), (60, 0, 0), (68, 0, 1), (76, 1, 0), (86, 0, 0), (96, 0, 0)]:
        key_pose(c, f, [('RightForeArm', (0.3, 0.75, 0.55) if up else (1, 0.2, 0.25)),
                        ('Head', (0.75, 0, 1) if nod else ((0.2, 0, 1) if up else (0.45, 0, 1)))])

# the patch: the box the two of them could ever cover, plus a margin to feather into the plate
pts = []
for f in range(0, LOOP + 1, 8):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for rig in rigs.values():
        for o in rig.children:
            if o.type != 'MESH': continue
            for cc in o.bound_box: pts.append(world_to_camera_view(sc, cam, o.matrix_world @ Vector(cc)))
u0 = max(0, min(p.x for p in pts) - 0.012); u1 = min(1, max(p.x for p in pts) + 0.012)
v0 = max(0, min(p.y for p in pts) - 0.012); v1 = min(1, max(p.y for p in pts) + 0.012)
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
r.film_transparent = False; r.use_persistent_data = True
sc.cycles.samples = 24 if TEST else 160; sc.cycles.use_denoising = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_mode = 'RGB'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
todo = list(range(0, LOOP, 2))
if TEST: todo = todo[::len(todo) // 4][:4]
for i, f in enumerate(todo):
    sc.frame_set(f)
    r.filepath = f"{OUT}/stall_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
json.dump(dict(rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100], fps=12, frames=len(todo), feather=14),
          open(f"{OUT}/stall.json", 'w'))
print("STALL DONE", len(todo), [round(x, 3) for x in (u0, u1, v0, v1)])
