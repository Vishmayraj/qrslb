import bpy, glob
INC = r"C:/Projects/QRSLB/art/incoming"
def bones(path, fbx=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.fbx if fbx else bpy.ops.import_scene.gltf)(filepath=path)
    arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
    act = arm.animation_data.action if arm.animation_data else None
    fr = act.frame_range if act else None
    return arm, [b.name for b in arm.data.bones], act.name if act else None, fr, arm.scale[:], arm.rotation_euler[:]
for label, path, fbx in [('man', f'{INC}/walk-japanese-man/scene.gltf', False), ('walk', f'{INC}/mixamo/Walking.fbx', True),
                         ('bag', f'{INC}/mixamo/Walking With Shopping Bag.fbx', True), ('phone', f'{INC}/mixamo/Talking On Phone.fbx', True),
                         ('sphynx', f'{INC}/sphynx_cat__rigged__animated_10_anims/scene.gltf', False), ('blackcat', f'{INC}/an_animated_cat/scene.gltf', False)]:
    arm, bs, act, fr, sc, rot = bones(path, fbx)
    print(f"RIG {label}: {len(bs)} bones, first={bs[:6]}, action={act} range={fr} scale={sc} rot={tuple(round(r,2) for r in rot)}")
    if label in ('sphynx',):
        for a in bpy.data.actions: print('   ', a.name, tuple(a.frame_range))
