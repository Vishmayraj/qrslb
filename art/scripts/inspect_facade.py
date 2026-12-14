import bpy, mathutils, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"C:/Projects/QRSLB/art/polyhaven/modular_urban_apartments_facade/modular_urban_apartments_facade_1k.gltf")
for o in sorted([o for o in bpy.context.scene.objects if o.type=='MESH'], key=lambda o:o.name):
    bb=[o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
    print(f"F {o.name:36s} w={mx[0]-mn[0]:.2f} d={mx[1]-mn[1]:.2f} h={mx[2]-mn[2]:.2f} x0={mn[0]-o.location.x:+.2f} y0={mn[1]-o.location.y:+.2f} z0={mn[2]-o.location.z:+.2f} mats={','.join(s.material.name for s in o.material_slots if s.material)}")
