"""Render a quick look at each incoming model and list its animations.
blender -b --factory-startup --python look_models.py -- <incoming_dir> <out_dir>"""
import bpy, sys, os, glob, math
from mathutils import Vector

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(out, exist_ok=True)
files = sorted(glob.glob(f'{src}/*/scene.gltf') + glob.glob(f'{src}/mixamo/*.fbx'))

for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if f.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=f)
    else:
        bpy.ops.import_scene.gltf(filepath=f)
    sc = bpy.context.scene
    acts = [a.name for a in bpy.data.actions]
    arms = [o for o in sc.objects if o.type == 'ARMATURE']
    # play the first action halfway so the pose is mid-motion
    if arms and arms[0].animation_data and arms[0].animation_data.action:
        r = arms[0].animation_data.action.frame_range
        sc.frame_set(int((r[0] + r[1]) / 2))
    meshes = [o for o in sc.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    size = (mx - mn); centre = (mx + mn) / 2
    tri = sum(len(o.data.polygons) for o in meshes)
    name = os.path.basename(os.path.dirname(f)) if f.endswith('.gltf') else os.path.basename(f)[:-4]
    print(f"MODEL {name}: size={size.x:.2f}x{size.y:.2f}x{size.z:.2f} faces={tri} actions={acts}")
    cam_d = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam_d.lens = 50
    dist = max(size) * 2.4
    cam.location = centre + Vector((dist * 0.55, -dist, size.z * 0.15))
    cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for loc, e in [((3, -3, 4), 800), ((-4, -1, 2), 300)]:
        ld = bpy.data.lights.new('l', 'AREA'); ld.energy = e * max(1, max(size)) ** 2; ld.size = 3
        lo = bpy.data.objects.new('l', ld); lo.location = centre + Vector(loc) * max(size); sc.collection.objects.link(lo)
        lo.rotation_euler = (centre - lo.location).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.5, 0.5, 0.52, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = 480, 480
    sc.render.filepath = f'{out}/{name}.png'
    bpy.ops.render.render(write_still=True)
