"""A Bureau patrol drone crossing high between the towers: red eye, blinking nav lights, a slow bob.
Everything in the street is a holdout, so the towers hide it as it passes behind them. The page adds it now and then.
blender -b --factory-startup art/street.blend --python render_drone.py -- <out_dir> [test]"""
import bpy, os, sys, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; cam = sc.camera
FPS = 24
Y0, Y1, Z0, Z1 = 64.0, 5.0, 17.0, 11.5                 # down the street toward you, eye on you, then over your head
SPEED = 3.6                                             # m/s
frames = int((Y0 - Y1) / SPEED * FPS)
def path(t):                                            # t in seconds
    u = min(1.0, t * SPEED / (Y0 - Y1))
    return Vector((0.35 * math.sin(t * 0.6), Y0 + (Y1 - Y0) * u, Z0 + (Z1 - Z0) * u + 0.2 * math.sin(t * 2.1)))

for o in sc.objects:                                    # the street hides it; the haze is added back when packing
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    vol = o.type == 'MESH' and any(s.material and s.material.node_tree and any(
        n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked
        for n in s.material.node_tree.nodes) for s in o.material_slots)
    if vol: o.hide_render = True
    else: o.is_holdout = True

c = bpy.data.collections.new('patrol'); sc.collection.children.link(c)
def mat(name, col, rough=0.35, metal=0.6, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def put(o, m):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    c.objects.link(o); o.data.materials.append(m); o.parent = rig; return o

rig = bpy.data.objects.new('drone2', None); c.objects.link(rig)
dark = mat('drone2', (0.03, 0.03, 0.035))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.4); b = put(bpy.context.active_object, dark); b.scale = (1.4, 1.0, 0.42)
for ax, ay in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ax * 0.42, ay * 0.36, 0.06)); a = put(bpy.context.active_object, dark)
    a.scale = (0.7, 0.07, 0.05); a.rotation_euler = (0, 0, ax * ay * 0.7)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.26, depth=0.012, location=(ax * 0.72, ay * 0.62, 0.15))
    put(bpy.context.active_object, mat('rotor2', (0.08, 0.08, 0.09), 0.6, 0.2))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0, -0.46, -0.02)); put(bpy.context.active_object, mat('eye2', (1, 0.04, 0.02), emit=80))
nav = []
for x, col in ((-0.95, (1, 0.05, 0.03)), (0.95, (0.1, 1, 0.3))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(x, 0, 0.1)); m = mat('nav', col, emit=60)
    nav.append(put(bpy.context.active_object, m).data.materials[0])
bpy.ops.object.light_add(type='POINT', location=(0, -0.5, -0.1)); l = bpy.context.active_object
for uc in list(l.users_collection): uc.objects.unlink(l)
c.objects.link(l); l.parent = rig; l.data.energy = 6; l.data.color = (1, 0.1, 0.05); l.data.shadow_soft_size = 0.05

for f in range(frames + 1):                             # across, bobbing and banking a little, facing the camera's side
    t = f / FPS
    rig.location = path(t)
    rig.rotation_euler = (-0.14 + 0.05 * math.sin(t * 2.1), 0.06 * math.sin(t * 0.6), 0.08 * math.sin(t * 0.9))   # nose down, flying at you
    rig.keyframe_insert('location', frame=f); rig.keyframe_insert('rotation_euler', frame=f)
    on = (f % FPS) < 2                                  # nav lights blink once a second
    for m in nav:
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 60 if on else 0
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

pts = [world_to_camera_view(sc, cam, path(f / FPS) + Vector((dx, 0, dz))) for f in range(0, frames + 1, 3) for dx in (-1.2, 1.2) for dz in (-0.8, 0.8)]
pts = [p for p in pts if p.z > 0]
u0 = max(0, min(p.x for p in pts)); u1 = min(1, max(p.x for p in pts)); v0 = max(0, min(p.y for p in pts)); v1 = min(1, max(p.y for p in pts))
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
r.film_transparent = True; r.use_persistent_data = True
sc.cycles.samples = 12 if TEST else 48; sc.cycles.use_denoising = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_mode = 'RGBA'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
todo = list(range(frames))
if TEST: todo = todo[::len(todo) // 4][:4]
for i, f in enumerate(todo):
    sc.frame_set(f); r.filepath = f"{OUT}/drone_{i:04d}.png"; bpy.ops.render.render(write_still=True)
cam_y = cam.matrix_world.translation.y
json.dump(dict(sky=True, rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100], fps=FPS, frames=len(todo),
               depth=[round(path(f / FPS).y - cam_y, 2) for f in todo]), open(f"{OUT}/drone.json", 'w'))
print("DRONE DONE", len(todo), [round(v, 3) for v in (u0, u1, v0, v1)])
