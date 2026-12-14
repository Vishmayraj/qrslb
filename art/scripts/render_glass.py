"""The magnifying glass as its own layer, so the page can take it off its string:
glass_off.png: that corner of the plate with the glass gone (the string left hanging), an opaque patch.
glass_on.png: the glass alone, everything else a holdout.
blender -b --factory-startup art/street.blend --python render_glass.py -- <out_dir> [test]"""
import bpy, os, sys, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
for m in bpy.data.materials:
    if 'flick' in m and m.node_tree and 'Emission' in m.node_tree.nodes:
        m.node_tree.nodes['Emission'].inputs['Strength'].default_value = m['s0'] * 0.03

parts = [o for o in sc.objects if o.name.startswith('magnifier') and o.name != 'magnifier_string' and not o.name.startswith('magnifier_string')]
pts = [world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)) for o in parts if o.type == 'MESH' for c in o.bound_box]
u0, u1 = min(p.x for p in pts) - 0.006, max(p.x for p in pts) + 0.006
v0, v1 = min(p.y for p in pts) - 0.006, max(p.y for p in pts) + 0.006
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
sc.cycles.samples = 32 if TEST else 384; sc.cycles.use_denoising = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)

# 1. without the glass
for o in parts: o.hide_render = True
r.film_transparent = False; img.color_mode = 'RGB'
r.filepath = f"{OUT}/glass_off.png"; bpy.ops.render.render(write_still=True)

# 2. the glass alone
for o in parts: o.hide_render = False
for o in sc.objects:
    if o.type in ('MESH', 'CURVE', 'FONT') and o not in parts:
        vol = o.type == 'MESH' and any(s.material and s.material.node_tree and any(
            n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked
            for n in s.material.node_tree.nodes) for s in o.material_slots)
        if vol: o.hide_render = True
        else: o.is_holdout = True
r.film_transparent = True; img.color_mode = 'RGBA'
r.filepath = f"{OUT}/glass_on.png"; bpy.ops.render.render(write_still=True)
json.dump(dict(rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100]), open(f"{OUT}/glass_layers.json", 'w'))
print("GLASS DONE", [round(x * 100, 2) for x in (u0, 1 - v1, u1 - u0, v1 - v0)])
