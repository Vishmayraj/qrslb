"""The two cats at their corner by the stall, on loops of the same length so they move in step:
the only two things in the street that do. Rendered as a transparent loop over the finished street.
blender -b --factory-startup art/street.blend --python render_cats.py -- <out_dir> [test]"""
import bpy, os, sys, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'
os.makedirs(OUT, exist_ok=True)
INC = r"C:/Projects/QRSLB/art/incoming"
CATS = (-1.1, 6.6)
sc = bpy.context.scene; cam = sc.camera

# the street becomes a mask; the road catches their shadows
road, best = None, 0
for o in sc.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    vol = o.type == 'MESH' and any(s.material and s.material.node_tree and any(
        n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked
        for n in s.material.node_tree.nodes) for s in o.material_slots)
    if vol: o.hide_render = True; continue
    o.is_holdout = True
    if o.type == 'MESH':
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        area = (max(p.x for p in bb) - min(p.x for p in bb)) * (max(p.y for p in bb) - min(p.y for p in bb))
        if max(p.z for p in bb) < 0.06 and area > best: best, road = area, o
if road: road.is_holdout = False; road.is_shadow_catcher = True


def import_cat(folder, action_name, length, loc, heading):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{INC}/{folder}/scene.gltf")
    new = [o for o in bpy.data.objects if o not in before]
    c = bpy.data.collections.new(folder); sc.collection.children.link(c)
    for o in new:
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o); o.is_holdout = False
    def skinned(o):
        return o.type == 'MESH' and (any(m.type == 'ARMATURE' for m in o.modifiers) or (o.parent and o.parent.type == 'ARMATURE'))
    for o in new:                                        # props that ship with the model (a ball, a floor): not ours
        if o.type == 'MESH' and not skinned(o): o.hide_render = True; o.hide_viewport = True
    roots = [o for o in new if o.parent is None]
    rig = next((o for o in new if o.type == 'ARMATURE'), None)
    act = bpy.data.actions.get(action_name) or next(a for a in bpy.data.actions if a.name.startswith(action_name))
    if rig:
        rig.animation_data_create()
        for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
        rig.animation_data.action = act
        if hasattr(act, 'slots') and act.slots and hasattr(rig.animation_data, 'action_slot'):
            rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(0); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in new:
        if o.type == 'MESH' and skinned(o):
            me = o.evaluated_get(dg).to_mesh()
            pts += [o.matrix_world @ v.co for v in me.vertices]
            o.evaluated_get(dg).to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    k = length / max(hi.x - lo.x, hi.y - lo.y)
    pivot = bpy.data.objects.new(folder + '_pivot', None); c.objects.link(pivot)
    for r in roots: r.parent = pivot; r.matrix_parent_inverse = pivot.matrix_world.inverted()
    pivot.scale = (k, k, k)
    pivot.location = (loc[0] - (lo.x + hi.x) / 2 * k, loc[1] - (lo.y + hi.y) / 2 * k, loc[2] - lo.z * k)
    pivot.rotation_euler = (0, 0, heading)
    print("CAT", folder, act.name, [round(v, 2) for v in (hi - lo)], "scale", round(k, 4))
    return c, int(act.frame_range[1])

# the Sphynx sits on the ground; the black cat on the crate beside it, both facing the street
c1, n1 = import_cat('sphynx_cat__rigged__animated_10_anims', 'Cat_Idle', 0.46, (CATS[0] + 0.4, CATS[1] - 0.05, 0.0), math.radians(-60))
c2, n2 = import_cat('an_animated_cat', 'Take', 0.42, (CATS[0] - 0.5, CATS[1] + 0.3, 0.5), math.radians(-40))
loop = min(n1, n2)
print("LOOP", n1, n2)

# frame the corner
pts = [world_to_camera_view(sc, cam, Vector((CATS[0] + dx, CATS[1] + dy, z))) for dx in (-0.9, 0.6) for dy in (-0.6, 0.7) for z in (0, 0.95)]
u0 = max(0, min(p.x for p in pts)); u1 = min(1, max(p.x for p in pts))
v0 = max(0, min(p.y for p in pts)); v1 = min(1, max(p.y for p in pts))
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
r.film_transparent = True; r.use_persistent_data = True
sc.cycles.samples = 16 if TEST else 64; sc.cycles.use_denoising = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_mode = 'RGBA'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
todo = list(range(0, loop, 2))
if TEST: todo = todo[::len(todo) // 4][:4]
for i, f in enumerate(todo):
    sc.frame_set(f)
    r.filepath = f"{OUT}/cats_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
json.dump(dict(rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100], fps=12, frames=len(todo)), open(f"{OUT}/cats.json", 'w'))
print("CATS DONE", len(todo))
