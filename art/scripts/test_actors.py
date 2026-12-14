"""Retarget each Mixamo clip onto the man and render a strip of poses, to check it worked."""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import actors
from mathutils import Vector

OUT = r"C:/Projects/QRSLB/art/renders/looks"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
c = bpy.data.collections.new('A'); sc.collection.children.link(c)
man, objs = actors.import_man(c)
results = {}
for key, path in actors.CLIPS.items():
    src = actors.import_clip(path, c)
    frames = (1, 60) if key == 'phone' else None
    results[key] = actors.retarget(man, src, f'man_{key}', frames=frames)
    for o in [o for o in bpy.data.objects if o == src or o.parent == src]:
        bpy.data.objects.remove(o, do_unlink=True)

meshes = [o for o in objs if o.type == 'MESH']
def bbox():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        pts += [e.matrix_world @ v.co for i, v in enumerate(me.vertices) if i % 20 == 0]
        e.to_mesh_clear()
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx
man.animation_data.action = results['walk']; sc.frame_set(0)
mn, mx = bbox(); print('BBOX', tuple(round(v, 2) for v in mn), tuple(round(v, 2) for v in mx))
ctr = (mn + mx) / 2; hgt = (mx - mn).z
cam_d = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.lens = 50; cam.location = ctr + Vector((hgt * 1.6, -hgt * 2.8, 0))
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
ld = bpy.data.lights.new('l', 'SUN'); ld.energy = 4; lo = bpy.data.objects.new('l', ld); lo.rotation_euler = (0.8, 0.2, 0.6); sc.collection.objects.link(lo)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 360, 480
for key, act in results.items():
    man.animation_data.action = act
    for i, f in enumerate([0, 8, 16]):
        sc.frame_set(f)
        sc.render.filepath = f"{OUT}/man_{key}_{i}.png"
        bpy.ops.render.render(write_still=True)
print("DONE", {k: tuple(a.frame_range) for k, a in results.items()})
