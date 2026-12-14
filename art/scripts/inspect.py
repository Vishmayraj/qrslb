import bpy, os, sys, glob, mathutils
root = sys.argv[sys.argv.index('--') + 1]
for d in sorted(os.listdir(root)):
    files = glob.glob(os.path.join(root, d, '*.gltf'))
    if not files: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=files[0])
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    print(f'## {d}: {len(objs)} meshes')
    for o in objs[:14]:
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        mn = [min(v[i] for v in bb) for i in range(3)]; mx = [max(v[i] for v in bb) for i in range(3)]
        print(f'   {o.name[:40]:40s} size=({mx[0]-mn[0]:.2f},{mx[1]-mn[1]:.2f},{mx[2]-mn[2]:.2f}) loc=({o.location.x:.2f},{o.location.y:.2f},{o.location.z:.2f})')
    if len(objs) > 14: print('   ...')
