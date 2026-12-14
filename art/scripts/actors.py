"""
Actors for the QRSLB street: the scanned Japanese man driven by the Mixamo clips, and the two cats.

retarget(man_arm, clip_path) -> action on man_arm (baked, world-space delta from rest, so differing
bone orientations between the glTF and FBX imports do not matter).
"""
import bpy, re
from mathutils import Matrix, Vector

INC = r"C:/Projects/QRSLB/art/incoming"
CLIPS = {
    'walk':  f"{INC}/mixamo/Walking.fbx",
    'bag':   f"{INC}/mixamo/Walking With Shopping Bag.fbx",
    'phone': f"{INC}/mixamo/Talking On Phone.fbx",
}

def _key(name):
    """'mixamorig:LeftArm_012' and 'mixamorig:LeftArm' -> 'LeftArm'."""
    n = name.split(':')[-1]
    return re.sub(r'_\d+$', '', n)

def import_man(coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{INC}/walk-japanese-man/scene.gltf")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
    arm = next(o for o in new if o.type == 'ARMATURE')
    return arm, new

def import_clip(path, coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o)
        if o.type == 'MESH':
            o.hide_render = True; o.hide_viewport = True
    return next(o for o in new if o.type == 'ARMATURE')

def retarget(man, src, name, in_place=True, frames=None):
    """Bake src's motion onto man as a new action called name. Returns the action."""
    scene = bpy.context.scene
    act = src.animation_data.action
    f0, f1 = (int(act.frame_range[0]), int(act.frame_range[1])) if frames is None else frames
    src_bones = {_key(b.name): b.name for b in src.pose.bones}
    pairs = [(pb, src_bones[_key(pb.name)]) for pb in man.pose.bones if _key(pb.name) in src_bones]
    # hierarchy order, parents first
    depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
    pairs.sort(key=lambda p: depth(p[0]))

    def rest_world(arm, bone):
        return arm.matrix_world @ arm.data.bones[bone].matrix_local
    man_rest = {pb.name: rest_world(man, pb.name) for pb, _ in pairs}
    src_rest = {s: rest_world(src, s) for _, s in pairs}
    # height ratio for hip translation
    hips_m = next(pb for pb, s in pairs if _key(pb.name) == 'Hips')
    hips_s = next(s for pb, s in pairs if _key(pb.name) == 'Hips')
    ratio = man_rest[hips_m.name].translation.z / max(1e-6, src_rest[hips_s].translation.z)

    new = bpy.data.actions.new(name)
    if man.animation_data is None: man.animation_data_create()
    man.animation_data.action = new
    for pb, _ in pairs:
        pb.rotation_mode = 'QUATERNION'
    scene.frame_set(f0)
    bpy.context.view_layer.update()
    start_hips = (src.matrix_world @ src.pose.bones[hips_s].matrix).translation.copy()
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for pb, s in pairs:
            spw = src.matrix_world @ src.pose.bones[s].matrix
            if pb is hips_m:      # hips: whole orientation, as a change from rest
                delta = spw.to_quaternion() @ src_rest[s].to_quaternion().inverted()
                want_rot = delta @ man_rest[pb.name].to_quaternion()
            else:                 # everything else: point the bone where the source bone points
                pb.matrix_basis = Matrix.Identity(4)
                bpy.context.view_layer.update()
                cur = man.matrix_world @ pb.matrix
                cur_dir = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
                tgt_dir = (spw.to_3x3() @ Vector((0, 1, 0))).normalized()
                want_rot = cur_dir.rotation_difference(tgt_dir) @ cur.to_quaternion()
            if pb is hips_m:
                t = (spw.translation - start_hips) * ratio
                if in_place: t.x = 0.0; t.y = 0.0
                loc = man_rest[pb.name].translation + t
            else:
                loc = (man.matrix_world @ pb.matrix).translation
            want = Matrix.Translation(loc) @ want_rot.to_matrix().to_4x4()
            pb.matrix = man.matrix_world.inverted() @ want
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=f - f0)
            if pb is hips_m:
                pb.keyframe_insert('location', frame=f - f0)
    return new
