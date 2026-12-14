"""Put the people who stay put into the street: posed by hand, baked into the plate.
The passers-by walk, so they are rendered separately as moving layers (see actors.py)."""
import bpy, math
from mathutils import Vector, Matrix, Euler

CAST_BLEND = r"C:/Projects/QRSLB/art/cast.blend"


def load(names, coll):
    with bpy.data.libraries.load(CAST_BLEND, link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n in names]
    rigs = {}
    for c in dst.collections:
        for o in c.objects:
            coll.objects.link(o)
            if o.type == 'ARMATURE':
                rigs[c.name] = o
    return rigs


def frame(arm):
    """The body's own directions in the world: forward (where the face looks), left, up (towards the head)."""
    m = arm.matrix_world.to_3x3()
    return (m @ Vector((0, -1, 0))).normalized(), (m @ Vector((1, 0, 0))).normalized(), (m @ Vector((0, 0, 1))).normalized()


def aim(arm, bone, fwd_left_up):
    """Turn a bone so it points along a direction given in the body's own frame."""
    bpy.context.view_layer.update()
    f, l, u = frame(arm)
    d = (f * fwd_left_up[0] + l * fwd_left_up[1] + u * fwd_left_up[2]).normalized()
    pb = arm.pose.bones['mixamorig:' + bone]
    loc, rot, sc = (arm.matrix_world @ pb.matrix).decompose()
    y = rot.to_matrix().col[1].normalized()
    new = Matrix.LocRotScale(loc, y.rotation_difference(d) @ rot, sc)
    pb.matrix = arm.matrix_world.inverted() @ new


def pose(arm, spec):
    for bone, d in spec:      # listed parents first
        aim(arm, bone, d)
    bpy.context.view_layer.update()


def bone_z(arm, bone):
    return (arm.matrix_world @ arm.pose.bones['mixamorig:' + bone].head).z


ARMS_DOWN = [('LeftArm', (0.05, 0.25, -1)), ('LeftForeArm', (0.15, 0.1, -1)),
             ('RightArm', (0.05, -0.25, -1)), ('RightForeArm', (0.15, -0.1, -1))]


def add_people(coll, stall_x, stall_y, bench_xy, half):
    rigs = load({'oden_vendor', 'customer', 'sleeper'}, coll)

    # the oden vendor, between the wall and his cart, looking down into the pot
    v = rigs.get('oden_vendor')
    if v:
        v.location = (-half + 0.42, stall_y - 0.25, 0); v.rotation_euler = (0, 0, math.pi / 2)
        pose(v, [('Spine1', (0.15, 0, 1)), ('Neck', (0.3, 0, 1)), ('Head', (0.45, 0, 1)),
                 ('LeftArm', (0.35, 0.25, -1)), ('LeftForeArm', (1, 0.15, -0.15)),
                 ('RightArm', (0.4, -0.2, -1)), ('RightForeArm', (1, -0.25, 0.2))])

    # a customer on the middle stool, eating, turned to the stall
    c = rigs.get('customer')
    if c:
        c.location = (stall_x + 1.05, stall_y, 0); c.rotation_euler = (0, 0, -math.pi / 2)
        pose(c, [('LeftUpLeg', (1, 0.1, -0.08)), ('LeftLeg', (0.1, 0, -1)),
                 ('RightUpLeg', (1, -0.1, -0.08)), ('RightLeg', (0.15, 0, -1)),
                 ('Spine', (0.2, 0, 1)), ('Spine1', (0.3, 0, 1)), ('Spine2', (0.3, 0, 1)), ('Head', (0.45, 0, 1)),
                 ('LeftArm', (0.75, 0.3, -0.55)), ('LeftForeArm', (1, -0.25, 0.1)),
                 ('RightArm', (0.75, -0.3, -0.55)), ('RightForeArm', (1, 0.2, 0.25))])
        c.location.z += 0.56 - bone_z(c, 'Hips')

    # the drunk, flat on his back on the bench, one arm hanging off towards the street
    s = rigs.get('sleeper')
    if s:
        bx, by = bench_xy
        dg = bpy.context.evaluated_depsgraph_get()
        hit, at, *_ = bpy.context.scene.ray_cast(dg, Vector((bx, by, 3)), Vector((0, 0, -1)))
        top = at.z if hit else 0.45
        s.rotation_euler = (-math.pi / 2, 0, 0)
        s.location = (bx, by - 0.85, top + 0.13)
        pose(s, [('LeftArm', (-1, 0.55, -0.25)), ('LeftForeArm', (-1, 0.15, 0.05)),
                 ('RightArm', (0.05, -0.2, -1)), ('RightForeArm', (0.3, -0.1, -1)),
                 ('Head', (0.1, 0.55, 1)),
                 ('RightUpLeg', (0.55, -0.1, -1)), ('RightLeg', (-0.6, 0, -1))])
    print("PEOPLE", sorted(rigs))
    return rigs
