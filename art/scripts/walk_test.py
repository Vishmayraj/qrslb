"""Drive the MPFB passers-by with the Mixamo clips and render a few moments of each, to judge the motion.
blender -b art/cast.blend --python walk_test.py -- <out_dir>"""
import bpy, sys, os, math, importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('actors', os.path.join(HERE, 'actors.py'))
actors = importlib.util.module_from_spec(spec); spec.loader.exec_module(actors)
OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)

WALKERS = [('salaryman', 'bag'), ('office_worker', 'phone'), ('courier', 'walk'), ('grandmother', 'walk'), ('student', 'walk')]
sc = bpy.context.scene
keep = {n for n, _ in WALKERS}
for c in bpy.data.collections:
    if c.name not in keep and c.name in ('oden_vendor', 'fruit_seller', 'customer', 'sleeper'):
        c.hide_render = True
clips = bpy.data.collections.new('clips'); sc.collection.children.link(clips)
clips.hide_render = True
span = 0
for i, (who, clip) in enumerate(WALKERS):
    rig = next(o for o in bpy.data.collections[who].objects if o.type == 'ARMATURE')
    rig.location = (i * 1.1 - 2.2, 0, 0)
    src = actors.import_clip(actors.CLIPS[clip], clips)
    act = actors.retarget(rig, src, f'{who}_{clip}')
    span = max(span, int(act.frame_range[1]))
    print("DROVE", who, clip, act.frame_range[:])

cam_d = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.lens = 40; cam.location = (2.5, -7.5, 1.4)
cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
for (x, y, z, e, col) in [(-3, -4, 4, 900, (0.85, 0.9, 1.0)), (3, -3, 2.5, 500, (1, 0.4, 0.75)), (0, 3, 3, 400, (0.3, 0.8, 1))]:
    ld = bpy.data.lights.new('l', 'AREA'); ld.energy = e; ld.size = 2; ld.color = col
    lo = bpy.data.objects.new('l', ld); lo.location = (x, y, z); sc.collection.objects.link(lo)
    lo.rotation_euler = (Vector((0, 0, 1.2)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
sc.view_settings.view_transform = 'Khronos PBR Neutral'
sc.render.resolution_x, sc.render.resolution_y = 1400, 600
for k, f in enumerate([0, span // 4, span // 2, 3 * span // 4]):
    sc.frame_set(f)
    sc.render.filepath = f"{OUT}/walk_{k}.png"
    bpy.ops.render.render(write_still=True)
print("WALK DONE", span)
