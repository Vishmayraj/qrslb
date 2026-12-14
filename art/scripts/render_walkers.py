"""Render one passer-by walking through the finished street, as a transparent layer for the page.
Everything already in the street becomes a holdout (so the stall, the board and the poster hide them), the road
catches their shadow. blender -b --factory-startup art/street.blend --python render_walkers.py -- <who> <out_dir> [test]"""
import bpy, os, sys, math, json, importlib.util
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
def mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
actors = mod('actors')
args = sys.argv[sys.argv.index('--') + 1:]
WHO, OUT = args[0], args[1]; TEST = len(args) > 2 and args[2] == 'test'
os.makedirs(OUT, exist_ok=True)
FPS_OUT = 24

# who walks where. y runs down the street from the camera; lanes keep clear of the stall (x < -0.4)
PLANS = {
    'salaryman':     dict(clip='walk', x=(0.95, 0.85), y=(44, 5.5), pace=1.0, prop='bag'),
    'office_worker': dict(clip='walk', x=(0.15, 0.35), y=(6.0, 46), pace=1.0, prop='phone_ear'),
    'courier':       dict(clip='walk', x=(0.55, 0.3), y=(48, 6.0), pace=1.3, prop=None),
    'grandmother':   dict(clip='walk', x=(1.1, 1.0), y=(30, 6.5), pace=0.7, prop='umbrella'),
    'student':       dict(clip='walk', x=(0.0, 0.3), y=(7.0, 40), pace=0.9, prop='phone_hands'),
}
plan = PLANS[WHO]
sc = bpy.context.scene
cam = sc.camera

# ---- 1. the street becomes a mask, the road a shadow catcher
dg = bpy.context.evaluated_depsgraph_get()
road = None; best = 0
for o in sc.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    if o.type == 'MESH' and o.material_slots and any(s.material and s.material.node_tree and
            any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked for n in s.material.node_tree.nodes)
            for s in o.material_slots):
        o.hide_render = True                    # fog and steam: put back in post as distance haze
        continue
    o.is_holdout = True
    if o.type == 'MESH':
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        zs = [p.z for p in bb]; xs = [p.x for p in bb]; ys = [p.y for p in bb]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if max(zs) < 0.06 and area > best: best, road = area, o
if road:
    road.is_holdout = False; road.is_shadow_catcher = True
print("ROAD", road and road.name)

# ---- 2. the walker, driven by the Mixamo clip
with bpy.data.libraries.load(r"C:/Projects/QRSLB/art/cast.blend", link=False) as (src, dst):
    dst.collections = [WHO]
coll = dst.collections[0]; sc.collection.children.link(coll)
for o in coll.all_objects: o.is_holdout = False
LOOKS = {'grandmother': {'hair': (0.36, 0.36, 0.38), 'suit': (0.05, 0.042, 0.036)}}   # grey hair, a dark brown-grey suit
for o in coll.all_objects:
    look = LOOKS.get(WHO)
    if not look or o.type != 'MESH': continue
    key = 'hair' if any(k in o.name.lower() for k in ('hair', 'ponytail', 'braid', 'bob')) else ('suit' if 'suit' in o.name.lower() else None)
    if not key: continue
    for sl in o.material_slots:
        if not (sl.material and sl.material.node_tree): continue
        m = sl.material.copy(); sl.material = m
        for n in m.node_tree.nodes:
            for name in ('Base Color', 'Color'):
                if n.type in ('BSDF_PRINCIPLED', 'BSDF_HAIR_PRINCIPLED', 'BSDF_HAIR') and name in n.inputs:
                    for l in list(n.inputs[name].links): m.node_tree.links.remove(l)
                    n.inputs[name].default_value = (*look[key], 1)
            if n.type == 'BSDF_HAIR_PRINCIPLED' and 'Melanin' in n.inputs:
                n.inputs['Melanin'].default_value = 0.12
        print("LOOK", WHO, o.name, key)
rig = next(o for o in coll.objects if o.type == 'ARMATURE')
clips = bpy.data.collections.new('clips'); sc.collection.children.link(clips); clips.hide_render = True
srcarm = actors.import_clip(actors.CLIPS[plan['clip']], clips)
for o in clips.all_objects: o.is_holdout = False
act = actors.retarget(rig, srcarm, f'{WHO}_walk', in_place=True)
cyc = int(act.frame_range[1])

# how far one cycle carries him: the clip's own hip travel, scaled to his height
hip_s = next(b.name for b in srcarm.pose.bones if b.name.endswith('Hips'))
sc.frame_set(0); a = (srcarm.matrix_world @ srcarm.pose.bones[hip_s].head).copy()
sc.frame_set(cyc); b = (srcarm.matrix_world @ srcarm.pose.bones[hip_s].head).copy()
src_h = (srcarm.matrix_world @ srcarm.data.bones[hip_s].head_local).z
man_h = (rig.matrix_world @ rig.data.bones['mixamorig:Hips'].head_local).z
stride = (b - a).length * man_h / max(src_h, 1e-6)
speed = stride / cyc * 24 * plan['pace']                    # metres a second
(x0, x1), (y0, y1) = plan['x'], plan['y']
dist = math.hypot(x1 - x0, y1 - y0)
frames = int(dist / speed * 24)
print("STRIDE", round(stride, 2), "SPEED", round(speed, 2), "FRAMES", frames)

# loop the clip with the NLA, sped up or slowed by the pace
rig.animation_data.action = None
tr = rig.animation_data.nla_tracks.new(); st = tr.strips.new('walk', 0, act)
st.scale = 1 / plan['pace']; st.repeat = frames / (cyc / plan['pace']) + 1

# walk the path, facing the way he goes
heading = math.atan2(-(x1 - x0), (y1 - y0))               # rest pose faces -y; turn to face (x1-x0, y1-y0)
rig.rotation_euler = (0, 0, heading + math.pi)
rig.location = (x0, y0, 0); rig.keyframe_insert('location', frame=0)
rig.location = (x1, y1, 0); rig.keyframe_insert('location', frame=frames)
for fc in (rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
try:
    for layer in rig.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
except AttributeError:
    pass

# ---- 3. what they carry, and the arm that carries it (an upper NLA track that only moves those bones)
def overlay(spec):
    ov = bpy.data.actions.new(f'{WHO}_hold')
    path_act = rig.animation_data.action
    rig.animation_data.action = ov
    sc.frame_set(0)
    import people
    for bone, d in spec:
        people.aim(rig, bone, d)
        rig.pose.bones['mixamorig:' + bone].keyframe_insert('rotation_quaternion', frame=0)
    rig.animation_data.action = path_act
    t2 = rig.animation_data.nla_tracks.new(); s2 = t2.strips.new('hold', 0, ov)
    s2.blend_type = 'REPLACE'; s2.repeat = 1; s2.frame_end = frames + 2

sys.path.insert(0, HERE)
def bone_prop(obj, bone):
    obj.parent = rig; obj.parent_type = 'BONE'; obj.parent_bone = 'mixamorig:' + bone
    coll.objects.link(obj); obj.is_holdout = False

def matte(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    return m

def make_box(name, size, mat):
    me = bpy.data.meshes.new(name); sx, sy, sz = (v / 2 for v in size)
    me.from_pydata([(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(mat); return bpy.data.objects.new(name, me)

prop = plan['prop']
if prop in ('phone_ear', 'phone_hands'):
    ph = make_box('phone', (0.07, 0.15, 0.01), matte('phone', (0.02, 0.02, 0.025), 0.2, 0.5))
    if prop == 'phone_ear':
        overlay([('RightArm', (0.2, -0.45, -0.6)), ('RightForeArm', (0.1, 0.35, 1)), ('Head', (0.05, -0.2, 1))])
        bone_prop(ph, 'RightHand'); ph.location = (0.0, 0.08, 0.03)
    else:
        overlay([('LeftArm', (0.15, 0.25, -1)), ('LeftForeArm', (1, -0.35, 0.25)),
                 ('RightArm', (0.15, -0.25, -1)), ('RightForeArm', (1, 0.35, 0.25)), ('Neck', (0.35, 0, 1)), ('Head', (0.7, 0, 1))])
        bone_prop(ph, 'RightHand'); ph.location = (0.0, 0.1, 0.04)
        # the screen's glow on his face
        sm = bpy.data.materials.new('phone_glow'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.6, 0.8, 1, 1); em.inputs['Strength'].default_value = 6
        out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
        scr = make_box('phone_screen', (0.06, 0.13, 0.002), sm); bone_prop(scr, 'RightHand'); scr.location = (0.0, 0.1, 0.05)
elif prop == 'umbrella':
    # hand in front of the chest, shaft straight up, canopy over her head; a slight stoop
    overlay([('RightArm', (0.35, -0.1, -0.9)), ('RightForeArm', (0.5, 0.5, 0.7)), ('Spine1', (0.22, 0, 1)), ('Neck', (0.3, 0, 1))])
    # the umbrella follows her hand but stays upright, as a held umbrella does
    grip = bpy.data.objects.new('umbrella_grip', None); coll.objects.link(grip)
    cl = grip.constraints.new('COPY_LOCATION'); cl.target = rig; cl.subtarget = 'mixamorig:RightHand'
    bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.85, location=(0, 0, 0))
    pole = bpy.context.active_object; pole.data.materials.append(matte('pole', (0.1, 0.1, 0.1), 0.3, 1))
    for c in pole.users_collection: c.objects.unlink(pole)
    coll.objects.link(pole); pole.is_holdout = False; pole.parent = grip; pole.location = (0, 0, 0.4)
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.5, depth=0.2, location=(0, 0, 0))
    can = bpy.context.active_object; can.data.materials.append(matte('canopy', (0.02, 0.02, 0.025), 0.15))
    for c in can.users_collection: c.objects.unlink(can)
    coll.objects.link(can); can.is_holdout = False; can.parent = grip; can.location = (0, 0, 0.82)
elif prop == 'bag':
    pass                                            # the bag clip's own arm; the bag itself: a paper carrier
    bg = make_box('bag', (0.12, 0.3, 0.32), matte('bag', (0.55, 0.45, 0.33), 0.8))
    bone_prop(bg, 'LeftHand'); bg.location = (0, 0.22, 0)

# ---- 3b. a soft contact shadow under the feet: the street's neon is too diffuse to cast one, and without it they float
sh_me = bpy.data.meshes.new('contact'); k = 0.42
sh_me.from_pydata([(-k, -k * 1.5, 0), (k, -k * 1.5, 0), (k, k * 1.5, 0), (-k, k * 1.5, 0)], [], [(0, 1, 2, 3)])
sh_me.uv_layers.new()
sm = bpy.data.materials.new('contact'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / k, 1 / (k * 1.5), 1)
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.6
tr_ = nt.nodes.new('ShaderNodeBsdfTransparent'); bk = nt.nodes.new('ShaderNodeBsdfDiffuse'); bk.inputs['Color'].default_value = (0, 0, 0, 1)
mx = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
nt.links.new(gr.outputs['Fac'], pw.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[0])
nt.links.new(mul.outputs[0], mx.inputs['Fac']); nt.links.new(tr_.outputs[0], mx.inputs[1]); nt.links.new(bk.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs['Surface'])
sh_me.materials.append(sm)
shadow = bpy.data.objects.new('contact_shadow', sh_me); coll.objects.link(shadow); shadow.is_holdout = False
shadow.visible_shadow = False
cl_ = shadow.constraints.new('COPY_LOCATION'); cl_.target = rig; cl_.subtarget = 'mixamorig:Hips'; cl_.use_z = False
shadow.location.z = 0.004
cr_ = shadow.constraints.new('COPY_ROTATION'); cr_.target = rig; cr_.use_x = False; cr_.use_y = False

# ---- 4. frame only what he crosses, at the page's size
pts = []
for t in (0, 0.25, 0.5, 0.75, 1):
    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    for dx in (-0.6, 0.6):
        for z in (-0.05, 2.15):
            pts.append(world_to_camera_view(sc, cam, Vector((x + dx, y + dx * 0.3, z))))
u0 = max(0, min(p.x for p in pts) - 0.01); u1 = min(1, max(p.x for p in pts) + 0.01)
v0 = max(0, min(p.y for p in pts) - 0.01); v1 = min(1, max(p.y for p in pts) + 0.01)
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 2880, 1800, 100
r.use_border = True; r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0, u1, v0, v1
r.film_transparent = True; r.use_persistent_data = True
sc.cycles.samples = 16 if TEST else 32; sc.cycles.use_denoising = True
cam.data.dof.use_dof = True
img = r.image_settings
if hasattr(img, 'media_type'): img.media_type = 'IMAGE'
img.file_format = 'PNG'; img.color_mode = 'RGBA'; img.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)

step = 24 // FPS_OUT
todo = list(range(0, frames + 1, step))
if TEST: todo = todo[::max(1, len(todo) // 4)][:4]
meta = dict(who=WHO, rect=[u0 * 100, (1 - v1) * 100, (u1 - u0) * 100, (v1 - v0) * 100], fps=FPS_OUT, frames=len(todo),
            depth=[], plan={k: v for k, v in plan.items()})
for i, f in enumerate(todo):
    sc.frame_set(f)
    t = f / frames
    meta['depth'].append(round(y0 + (y1 - y0) * t, 2))
    r.filepath = f"{OUT}/{WHO}_{i:04d}.png"
    bpy.ops.render.render(write_still=True)
json.dump(meta, open(f"{OUT}/{WHO}.json", 'w'))
print("WALKER DONE", WHO, len(todo), meta['rect'])
