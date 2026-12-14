"""The patrol drone that hangs over the street, alive: it bobs, sways, its eye pulses and its nav lights blink.
It is hidden in the plate (only its searchlight stays), so this loop is the only drone there. Transparent, 24 fps.
blender -b --factory-startup art/street.blend --python render_hover.py -- <out_dir> [test]"""
import bpy, os, sys, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
LOOP = 96                                               # 4 s

parts = [o for o in sc.objects if o.name.startswith('patrol_')]
for o in sc.objects:
    if o in parts: continue
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    vol = o.type == 'MESH' and any(s.material and s.material.node_tree and any(
        n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked
        for n in s.material.node_tree.nodes) for s in o.material_slots)
    if vol: o.hide_render = True
    else: o.is_holdout = True
body = next(o for o in parts if o.name.startswith('patrol_body'))
centre = body.matrix_world.translation.copy()
rig = bpy.data.objects.new('hover', None); sc.collection.objects.link(rig); rig.location = centre
for o in parts:
    o.hide_render = False; o.is_holdout = False
    mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw

def mat(name, col, emit):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Emission Color'].default_value = (*col, 1)
    b.inputs['Emission Strength'].default_value = emit; return m
nav = []
for x, col in ((-0.62, (1, 0.05, 0.03)), (0.62, (0.1, 1, 0.3))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=centre + Vector((x, 0, 0.08)))
    o = bpy.context.active_object; m = mat('hover_nav', col, 60); o.data.materials.append(m)
    mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw; nav.append(m)
eye = next((o for o in parts if o.name.startswith('patrol_eye')), None)
eye_em = None
if eye and eye.data.materials:
    em = eye.data.materials[0].node_tree.nodes.get('Emission')
    eye_em = em.inputs['Strength'] if em else None

for f in range(LOOP + 1):
    t = f / LOOP * 2 * math.pi                         # everything a whole number of cycles per loop, so it loops clean
    rig.location = centre + Vector((0.05 * math.sin(t), 0.0, 0.07 * math.sin(2 * t)))
    rig.rotation_euler = (0.04 * math.sin(2 * t + 0.6), 0.05 * math.sin(t), 0.06 * math.sin(t + 1.2))
    rig.keyframe_insert('location', frame=f); rig.keyframe_insert('rotation_euler', frame=f)
    on = (f % 24) < 3                                   # nav lights blink once a second
    for m in nav:
        s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; s.default_value = 60 if on else 0
        s.keyframe_insert('default_value', frame=f)
    if eye_em is not None:                              # the eye breathes
        eye_em.default_value = 60 * (0.7 + 0.3 * math.sin(2 * t)); eye_em.keyframe_insert('default_value', frame=f)

pts = [world_to_camera_view(sc, cam, centre + Vector((dx, dy, dz))) for dx in (-1.0, 1.0) for dy in (-0.7, 0.7) for dz in (-0.45, 0.5)]
u0 = max(0, min(p.x for p in pts)); u1 = min(1, max(p.x for p in pts)); v0 = max(0, min(p.y for p in pts)); v1 = min(1, max(p.y for p in pts))
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
r.film_transparent = True; r.use_persistent_data = True
sc.cycles.samples = 12 if TEST else 64; sc.cycles.use_denoising = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_mode = 'RGBA'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
todo = list(range(LOOP))
if TEST: todo = todo[::24]
for i, f in enumerate(todo):
    sc.frame_set(f); r.filepath = f"{OUT}/hover_{i:04d}.png"; bpy.ops.render.render(write_still=True)
d = (centre - cam.matrix_world.translation).length
json.dump(dict(rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100], fps=24, frames=len(todo), depth=[round(d, 2)] * len(todo)),
          open(f"{OUT}/hover.json", 'w'))
print("HOVER DONE", len(todo), [round(v, 3) for v in (u0, u1, v0, v1)])
