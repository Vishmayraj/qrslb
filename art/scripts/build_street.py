"""
Builds the QRSLB night street in Blender from Poly Haven CC0 assets.

Run:
  blender -b --factory-startup --python build_street.py -- <mode> [out.png]
  mode: test (low-res preview), plate (final background), save (.blend only)

Camera looks down +Y. The poster (pure white light box) hangs off the right-hand building near the camera.
Everything is seeded so every run produces the same street.
"""
import bpy, bmesh, math, os, random, sys, glob
from mathutils import Vector, Euler

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['test']
MODE = ARGS[0]
OUT = ARGS[1] if len(ARGS) > 1 else None

ROOT = r"C:/Projects/QRSLB/art"
PHV = ROOT + "/polyhaven"
FONTS = ROOT + "/fonts"
rnd = random.Random(7)
CLOSED = []
BANNED = {'喫茶ねこ', '夜猫', 'ネコ舎', 'NEKO', 'カラオケ', '麻雀', '占い'}
FORTUNE = []
PAWN = []
EXTRA_LABELS = []
FRONT_LIT = []     # cats, and anything people gather for
srnd = random.Random(31)        # shop kinds and their contents
frnd = random.Random(11)        # flicker groups and border colours only; keeps the layout seed untouched
FLICK = {1: [], 2: [], 3: []}   # group -> [(material, strength)]
CUR = [0]                       # the flicker group of the sign being built (0 = steady)

def sign_group():
    CUR[0] = frnd.choice([0, 0, 0, 1, 2, 3])
    return CUR[0]

STREET_W = 6.4          # wall to wall
HALF = STREET_W / 2
STREET_END = 62.0
# the poster hangs off the right-hand building, close to the camera; 3:4 like the HTML board
PX, PY, PZ = 1.5, 3.9, 2.4
PW, PH = 1.5, 2.0
CAM = (0.4, 0.0, 1.65)
# where life happens (the animated loops are rendered against these)
STALL_Y = 8.6            # yatai food stall, left side
BENCH_Y = 14.5           # bench for the sleeper, left side
CATS = (-1.1, 6.6)       # the cats' corner, by the stall

# palette (linear-ish emission colours)
CYAN    = (0.05, 0.85, 1.0)
MAGENTA = (1.0, 0.06, 0.42)
AMBER   = (1.0, 0.52, 0.02)
RED     = (1.0, 0.08, 0.06)
WHITE   = (1.0, 0.95, 0.88)
TEAL    = (0.1, 1.0, 0.65)
SIGN_COLOURS = [CYAN, MAGENTA, AMBER, CYAN, MAGENTA, RED, WHITE, TEAL]

# ───────────────────────────── helpers ─────────────────────────────

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)

def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def link(obj, c):
    for uc in obj.users_collection:
        uc.objects.unlink(obj)
    c.objects.link(obj)
    return obj

ASSETS = {}
def import_gltf(asset, res='1k'):
    files = glob.glob(f"{PHV}/{asset}/*_{res}.gltf") or glob.glob(f"{PHV}/{asset}/*.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=files[0])
    new = [o for o in bpy.data.objects if o not in before]
    kit = coll('KIT')
    for o in new:
        link(o, kit)
    meshes = [o for o in new if o.type == 'MESH']
    ASSETS[asset] = meshes
    return {o.name: o for o in meshes}

def place_asset(asset, loc, rot_z=0.0, pick=None, c=None, centre=True):
    """Place every mesh of an asset (or those pick() accepts) as one rigid group."""
    objs = [o for o in ASSETS[asset] if pick is None or pick(o.name)]
    if not objs: return
    ref = sum((o.matrix_world.translation for o in objs), Vector()) / len(objs) if centre else Vector()
    ref.z = 0
    e = bpy.data.objects.new(f'{asset}_grp', None)
    e.location = Vector(loc); e.rotation_euler = Euler((0, 0, rot_z))
    (c or bpy.context.scene.collection).objects.link(e)
    for o in objs:
        n = o.copy(); n.parent = None
        (c or bpy.context.scene.collection).objects.link(n)
        mw = o.matrix_world.copy(); mw.translation -= ref
        n.parent = e
        n.matrix_parent_inverse.identity()
        n.matrix_basis = mw
    return e

def place(src, loc, rot_z=0.0, scale=1.0, c=None, name=None):
    o = src.copy()           # shares mesh data (instance)
    o.parent = None
    o.location = Vector(loc)
    o.rotation_mode = 'XYZ'
    o.rotation_euler = Euler((0, 0, rot_z))
    o.scale = (scale, scale, scale)
    if name: o.name = name
    (c or bpy.context.scene.collection).objects.link(o)
    return o

def mat_emit(name, colour, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*colour, 1)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    if CUR[0]:
        FLICK[CUR[0]].append((m, strength))
    return m

def mat_pbr(name, colour, rough=0.5, metal=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m

# Meshes are built straight from data (no operators): operators slow down as the scene grows.
_CUBE_F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
def _mesh(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li, co in zip(poly.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = co
    me.update()
    return me

def box(name, size, loc, mat, c, rot_z=0.0):
    sx, sy, sz = (v / 2 for v in size)
    verts = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    me = _mesh(name, verts, [tuple(reversed(f)) for f in _CUBE_F])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = (0, 0, rot_z)
    c.objects.link(o)
    return o

def plane(name, w, h, loc, rot, mat, c):
    me = _mesh(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot
    c.objects.link(o)
    return o

def img_mat(name, path, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    out = nt_.nodes.new('ShaderNodeOutputMaterial'); tx = nt_.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(path)
    if strength:
        em = nt_.nodes.new('ShaderNodeEmission'); em.name = 'Emission'; em.inputs['Strength'].default_value = strength
        nt_.links.new(tx.outputs['Color'], em.inputs['Color']); nt_.links.new(em.outputs[0], out.inputs[0])
    else:
        bs = nt_.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.85
        nt_.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt_.links.new(bs.outputs[0], out.inputs[0])
    return m

def img_alpha(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    out = nt_.nodes.new('ShaderNodeOutputMaterial'); tx = nt_.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path)
    bs = nt_.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.9
    nt_.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt_.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
    nt_.links.new(bs.outputs[0], out.inputs[0])
    return m

_fonts = {}
def font(fname):
    if fname not in _fonts:
        _fonts[fname] = bpy.data.fonts.load(f"{FONTS}/{fname}")
    return _fonts[fname]

def text_obj(name, body, fname, size, loc, rot, mat, c, vertical=False, extrude=0.01):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = "\n".join(body) if vertical else body
    cu.font = font(fname)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_line = 0.92
    o = bpy.data.objects.new(name, cu)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(mat)
    c.objects.link(o)
    TEXTS.append((o, body))
    return o

TEXTS = []

# ───────────────────────────── scene ─────────────────────────────

def build():
    reset()
    scene = bpy.context.scene
    world_c = coll('STREET')
    board_c = coll('BOARD')
    kit_c = coll('KIT')

    # ---- import kits (hidden instances source)
    facade = import_gltf('modular_urban_apartments_facade')
    props = {}
    for a in ['rollershutter_door', 'rollershutter_window_01', 'rollershutter_window_02', 'exterior_aircon_unit',
              'street_lamp_02', 'modular_street_seating', 'utility_box_01', 'utility_box_02', 'metal_trash_can',
              'plastic_crate_01', 'plastic_crate_02', 'potted_plant_01', 'potted_plant_02', 'potted_plant_04',
              'planter_box_01', 'planter_box_02', 'planter_pot_clay', 'shrub_01', 'security_camera_01',
              'security_camera_02', 'water_manhole_cover', 'trashbag', 'modular_metal_gutter', 'street_rat']:
        props.update(import_gltf(a))
    pave = import_gltf('herringbone_pavement_02', '2k')
    kit_c.hide_render = True
    kit_c.hide_viewport = True

    # ---- materials
    m_interior_dark = mat_pbr('interior_dark', (0.012, 0.012, 0.015), 0.8)
    m_frame = mat_pbr('board_frame', (0.015, 0.016, 0.02), 0.35, 0.7)
    m_board = mat_emit('board_light', (1, 1, 1), 7.0)
    m_sign_body = mat_pbr('sign_body', (0.02, 0.02, 0.025), 0.4, 0.6)
    m_cable = mat_pbr('cable', (0.005, 0.005, 0.006), 0.45)
    m_pole = mat_pbr('pole', (0.18, 0.18, 0.17), 0.7)
    m_vending_body = mat_pbr('vending_body', (0.75, 0.76, 0.78), 0.3, 0.2)
    m_backwall = mat_pbr('back_wall', (0.03, 0.03, 0.035), 0.6)

    # ---- wet herringbone street
    pave_mat = list(pave.values())[0].active_material
    nt = pave_mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    rough_link = bsdf.inputs['Roughness'].links[0] if bsdf.inputs['Roughness'].links else None
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 0.35; noise.inputs['Detail'].default_value = 6
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.46; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.56; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    if rough_link:
        nt.links.new(rough_link.from_socket, mul.inputs[0])
    else:
        mul.inputs[0].default_value = 0.6
    nt.links.new(ramp.outputs['Color'], mul.inputs[1])   # puddles -> roughness 0
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.35
    nt.links.new(mul.outputs[0], sc.inputs[0])
    nt.links.new(sc.outputs[0], bsdf.inputs['Roughness'])
    # darken wet base colour
    bc_link = bsdf.inputs['Base Color'].links[0] if bsdf.inputs['Base Color'].links else None
    if bc_link:
        dark = nt.nodes.new('ShaderNodeMixRGB'); dark.blend_type = 'MULTIPLY'; dark.inputs['Fac'].default_value = 1
        dark.inputs['Color2'].default_value = (0.38, 0.38, 0.4, 1)
        nt.links.new(bc_link.from_socket, dark.inputs['Color1'])
        nt.links.new(dark.outputs[0], bsdf.inputs['Base Color'])

    bm = bmesh.new()
    y0, y1 = -4.0, STREET_END + 4
    verts = [bm.verts.new(v) for v in [(-HALF - .1, y0, 0), (HALF + .1, y0, 0), (HALF + .1, y1, 0), (-HALF - .1, y1, 0)]]
    f = bm.faces.new(verts)
    uv = bm.loops.layers.uv.new('UVMap')
    TILE = 1.6
    for loop in f.loops:
        co = loop.vert.co
        loop[uv].uv = (co.x / TILE, co.y / TILE)
    me = bpy.data.meshes.new('street'); bm.to_mesh(me); bm.free()
    street = bpy.data.objects.new('street', me); me.materials.append(pave_mat)
    world_c.objects.link(street)


    # ---- damp, darker plaster and trim (done first, so per-building tints build on it)
    def multiply(m, colour):
        b = m.node_tree.nodes.get('Principled BSDF')
        if not b: return m
        lk = b.inputs['Base Color'].links
        mx = m.node_tree.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1
        mx.inputs['Color2'].default_value = (*colour, 1)
        if lk: m.node_tree.links.new(lk[0].from_socket, mx.inputs['Color1'])
        else: mx.inputs['Color1'].default_value = b.inputs['Base Color'].default_value
        m.node_tree.links.new(mx.outputs[0], b.inputs['Base Color'])
        return m
    for m in list(bpy.data.materials):
        if m.name.startswith(('modular_urban_apartments_facade_plaster', 'modular_urban_apartments_facade_trim')):
            multiply(m, (0.6, 0.58, 0.6))
    plaster = next(m for m in bpy.data.materials if m.name.startswith('modular_urban_apartments_facade_plaster'))

    def tinted(colour, name):
        m = plaster.copy(); m.name = name
        return multiply(m, colour)

    def wall_coords(nt_):
        """Object coords folded so a wall reads the same whichever way it faces: (x + y, z)."""
        tc_ = nt_.nodes.new('ShaderNodeTexCoord'); sx = nt_.nodes.new('ShaderNodeSeparateXYZ'); cx = nt_.nodes.new('ShaderNodeCombineXYZ')
        add = nt_.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
        nt_.links.new(tc_.outputs['Object'], sx.inputs[0])
        nt_.links.new(sx.outputs['X'], add.inputs[0]); nt_.links.new(sx.outputs['Y'], add.inputs[1])
        nt_.links.new(add.outputs[0], cx.inputs['X']); nt_.links.new(sx.outputs['Z'], cx.inputs['Y'])
        return cx.outputs[0]

    def tiles(name, c1, c2, rough=0.3):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; b = nt_.nodes['Principled BSDF']
        br = nt_.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 0.2; br.inputs['Row Height'].default_value = 0.07
        br.inputs['Mortar Size'].default_value = 0.005; br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1)
        br.inputs['Mortar'].default_value = (0.04, 0.04, 0.04, 1)
        nt_.links.new(wall_coords(nt_), br.inputs['Vector']); nt_.links.new(br.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough
        return m

    def skin(obj, mat):
        for s in obj.material_slots:
            if s.material and s.material.name.startswith('modular_urban_apartments_facade_plaster'):
                s.link = 'OBJECT'; s.material = mat
        return obj

    def box3(name, size, loc, rot, mat, c):
        o = box(name, size, loc, mat, c); o.rotation_euler = rot; return o

    WALL_TINTS = [(0.75, 1.0, 0.88), (1.0, 0.72, 0.78), (0.72, 0.84, 1.0), (1.0, 0.92, 0.66), (0.9, 0.9, 0.92),
                  (1.0, 0.62, 0.5), (0.55, 0.88, 0.86), (1.0, 1.0, 1.0), (0.86, 0.76, 1.0)]
    TILE_SETS = [((0.34, 0.29, 0.24), (0.3, 0.25, 0.2)), ((0.22, 0.27, 0.32), (0.19, 0.23, 0.28)),
                 ((0.46, 0.46, 0.44), (0.41, 0.41, 0.4)), ((0.36, 0.17, 0.14), (0.3, 0.14, 0.12))]
    m_cloth = [mat_pbr(f'cloth_{i}', c, 0.8) for i, c in enumerate(
        [(0.6, 0.6, 0.62), (0.5, 0.08, 0.1), (0.1, 0.2, 0.5), (0.7, 0.55, 0.2), (0.15, 0.4, 0.3), (0.7, 0.3, 0.45)])]
    m_rail = [mat_pbr('rail_dark', (0.03, 0.03, 0.035), 0.4, 0.8), mat_pbr('rail_frost', (0.42, 0.45, 0.48), 0.25)]
    AWNINGS = [(0.35, 0.03, 0.03), (0.03, 0.08, 0.3), (0.05, 0.22, 0.1), (0.4, 0.25, 0.02), (0.02, 0.02, 0.02)]
    ROOM_TINTS = [(1.0, 0.72, 0.42), (1.0, 0.8, 0.6), (0.7, 0.85, 1.0), (1.0, 0.9, 0.8), (0.45, 0.6, 1.0), (1.0, 0.62, 0.35)]
    NAMES = ['喫茶ねこ', 'ラーメン', '居酒屋', 'カラオケ', '焼鳥', '薬', '24時間', '古着', '寿司', '夜猫', '占い', 'ゲーム',
             '書店', '銭湯', '餃子', '中華', '酒場', '珈琲', '電器', '理容', 'バー', 'スナック', '麻雀', '質', '整体', '花屋',
             '弁当', 'たこ焼', 'ネコ舎', '写真', '鍼灸', '洋食', '定食', '立飲み', 'うどん', 'そば']
    SHORT = [n for n in NAMES if len(n) <= 3] + ['BAR', 'CAFE', '2F', '3F', 'B1', 'OPEN', 'NEKO', 'SNACK']
    FONTLIST = ['DelaGothicOne-Regular.ttf', 'ZenKakuGothicNew-Black.ttf', 'MPLUSRounded1c-ExtraBold.ttf',
                'RocknRollOne-Regular.ttf', 'ReggaeOne-Regular.ttf']
    SIGNC = SIGN_COLOURS + [(1.0, 0.85, 0.1), (0.35, 0.3, 1.0), (0.2, 1.0, 0.2), (1.0, 0.35, 0.05)]

    # ---- buildings: each its own colour, some tiled, some with balconies, lights on and off
    walls_plain = [k for k in facade if k.startswith('wall_standard_standard')]
    window_pairs = [(f'wall_window_{s}', f'window_{s}') for s in
                    ['centered_double_01', 'centered_double_02', 'centered_large_01', 'centered_large_02',
                     'centered_small_01', 'centered_small_02', 'offset_small_01', 'offset_small_02',
                     'offset_small_03', 'offset_small_04']]
    shop_pairs = [(f'wall_door_{s}', f'door_{s}') for s in ['window_small_03', 'window_small_04', 'window_small_07',
                                                             'centered_large_01', 'window_small_08']]
    blocked = []          # (side, y0, y1, z0, z1) of balconies, so signs keep clear
    shops = []            # (side, y) of lit shop fronts, for lanterns and awnings

    def tube_rect(cx_, cy_, cz_, w, h, col, strength, plane_='xz'):
        cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.018; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(3); sp.use_cyclic_u = True
        if plane_ == 'xz':
            pts = [(cx_ - w / 2, cy_, cz_ - h / 2), (cx_ + w / 2, cy_, cz_ - h / 2), (cx_ + w / 2, cy_, cz_ + h / 2), (cx_ - w / 2, cy_, cz_ + h / 2)]
        else:
            pts = [(cx_, cy_ - w / 2, cz_ - h / 2), (cx_, cy_ + w / 2, cz_ - h / 2), (cx_, cy_ + w / 2, cz_ + h / 2), (cx_, cy_ - w / 2, cz_ + h / 2)]
        for p_, co in zip(sp.points, pts): p_.co = (*co, 1)
        o = bpy.data.objects.new('tube', cu); o.data.materials.append(mat_emit('tube', col, strength)); world_c.objects.link(o)

    def balcony(side, y, z, wall_mat):
        d = 0.85; xw = side * HALF; xin = xw - side * d
        box('bal_slab', (d, 2.9, 0.14), ((xw + xin) / 2, y + 1.5, z + 0.07), wall_mat, world_c)
        rail = rnd.choice(m_rail + [wall_mat])
        box('bal_front', (0.07, 2.9, 1.0), (xin + side * 0.035, y + 1.5, z + 0.62), rail, world_c)
        for yy in (y + 0.06, y + 2.94):
            box('bal_side', (d, 0.06, 1.0), ((xw + xin) / 2, yy, z + 0.62), rail, world_c)
        if rnd.random() < 0.55:          # laundry
            box('bal_pole', (0.03, 2.6, 0.03), (xw - side * 0.5, y + 1.5, z + 2.05), m_rail[0], world_c)
            yy = y + 0.3
            while yy < y + 2.5:
                w = rnd.uniform(0.3, 0.6); h = rnd.uniform(0.45, 0.85)
                plane('cloth', w, h, (xw - side * 0.5, yy + w / 2, z + 2.05 - h / 2), (math.pi / 2, 0, math.pi / 2), rnd.choice(m_cloth), world_c)
                yy += w + rnd.uniform(0.05, 0.3)
        if rnd.random() < 0.45:
            place_asset(rnd.choice(['potted_plant_01', 'potted_plant_02', 'planter_box_01']),
                        (xw - side * 0.4, y + rnd.uniform(0.5, 2.5), z + 0.14), rnd.uniform(0, 6.28), c=world_c)
        if rnd.random() < 0.3:
            v = rnd.choice(['exterior_aircon_unit', 'exterior_aircon_unit_rusted'])
            place_asset('exterior_aircon_unit', (xw - side * 0.3, y + rnd.uniform(0.6, 2.2), z + 0.14),
                        (math.pi / 2 if side < 0 else -math.pi / 2), pick=lambda n, v=v: n == v, c=world_c)
        blocked.append((side, y - 0.3, y + 3.3, z, z + 3))

    KINDS = {
        'food': ['ラーメン', '居酒屋', '焼鳥', '寿司', '餃子', '中華', '酒場', '喫茶ねこ', '弁当', 'たこ焼', '洋食', '定食', '立飲み', 'うどん', 'そば', '珈琲'],
        'goods': ['薬', '古着', '書店', '電器', '花屋', '写真', '質', '24時間'],
        'game': ['ゲーム', 'カラオケ', '麻雀'],
        'serv': ['理容', '整体', '鍼灸', '占い', '銭湯'],
    }
    BACKS = {'food': [(0.55, 0.42, 0.3), (0.7, 0.6, 0.45), (0.35, 0.2, 0.15)], 'goods': [(0.9, 0.9, 0.88), (0.8, 0.85, 0.9)],
             'game': [(0.9, 0.2, 0.5), (0.1, 0.6, 0.8), (0.95, 0.75, 0.1)], 'serv': [(0.85, 0.85, 0.8), (0.6, 0.75, 0.7)]}
    LIGHTC = {'food': (1, 0.78, 0.55), 'goods': (0.95, 0.98, 1), 'game': (1, 0.6, 0.85), 'serv': (1, 0.95, 0.88)}
    m_shopfloor = mat_pbr('shop_floor', (0.2, 0.19, 0.18), 0.3)
    m_shopceil = mat_pbr('shop_ceil', (0.75, 0.75, 0.73), 0.8)
    m_shopwall = mat_pbr('shop_wall', (0.6, 0.58, 0.55), 0.7)
    m_glass = bpy.data.materials.new('shop_glass'); m_glass.use_nodes = True
    _g = m_glass.node_tree.nodes['Principled BSDF']; _g.inputs['Transmission Weight'].default_value = 1.0
    _g.inputs['Roughness'].default_value = 0.04; _g.inputs['IOR'].default_value = 1.45
    m_alu = mat_pbr('alu', (0.6, 0.62, 0.64), 0.3, 1.0)
    m_shut = [mat_pbr('shutter_a', (0.25, 0.32, 0.45), 0.5, 0.6), mat_pbr('shutter_b', (0.2, 0.26, 0.38), 0.5, 0.6)]
    m_items = [mat_pbr(f'item_{i}', c, 0.4) for i, c in enumerate([(0.8, 0.1, 0.1), (0.1, 0.3, 0.8), (0.95, 0.75, 0.1), (0.1, 0.6, 0.3),
                                                                  (0.9, 0.9, 0.9), (0.95, 0.45, 0.1), (0.9, 0.3, 0.6), (0.2, 0.2, 0.2)])]
    m_ink = mat_pbr('shop_ink', (0.01, 0.01, 0.01), 0.5)
    m_noren_c = [mat_pbr('noren_c0', (0.04, 0.06, 0.2), 0.85), mat_pbr('noren_c1', (0.4, 0.03, 0.04), 0.85), mat_pbr('noren_c2', (0.85, 0.83, 0.78), 0.85)]
    m_closed = img_mat('closed_notice', ROOT + '/regime/notice_closed.png')
    m_closed_fortune = img_mat('closed_fortune', ROOT + '/regime/notice_closed_fortune.png')
    m_pawn_card = img_mat('pawn_card', ROOT + '/regime/pawn_card.png', 0.6)
    m_buff = [mat_pbr(f'buff_{i}', c, 0.8) for i, c in enumerate([(0.2, 0.24, 0.32), (0.16, 0.2, 0.27), (0.3, 0.3, 0.3)])]
    CLOSED.clear()

    def storefront(side, y, lit, wall_mat):
        x = side * HALF
        def o(d): return x + side * d          # d = metres into the building
        yc = y + 1.5
        face = (math.pi / 2, 0, -side * math.pi / 2)   # a plane on this side, facing the street
        box('lintel', (0.4, 3.0, 0.5), (o(0.15), yc, 2.75), wall_mat, world_c)
        box('shop_floor', (2.0, 2.9, 0.04), (o(1.0), yc, 0.02), m_shopfloor, world_c)
        box('shop_ceil', (2.0, 2.9, 0.05), (o(1.0), yc, 2.52), m_shopceil, world_c)
        for yy in (y + 0.06, y + 2.94):
            box('shop_side', (2.0, 0.06, 2.5), (o(1.0), yy, 1.25), m_shopwall, world_c)
        kind = srnd.choices(['food', 'goods', 'game', 'serv'], [45, 25, 12, 18])[0]
        name = srnd.choice(KINDS[kind])
        if side == 1 and 3 <= y < 9 and not FRONT_LIT:
            lit = True; FRONT_LIT.append(y); kind, name = 'food', 'ラーメン'
        if lit and kind == 'goods' and not PAWN: name = '質'
        if name in BANNED: lit = False
        if not lit:                             # shuttered; some by order of the Bureau
            for k in range(24):
                box('shutter', (0.03, 2.86, 0.1), (o(0.22), yc, 0.05 + k * 0.105), m_shut[k % 2], world_c)
            box('shutter_box', (0.25, 2.9, 0.22), (o(0.12), yc, 2.62), m_alu, world_c)
            if name == '占い':
                n = plane(f'fortune_notice_{len(FORTUNE)}', 0.45, 0.6, (o(0.2) - side * 0.02, yc, 1.45), face, m_closed_fortune, world_c)
                FORTUNE.append(n.name)
            elif srnd.random() < 0.6:
                n = plane(f'closed_notice_{len(CLOSED)}', 0.45, 0.6, (o(0.2) - side * 0.02, yc + srnd.uniform(-0.6, 0.6), 1.45), face, m_closed, world_c)
                CLOSED.append(n.name)
            box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), m_shopwall, world_c)
            for _ in range(srnd.randint(1, 3)):      # graffiti, painted over in a grey that doesn't quite match
                bw_, bh_ = srnd.uniform(0.5, 1.3), srnd.uniform(0.3, 0.8)
                plane('buff', bw_, bh_, (o(0.2) - side * 0.025, yc + srnd.uniform(-0.9, 0.9), srnd.uniform(0.5, 1.9)), face,
                      srnd.choice(m_buff), world_c)
            if name in BANNED:
                box('dead_fascia', (0.12, 2.6, 0.5), (side * (HALF - 0.08), yc, 2.95), m_sign_body, world_c)
                text_obj('dead_fascia_txt', name, 'ZenKakuGothicNew-Black.ttf', 0.3, (side * (HALF - 0.15), yc, 2.95), face,
                         mat_pbr('dead_ink', (0.12, 0.12, 0.12), 0.6), world_c)
            return None
        box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), mat_pbr('shop_back', srnd.choice(BACKS[kind]), 0.6), world_c)
        plane('shop_tube', 0.12, 2.4, (o(1.0), yc, 2.49), (math.pi, 0, 0), mat_emit('shop_tube', (1, .97, .92), 14), world_c)
        bpy.ops.object.light_add(type='AREA', location=(o(1.0), yc, 2.42))
        L = bpy.context.active_object; L.data.size = 1.5; L.data.energy = 140 if name == '24時間' else 80
        L.data.color = LIGHTC[kind]; link(L, world_c)
        if name == '質':
            PAWN.append(yc)
            for k in range(13):                                           # grille
                box('grille', (0.015, 0.015, 2.3), (o(0.26), y + 0.2 + k * 0.21, 1.2), m_alu, world_c)
            for z_ in (0.4, 1.2, 2.0):
                box('grille_h', (0.015, 2.8, 0.015), (o(0.26), yc, z_), m_alu, world_c)
            box('pawn_shelf', (0.4, 2.2, 0.04), (o(0.6), yc, 1.0), mat_pbr('pawn_shelf', (0.12, 0.08, 0.05), 0.6), world_c)
            for k in range(7):
                box('old_phone', (0.06, 0.07, 0.15), (o(0.6), yc - 0.9 + k * 0.28, 1.1), mat_pbr('old_phone', (0.05, 0.05, 0.06), 0.35, 0.3), world_c)
            for k in range(3):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.12, location=(o(0.6), yc + 0.3 + k * 0.3, 0.5))
                ln = bpy.context.active_object; ln.data.materials.append(mat_pbr('lens', (0.02, 0.02, 0.02), 0.2, 0.8)); link(ln, world_c)
            pc = plane('pawn_card', 0.24, 0.125, (o(0.4), yc - 0.3, 1.2), face, m_pawn_card, world_c)
            was = CUR[0]; CUR[0] = 1; plane('pawn_tube', 0.06, 2.2, (o(0.45), yc, 2.3), (math.pi, 0, 0), mat_emit('pawn_tube', (0.85, 0.95, 1), 9), world_c); CUR[0] = was
        if kind == 'food':
            box('counter', (0.55, 2.6, 1.0), (o(1.5), yc, 0.5), mat_pbr('counter_wood', (0.25, 0.13, 0.06), 0.5), world_c)
            box('counter_top', (0.62, 2.7, 0.05), (o(1.45), yc, 1.02), mat_pbr('counter_top', (0.1, 0.05, 0.03), 0.3), world_c)
            for k in range(6):
                plane('menu', 0.36, 0.26, (o(1.915), y + 0.35 + k * 0.44, 1.85), face, mat_emit('menu', (1, .95, .85), 2.5), world_c)
            for k in range(3):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.05, location=(o(1.0), y + 0.6 + k * 0.9, 0.72))
                st_ = bpy.context.active_object; st_.data.materials.append(m_shut[0]); link(st_, world_c)
                bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.7, location=(o(1.0), y + 0.6 + k * 0.9, 0.35))
                lg_ = bpy.context.active_object; lg_.data.materials.append(m_alu); link(lg_, world_c)
            mn = srnd.choice(m_noren_c)
            for k in range(3):
                plane('shop_noren', 0.9, 0.62, (o(0.32), y + 0.55 + k * 0.95, 2.2), face, mn, world_c)
                if k < len(name):
                    text_obj('shop_noren_txt', name[k], 'ZenKakuGothicNew-Black.ttf', 0.3, (o(0.32) - side * 0.01, y + 0.55 + k * 0.95, 2.2),
                             face, mat_pbr('noren_ink', (0.9, 0.88, 0.82) if mn is not m_noren_c[2] else (0.05, 0.05, 0.1), 0.8), world_c)
            if srnd.random() < 0.55:            # a lit A-frame menu board out on the street, facing down the street
                ax = side * (HALF - 0.45); ay = y + srnd.uniform(0.4, 2.4)
                box3('aframe', (0.4, 0.04, 0.66), (ax, ay, 0.34), (-0.16, 0, 0), m_sign_body, world_c)
                plane('aframe_face', 0.34, 0.52, (ax, ay - 0.035, 0.36), (math.pi / 2 - 0.16, 0, 0), mat_emit('aframe_face', (1, .86, .66), 0.7), world_c)
                text_obj('aframe_txt', name, 'ZenKakuGothicNew-Black.ttf', 0.085, (ax, ay - 0.045, 0.52), (math.pi / 2 - 0.16, 0, 0), m_ink, world_c)
        elif kind == 'goods':
            plane('shop_glass', 2.8, 2.3, (o(0.25), yc, 1.17), face, m_glass, world_c)
            for yy in (y + 0.1, y + 1.5, y + 2.9):
                box('mullion', (0.06, 0.06, 2.3), (o(0.25), yy, 1.17), m_alu, world_c)
            for u in (0, 1):
                uy = y + 0.78 + u * 1.45
                for z in (0.3, 0.75, 1.2, 1.65):
                    box('shelf', (0.42, 1.25, 0.03), (o(1.7), uy, z), m_shopwall, world_c)
                    for k in range(6):
                        h = srnd.uniform(0.12, 0.3)
                        box('item', (0.22, 0.15, h), (o(1.7), uy - 0.5 + k * 0.2, z + 0.015 + h / 2), srnd.choice(m_items), world_c)
        elif kind == 'game':
            for k in range(2):
                cy = y + 0.8 + k * 1.4
                box('crane_base', (0.72, 0.78, 0.9), (o(1.1), cy, 0.45), srnd.choice(m_items[:3] + m_items[6:7]), world_c)
                box('crane_glass', (0.7, 0.76, 0.8), (o(1.1), cy, 1.3), m_glass, world_c)
                for q in range(7):
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=srnd.uniform(0.07, 0.1),
                                                         location=(o(1.1 + srnd.uniform(-0.22, 0.22)), cy + srnd.uniform(-0.25, 0.25), 1.0 + srnd.uniform(0, 0.12)))
                    pl = bpy.context.active_object; pl.data.materials.append(srnd.choice(m_items)); link(pl, world_c)
                box('crane_top', (0.72, 0.8, 0.22), (o(1.1), cy, 1.82), mat_emit('crane_top', srnd.choice([MAGENTA, CYAN, AMBER]), 4), world_c)
                plane('crane_light', 0.6, 0.66, (o(1.1), cy, 1.69), (math.pi, 0, 0), mat_emit('crane_light', (1, 1, 1), 6), world_c)
        else:
            plane('shop_glass', 2.8, 2.3, (o(0.25), yc, 1.17), face, m_glass, world_c)
            box('mullion', (0.06, 0.06, 2.3), (o(0.25), yc, 1.17), m_alu, world_c)
            box('reception', (0.5, 1.2, 1.0), (o(1.3), y + 0.9, 0.5), mat_pbr('reception', (0.85, 0.85, 0.82), 0.4), world_c)
            plane('serv_panel', 1.4, 0.5, (o(1.915), yc + 0.4, 1.75), face, mat_emit('serv_panel', (1, 1, 1), 1.8), world_c)
            text_obj('serv_txt', name, 'ZenKakuGothicNew-Black.ttf', 0.3, (o(1.905), yc + 0.4, 1.75), face, m_ink, world_c)
        return name

    def tower_mat(name):
        """A dark tower face with a grid of windows, some lit in the city's colours."""
        m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
        out = nt_.nodes.new('ShaderNodeOutputMaterial'); add = nt_.nodes.new('ShaderNodeAddShader')
        bs = nt_.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Base Color'].default_value = (0.03, 0.032, 0.04, 1)
        bs.inputs['Roughness'].default_value = 0.35; bs.inputs['Metallic'].default_value = 0.4
        em = nt_.nodes.new('ShaderNodeEmission'); br = nt_.nodes.new('ShaderNodeTexBrick'); br.offset = 0
        br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 1.5; br.inputs['Row Height'].default_value = 3.0
        br.inputs['Mortar Size'].default_value = 0.55; br.inputs['Bias'].default_value = -0.55
        br.inputs['Color1'].default_value = (*rnd.choice([(1, .78, .5), (.6, .85, 1), (1, .35, .75), (.4, 1, .9), (.95, .95, 1)]), 1)
        br.inputs['Color2'].default_value = (0, 0, 0, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
        nt_.links.new(wall_coords(nt_), br.inputs['Vector']); nt_.links.new(br.outputs['Color'], em.inputs['Color'])
        em.inputs['Strength'].default_value = rnd.uniform(0.8, 1.8)
        nt_.links.new(bs.outputs[0], add.inputs[0]); nt_.links.new(em.outputs[0], add.inputs[1]); nt_.links.new(add.outputs[0], out.inputs[0])
        return m
    TOWER_MATS = [tower_mat(f'towerface_{i}') for i in range(6)]
    STRIPC = [(0, 0.85, 1), (1, 0.1, 0.6), (0.6, 0.2, 1.0), (0, 1, 0.7)]

    def building_side(side):
        rot = math.pi / 2 if side < 0 else -math.pi / 2
        x = side * HALF
        y = -3.0; idx = 0
        while y < STREET_END - 3:
            mods = rnd.choice([2, 2, 3, 3, 4])
            floors = rnd.choice([3, 4, 5, 5, 6, 7, 8])
            wall_mat = (tiles(f'tile_{side}_{y}', *rnd.choice(TILE_SETS)) if rnd.random() < 0.28
                        else tinted(rnd.choice(WALL_TINTS), f'plaster_{side}_{y}'))
            has_bal = rnd.random() < 0.5
            lit_rate = rnd.uniform(0.2, 0.6)
            y_start = y
            for mi in range(mods):
                if y >= STREET_END - 3: break
                origin_y = y + 3 if side < 0 else y
                for fl in range(floors):
                    z = fl * 3.0
                    if fl == 0:
                        wname, iname = rnd.choice(shop_pairs); lit = rnd.random() < 0.85
                    elif rnd.random() < 0.15:
                        wname, iname = rnd.choice(walls_plain), None; lit = False
                    else:
                        wname, iname = rnd.choice(window_pairs); lit = rnd.random() < lit_rate
                    if fl > 0:
                        skin(place(facade[wname], (x, origin_y, z), rot, c=world_c), wall_mat)
                        if iname and iname in facade:
                            place(facade[iname], (x, origin_y, z), rot, c=world_c)
                    if fl == 0:
                        rnd.choice([CYAN, MAGENTA, WHITE, AMBER, (1, .8, .55), (1, .85, .7), TEAL]); rnd.uniform(3, 7)
                        name = storefront(side, y, lit, wall_mat)
                        if name: shops.append((side, y, name))
                    else:
                        m = mat_emit(f'room_{idx}', rnd.choice(ROOM_TINTS), rnd.uniform(0.5, 2.4)) if lit else m_interior_dark
                        plane(f'room_{idx}', 3.0, 3.0, (x + side * 0.55, y + 1.5, z + 1.5), (math.pi / 2, 0, math.pi / 2), m, world_c)
                    idx += 1
                    if fl >= 2 and has_bal and iname:
                        balcony(side, y, z, wall_mat)
                    elif fl >= 1 and rnd.random() < 0.28:
                        v = rnd.choice(['exterior_aircon_unit', 'exterior_aircon_unit_rusted'])
                        place_asset('exterior_aircon_unit', (x - side * 0.25, y + rnd.uniform(0.6, 2.4), z + 0.15), rot,
                                    pick=lambda n, v=v: n == v, c=world_c)
                if rnd.random() < 0.5:
                    place(facade['base_standard_01'], (x, origin_y, 0), rot, c=world_c)
                place(facade['crown_standard_standard_01'], (x, origin_y, floors * 3.0), rot, c=world_c)
                for fl in range(1, floors):
                    place(facade['dado_standard_standard_01'], (x, origin_y, fl * 3.0 - 0.25), rot, c=world_c)
                skin(place(facade['wall_pier_standard_01'], (x, origin_y, 0), rot, c=world_c), wall_mat)
                y += 3.0
            span = y - y_start
            box(f'mass_{side}_{y}', (6, span, floors * 3.0 - 3.0), (x + side * 3.6, y_start + span / 2, 3.0 + (floors * 3.0 - 3.0) / 2), m_backwall, world_c)
            box(f'massg_{side}_{y}', (5, span, 3.0), (x + side * 4.6, y_start + span / 2, 1.5), m_backwall, world_c)
            th = rnd.uniform(20, 62); tz0 = floors * 3.0 + rnd.choice([0, 0, 1.5])
            tset = rnd.choice([0.4, 0.9, 1.6])
            box(f'towerup_{side}_{y}', (8, span, th), (x + side * (tset + 4), y_start + span / 2, tz0 + th / 2), rnd.choice(TOWER_MATS), world_c)
            if rnd.random() < 0.6:                 # an LED strip up the tower's street corner
                was = CUR[0]; CUR[0] = 0
                sc_ = rnd.choice(STRIPC)
                for yy in (y_start + 0.1, y - 0.1):
                    box('ledstrip', (0.08, 0.08, th), (x + side * (tset - 0.02), yy, tz0 + th / 2), mat_emit('ledstrip', sc_, 6), world_c)
                CUR[0] = was
            if rnd.random() < 0.45 and y_start > 4:   # a rooftop sign facing down the street
                col = rnd.choice(SIGNC)
                rw = rnd.uniform(2.2, 3.4); rh = rnd.uniform(1.0, 1.6)
                rx = x + side * (rw / 2 + 0.2); ry = y_start + span / 2; rz = floors * 3.0 + 0.9 + rh / 2
                sign_group()
                tube_rect(rx, ry - 0.12, rz, rw + 0.06, rh + 0.06, frnd.choice(SIGNC), 7)
                box('roof_sign', (rw, 0.2, rh), (rx, ry, rz), mat_emit('roofsign', col, rnd.uniform(2.5, 4)), world_c)
                text_obj('roof_txt', rnd.choice(NAMES), rnd.choice(FONTLIST), rh * 0.55, (rx, ry - 0.11, rz), (math.pi / 2, 0, 0),
                         mat_pbr('roof_ink', (0.01, 0.01, 0.01), 0.5), world_c)
                CUR[0] = 0
                for dx in (-rw / 3, rw / 3):
                    box('roof_leg', (0.06, 0.06, 0.9), (rx + dx, ry, floors * 3.0 + 0.45), m_pole, world_c)

    building_side(-1)
    building_side(+1)

    # end of the street: a tall building facing the camera, covered in signs
    end_mat = tinted((0.8, 0.8, 0.85), 'plaster_end')
    for i in range(-4, 4):
        for fl in range(10):
            wname, iname = rnd.choice(window_pairs) if fl else rnd.choice(shop_pairs)
            skin(place(facade[wname], (i * 3.0 + 3, STREET_END, fl * 3.0), 0.0, c=world_c), end_mat)
            place(facade[iname], (i * 3.0 + 3, STREET_END, fl * 3.0), 0.0, c=world_c)
            lit = rnd.random() < 0.45
            m = mat_emit(f'end_{i}_{fl}', rnd.choice(ROOM_TINTS), rnd.uniform(0.6, 2)) if lit else m_interior_dark
            plane(f'endroom_{i}_{fl}', 3, 3, (i * 3.0 + 1.5, STREET_END + 0.55, fl * 3.0 + 1.5), (math.pi / 2, 0, 0), m, world_c)
    box('end_mass', (30, 6, 30), (0, STREET_END + 3.6, 15), m_backwall, world_c)
    box('end_tower', (26, 8, 60), (0, STREET_END + 4.5, 60), TOWER_MATS[0], world_c)
    for j, ex in enumerate([-2.2, 0.2, 2.4]):
        name = rnd.choice(NAMES); col = rnd.choice(SIGNC); h = 1.1 * len(name) + 0.6
        box('end_sign', (0.95, 0.25, h), (ex, STREET_END - 0.5, 4 + h / 2 + j), mat_emit('end_sign', col, 3.5), world_c)
        text_obj('end_txt', name, rnd.choice(FONTLIST), 0.75, (ex, STREET_END - 0.63, 4 + h / 2 + j), (math.pi / 2, 0, 0),
                 mat_pbr('end_ink', (0.01, 0.01, 0.01), 0.5), world_c, vertical=True)

    # ---- distant city: tall blocks whose windows light at random, above the roofline
    def city_mat(name):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
        out = nt_.nodes.new('ShaderNodeOutputMaterial'); em = nt_.nodes.new('ShaderNodeEmission')
        br = nt_.nodes.new('ShaderNodeTexBrick'); br.offset = 0
        br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 3.0
        br.inputs['Mortar Size'].default_value = 0.7; br.inputs['Bias'].default_value = -0.8
        br.inputs['Color1'].default_value = (*rnd.choice([(1, .75, .45), (.75, .85, 1), (1, .9, .75)]), 1)
        br.inputs['Color2'].default_value = (0.004, 0.004, 0.006, 1); br.inputs['Mortar'].default_value = (0.003, 0.003, 0.005, 1)
        nt_.links.new(wall_coords(nt_), br.inputs['Vector']); nt_.links.new(br.outputs['Color'], em.inputs['Color'])
        em.inputs['Strength'].default_value = rnd.uniform(0.35, 0.9)
        nt_.links.new(em.outputs[0], out.inputs[0])
        return m
    city = [city_mat(f'city_{i}') for i in range(4)]
    for _ in range(70):
        bx = rnd.uniform(-60, 60); by = rnd.uniform(STREET_END + 12, 220)
        w = rnd.uniform(8, 20); h = rnd.uniform(25, 95)
        box('tower', (w, rnd.uniform(8, 20), h), (bx, by, h / 2), rnd.choice(city), world_c)
        if rnd.random() < 0.35:   # red aircraft light
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(bx, by, h + 0.6))
            al = bpy.context.active_object; al.data.materials.append(mat_emit('airlight', (1, 0.05, 0.02), 30)); link(al, world_c)
    for side in (-1, 1):
        for _ in range(16):
            by = rnd.uniform(0, STREET_END + 10); h = rnd.uniform(28, 60)
            box('tower_side', (rnd.uniform(8, 16), rnd.uniform(8, 16), h), (side * rnd.uniform(16, 45), by, h / 2), rnd.choice(city), world_c)

    def free(side, y, z0, z1):
        return not any(s == side and y0 <= y <= y1 and not (z1 < bz0 or z0 > bz1) for s, y0, y1, bz0, bz1 in blocked)

    k = 0
    # ---- vertical blade signs, three tiers, some with a neon tube border
    y = 3.2
    while y < STREET_END - 4:
        for side, tier in ((-1, 0), (1, 0), (-1, 1), (1, 1), (-1, 2), (1, 2)):
            if side < 0 and y < 3.0: continue
            if side > 0 and y < PY + 2.5: continue              # nothing between the camera and the poster
            if rnd.random() > (0.85, 0.6, 0.3)[tier]: continue
            name = rnd.choice(NAMES); colour = rnd.choice(SIGNC)
            w = rnd.choice([0.42, 0.5, 0.58, 0.66]); h = w * 0.95 * len(name) + 0.3
            zc = (rnd.uniform(3.2, 4.4), rnd.uniform(6.4, 8.6), rnd.uniform(10.0, 13.5))[tier] + h / 2 - 0.8
            if not free(side, y, zc - h / 2, zc + h / 2): continue
            xc = side * (HALF - w / 2 - 0.25)
            sign_group()
            if rnd.random() < 0.55:
                box(f'sign_{k}', (w, 0.16, h), (xc, y, zc), mat_emit(f'signlight_{k}', colour, rnd.uniform(1.4, 2.6)), world_c)
                ink = mat_pbr(f'ink_{k}', (0.01, 0.01, 0.01), 0.5) if rnd.random() < 0.7 else mat_emit(f'ink2_{k}', rnd.choice(SIGNC), 4)
                for face in (-1, 1):
                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.085, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), ink, world_c, vertical=True)
                tube_rect(xc, y - 0.1, zc, w + 0.05, h + 0.05, frnd.choice(SIGNC), 7)
            else:
                box(f'sign_{k}', (w, 0.16, h), (xc, y, zc), m_sign_body, world_c)
                for face in (-1, 1):
                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.09, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), mat_emit(f'neon_{k}', colour, rnd.uniform(7, 12)), world_c, vertical=True)
                tube_rect(xc, y - 0.1, zc, w - 0.06, h - 0.06, rnd.choice(SIGNC), 9)
            CUR[0] = 0
            box(f'bracket_{k}', (0.3, 0.05, 0.05), (side * (HALF - 0.12), y, zc + h / 2 - 0.2), m_sign_body, world_c)
            k += 1
        y += rnd.uniform(1.8, 3.4)

    # ---- stacked tenant signs: a column of small lit boxes, one per bar or clinic upstairs
    for side, ty in [(-1, 11.5), (1, 12.5), (-1, 18.0), (1, 23.5), (-1, 30.0), (1, 34.0), (-1, 41.0), (1, 47.0)]:
        n = rnd.randint(5, 9); bw = rnd.choice([0.6, 0.7]); bh = 0.42
        if not free(side, ty, 2.8, 2.8 + n * 0.46): continue
        xc = side * (HALF - bw / 2 - 0.2)
        for j in range(n):
            zc = 2.9 + j * (bh + 0.05)
            sign_group()
            tube_rect(xc, ty - 0.1, zc, bw + 0.03, bh + 0.03, frnd.choice(SIGNC), 5)
            box('tenant', (bw, 0.18, bh), (xc, ty, zc), mat_emit('tenant', rnd.choice(SIGNC + [WHITE]), rnd.uniform(1.2, 2.4)), world_c)
            label = rnd.choice(SHORT)
            for face in (-1, 1):
                text_obj('tenant_txt', label, rnd.choice(FONTLIST), bh * 0.62, (xc, ty + face * 0.095, zc),
                         (math.pi / 2, 0, 0 if face < 0 else math.pi), mat_pbr('tenant_ink', (0.01, 0.01, 0.01), 0.5), world_c)
        CUR[0] = 0
        box('tenant_pole', (0.06, 0.06, n * 0.47 + 0.4), (side * (HALF - 0.15), ty, 2.7 + n * 0.235), m_sign_body, world_c)

    m_rib = mat_pbr('lantern_rib', (0.03, 0.02, 0.015), 0.5)
    m_tassel = mat_pbr('tassel', (0.5, 0.03, 0.03), 0.8)
    def lantern(loc, col, r, char, side, strength=6):
        """A paper chochin: glowing body, bamboo ribs, black caps, a tassel and a character facing the street."""
        lx, ly, lz = loc
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
        ln = bpy.context.active_object; ln.scale = (1, 1, 1.4); ln.data.materials.append(mat_emit('lantern', col, strength)); link(ln, world_c)
        for t in (-0.8, -0.5, -0.17, 0.17, 0.5, 0.8):
            bpy.ops.mesh.primitive_torus_add(major_radius=r * math.sqrt(1 - t * t) * 1.01, minor_radius=0.005, location=(lx, ly, lz + 1.4 * r * t))
            rb = bpy.context.active_object; rb.data.materials.append(m_rib); link(rb, world_c)
        for dz in (1, -1):
            bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.6, depth=0.06, location=(lx, ly, lz + dz * 1.4 * r * 0.97))
            cp = bpy.context.active_object; cp.data.materials.append(m_sign_body); link(cp, world_c)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.14, location=(lx, ly, lz - 1.4 * r - 0.1))
        ts = bpy.context.active_object; ts.data.materials.append(m_tassel); link(ts, world_c)
        if char:
            text_obj('lantern_txt', char, 'ZenKakuGothicNew-Black.ttf', r * (0.9 if len(char) == 1 else 0.42),
                     (lx - side * r * 1.03, ly, lz), (math.pi / 2, 0, -side * math.pi / 2), m_ink2, world_c, vertical=len(char) > 1)
    m_ink2 = mat_pbr('lantern_ink', (0.02, 0.01, 0.01), 0.6)

    # ---- flat neon on the walls, lanterns and awnings over the shops
    for side, sy, shop_name in shops:
        if side > 0 and sy < PY + 1: continue
        x = side * (HALF - 0.08)
        r = rnd.random()
        if r < 0.45:          # shop fascia, lit
            col = rnd.choice(SIGNC)
            sign_group()
            tube_rect(x - side * 0.07, sy + 1.5, 2.95, 2.64, 0.6, frnd.choice(SIGNC), 6, plane_='yz')
            box('fascia', (0.12, 2.6, 0.55), (x, sy + 1.5, 2.95), mat_emit('fascia', col, rnd.uniform(2, 3.5)), world_c)
            rnd.choice(NAMES)
            text_obj('fascia_txt', shop_name, rnd.choice(FONTLIST), 0.36, (x - side * 0.07, sy + 1.5, 2.95),
                     (math.pi / 2, 0, -side * math.pi / 2), mat_pbr('fink', (0.01, 0.01, 0.01), 0.5), world_c)
            CUR[0] = 0
        elif r < 0.7:         # neon letters straight on the wall, with a tube frame
            col = rnd.choice(SIGNC); zc = rnd.uniform(3.4, 4.4)
            if free(side, sy + 1.5, zc - .4, zc + .4):
                sign_group()
                text_obj('wall_neon', rnd.choice(NAMES + ['OPEN', 'BAR', 'NEKO']), rnd.choice(FONTLIST), 0.5,
                         (x - side * 0.04, sy + 1.5, zc), (math.pi / 2, 0, -side * math.pi / 2), mat_emit('wneon', col, 10), world_c)
                tube_rect(x - side * 0.05, sy + 1.5, zc, 2.3, 0.8, rnd.choice(SIGNC), 8, plane_='yz')
                CUR[0] = 0
        if rnd.random() < 0.35:   # paper lanterns
            col = rnd.choice([(1, 0.12, 0.04), (1, 0.12, 0.04), (1, 0.85, 0.6)])
            for j in range(rnd.randint(2, 4)):
                lantern((side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.3), col, 0.2, '酒', side)
        elif rnd.random() < 0.5:  # awning
            box3('awning', (1.0, 2.8, 0.05), (side * (HALF - 0.5), sy + 1.5, 2.6), (0, side * 0.32, 0),
                 mat_pbr('awning', rnd.choice(AWNINGS), 0.7), world_c)

    # ---- vending machines (glowing fronts) along the walls
    m_vend_front = img_mat('vend_front', ROOT + '/regime/vend_front.png', 3.0)
    m_cash = img_mat('cash_sticker', ROOT + '/regime/cash_sticker.png', 0.8)
    for (side, vy, nv) in [(-1, 20.0, 2), (1, 31.0, 1), (-1, 39.0, 1)]:
        vx = side * (HALF - 0.45)
        for j in range(nv):
            box('vend', (0.75, 1.0, 1.85), (vx, vy + j * 1.05, 0.925), m_vending_body, world_c)
            plane('vendfront', 0.9, 1.3, (vx - side * 0.38, vy + j * 1.05, 1.15), (math.pi / 2, 0, -side * math.pi / 2),
                  m_vend_front, world_c).name = f'vendfront_{side}_{vy}_{j}'
            plane(f'cashsticker_{side}_{vy}_{j}', 0.12, 0.048, (vx - side * 0.385, vy + j * 1.05 + 0.3, 1.05), (math.pi / 2, 0, -side * math.pi / 2),
                  m_cash, world_c)


    # ---- a yatai food stall on the left: cart, counter, roof, noren, lanterns, steam pot, stools
    m_wood = mat_pbr('wood', (0.16, 0.08, 0.04), 0.6); m_wood2 = mat_pbr('wood_dark', (0.07, 0.035, 0.02), 0.5)
    m_noren = mat_pbr('noren', (0.35, 0.02, 0.03), 0.85); m_steel = mat_pbr('steel', (0.5, 0.5, 0.52), 0.25, 1.0)
    sx = -HALF + 1.25                                   # cart centre x; counter faces the street (+x)
    box('stall_cart', (0.95, 1.9, 0.85), (sx, STALL_Y, 0.425), m_wood, world_c)
    box('stall_counter', (0.4, 2.0, 0.06), (sx + 0.62, STALL_Y, 0.9), m_wood2, world_c)
    for wx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.08, location=(sx - 0.2, STALL_Y + wx * 0.8, 0.22), rotation=(0, math.pi / 2, 0))
        wh = bpy.context.active_object; wh.data.materials.append(m_wood2); link(wh, world_c)
    for px_ in (sx - 0.45, sx + 0.45):
        for py_ in (STALL_Y - 0.92, STALL_Y + 0.92):
            box('stall_post', (0.06, 0.06, 1.35), (px_, py_, 0.85 + 0.675), m_wood2, world_c)
    box3('stall_roof', (1.4, 2.3, 0.05), (sx + 0.05, STALL_Y, 2.25), (0, 0.18, 0), m_wood, world_c)
    for j in range(5):                                   # noren strips with one character each
        ny = STALL_Y - 0.84 + j * 0.42
        plane('noren', 0.38, 0.5, (sx + 0.66, ny, 1.92), (math.pi / 2, 0, math.pi / 2), m_noren, world_c)
        text_obj('noren_txt', 'おでん屋台'[j], 'ZenKakuGothicNew-Black.ttf', 0.26, (sx + 0.67, ny, 1.95),
                 (math.pi / 2, 0, math.pi / 2), mat_pbr('noren_ink', (0.85, 0.82, 0.75), 0.8), world_c)
    for ly_ in (STALL_Y - 1.1, STALL_Y + 1.1):
        lantern((sx + 0.6, ly_, 1.95), (1, 0.15, 0.04), 0.17, 'おでん', -1, 7)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.25, location=(sx + 0.15, STALL_Y - 0.3, 1.0))
    pot = bpy.context.active_object; pot.data.materials.append(m_steel); link(pot, world_c)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.26, depth=0.01, location=(sx + 0.15, STALL_Y - 0.3, 1.12))
    broth = bpy.context.active_object; broth.data.materials.append(mat_emit('broth', (1, 0.55, 0.2), 0.6)); link(broth, world_c)
    # steam: a soft volume column over the pot
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=1.1, location=(sx + 0.15, STALL_Y - 0.3, 1.7))
    st = bpy.context.active_object; sm = bpy.data.materials.new('steam'); sm.use_nodes = True; sn = sm.node_tree; sn.nodes.clear()
    sv = sn.nodes.new('ShaderNodeVolumePrincipled'); sv.inputs['Density'].default_value = 0.35
    snoise = sn.nodes.new('ShaderNodeTexNoise'); snoise.inputs['Scale'].default_value = 4
    smul = sn.nodes.new('ShaderNodeMath'); smul.operation = 'MULTIPLY'; smul.inputs[1].default_value = 0.6
    sn.links.new(snoise.outputs['Fac'], smul.inputs[0]); sn.links.new(smul.outputs[0], sv.inputs['Density'])
    so = sn.nodes.new('ShaderNodeOutputMaterial'); sn.links.new(sv.outputs[0], so.inputs['Volume'])
    st.data.materials.append(sm); link(st, world_c)
    bpy.ops.object.light_add(type='POINT', location=(sx + 0.3, STALL_Y, 1.9))
    l = bpy.context.active_object; l.data.energy = 60; l.data.color = (1, 0.6, 0.3); l.data.shadow_soft_size = 0.3; link(l, world_c)
    for j in range(3):                                   # stools for customers
        bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.05, location=(sx + 1.05, STALL_Y - 0.65 + j * 0.65, 0.5))
        so_ = bpy.context.active_object; so_.data.materials.append(m_wood2); link(so_, world_c)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.5, location=(sx + 1.05, STALL_Y - 0.65 + j * 0.65, 0.25))
        sl = bpy.context.active_object; sl.data.materials.append(m_steel); link(sl, world_c)

    # ---- the cats' corner: crates, a cardboard box, a dish of fish someone left out
    cx_, cy_ = CATS
    place_asset('plastic_crate_02', (cx_ - 0.5, cy_ + 0.3, 0), 0.3, c=world_c)
    place_asset('plastic_crate_01', (cx_ - 0.5, cy_ + 0.3, 0.25), 0.1, c=world_c)
    box('cardboard', (0.5, 0.42, 0.34), (cx_ - 0.55, cy_ - 0.45, 0.17), mat_pbr('cardboard', (0.36, 0.22, 0.1), 0.85), world_c)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.03, location=(cx_ + 0.15, cy_ - 0.1, 0.015))
    dish = bpy.context.active_object; dish.data.materials.append(mat_pbr('dish', (0.8, 0.8, 0.78), 0.2)); link(dish, world_c)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(cx_ + 0.15, cy_ - 0.1, 0.035))
    fish = bpy.context.active_object; fish.scale = (2.2, 0.8, 0.5); fish.data.materials.append(m_steel); link(fish, world_c)

    # ---- utility poles and dense overhead cables
    tops = []
    for i, py in enumerate([7.0, 17.0, 27.0, 37.0, 47.0, 57.0]):
        side = -1 if i % 2 == 0 else 1
        px = side * (HALF - 0.35)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=11, location=(px, py, 5.5))
        p = bpy.context.active_object; p.data.materials.append(m_pole); link(p, world_c)
        box('transformer', (0.5, 0.5, 0.8), (px, py, 7.6), m_pole, world_c)
        tops.append(Vector((px, py, 10.2)))
    def cable(a, b, sag):
        cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'
        cu.bevel_depth = 0.012; cu.bevel_resolution = 2
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        mid = (a + b) / 2; mid.z -= sag
        for pt, co in zip(sp.bezier_points, [a, mid, b]):
            pt.co = co; pt.handle_left_type = pt.handle_right_type = 'AUTO'
        o = bpy.data.objects.new('cable', cu); o.data.materials.append(m_cable); world_c.objects.link(o)
    for i in range(len(tops) - 1):
        for j in range(7):
            off = Vector((rnd.uniform(-.3, .3), 0, -j * 0.2))
            cable(tops[i] + off, tops[i + 1] + off, rnd.uniform(0.4, 1.2))
    for t in tops:
        for j in range(7):
            wall = Vector((rnd.choice([-HALF, HALF]), t.y + rnd.uniform(-5, 5), rnd.uniform(5.5, 9.5)))
            cable(t + Vector((0, 0, -j * 0.2)), wall, rnd.uniform(0.2, 0.7))
    for _ in range(14):   # cables strung straight across the street
        yy = rnd.uniform(5, 50); zz = rnd.uniform(6, 11)
        cable(Vector((-HALF, yy, zz)), Vector((HALF, yy + rnd.uniform(-1.5, 1.5), zz + rnd.uniform(-1, 1))), rnd.uniform(0.15, 0.5))

    # ---- street clutter, cameras, plants
    PICKS = {'metal_trash_can': lambda n: 'rust' not in n}
    def scatter(names_, n, wall_off=0.5, ymin=6, ymax=STREET_END - 6):
        for _ in range(n):
            side = rnd.choice([-1, 1]); a = rnd.choice(names_); yy = rnd.uniform(ymin, ymax)
            if side < 0 and (abs(yy - STALL_Y) < 1.8 or abs(yy - CATS[1]) < 1.0 or abs(yy - BENCH_Y) < 1.6): continue
            place_asset(a, (side * (HALF - wall_off), yy, 0), rnd.uniform(0, 6.28), pick=PICKS.get(a), c=world_c)
    scatter(['potted_plant_01', 'potted_plant_02', 'potted_plant_04', 'planter_pot_clay', 'planter_box_01', 'planter_box_02', 'shrub_01'], 34)
    scatter(['plastic_crate_01', 'plastic_crate_02', 'metal_trash_can', 'trashbag', 'utility_box_01', 'utility_box_02'], 16)
    for i in range(8):
        side = rnd.choice([-1, 1])
        place_asset(rnd.choice(['security_camera_01', 'security_camera_02']), (side * (HALF - 0.2), rnd.uniform(6, 40), rnd.uniform(3.2, 4.2)),
                    -side * math.pi / 2, c=world_c)
    place_asset('water_manhole_cover', (-0.4, 8.5, 0.005), 0.4, c=world_c)
    # bus stop on the left, for the sleeper
    place_asset('modular_street_seating', (-HALF + 0.55, BENCH_Y, 0), -math.pi / 2, pick=lambda n: not n.startswith('connector'), c=world_c)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=2.6, location=(-HALF + 0.4, BENCH_Y + 1.9, 1.3))
    sp = bpy.context.active_object; sp.data.materials.append(m_pole); link(sp, world_c)
    box('busstop_sign', (0.05, 0.42, 0.55), (-HALF + 0.4, BENCH_Y + 1.9, 2.45), mat_emit('busstop', (0.9, 0.95, 1), 4), world_c)

    for (side, ly) in [(-1, 12.0), (1, 22.0), (-1, 32.0), (1, 42.0), (-1, 52.0)]:
        bpy.ops.object.light_add(type='POINT', location=(side * (HALF - 0.9), ly, 4.6))
        l = bpy.context.active_object; l.data.energy = 160; l.data.color = (1.0, 0.8, 0.6); l.data.shadow_soft_size = 0.15
        link(l, world_c)

    for (lx, ly, lz, col, e) in [(-HALF + 0.6, 2.5, 3.6, (1.0, 0.55, 0.3), 120), (-HALF + 0.6, 6.5, 3.2, (0.3, 0.7, 1.0), 90),
                                 (HALF - 0.6, 7.5, 3.4, (1.0, 0.3, 0.6), 90)]:
        bpy.ops.object.light_add(type='POINT', location=(lx, ly, lz))
        l = bpy.context.active_object; l.data.energy = e; l.data.color = col; l.data.shadow_soft_size = 0.4; link(l, world_c)


    # ---- the regime: telescreens, a curfew banner, notices, cameras everywhere, a patrol drone
    grnd = random.Random(23)
    REG = ROOT + "/regime"
    def screen(name, img, w, h, loc, rot, strength, lit=True):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
        out = nt_.nodes.new('ShaderNodeOutputMaterial'); tx = nt_.nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(f"{REG}/{img}")
        if lit:
            em = nt_.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
            nt_.links.new(tx.outputs['Color'], em.inputs['Color']); nt_.links.new(em.outputs[0], out.inputs[0])
        else:
            bs = nt_.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.9
            nt_.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt_.links.new(bs.outputs[0], out.inputs[0])
        return plane(name, w, h, loc, rot, m, world_c)

    FACE_CAM = (math.pi / 2, 0, 0)            # faces down the street, towards the camera
    FACE_RIGHT = (math.pi / 2, 0, math.pi / 2)  # on the left wall, facing into the street

    # the big screen on the building at the end of the street
    box('tele_big_frame', (16.6, 0.5, 9.4), (0, STREET_END + 0.2, 22), m_frame, world_c)
    screen('tele_big', 'screen_eye.png', 16.0, 9.0, (0, STREET_END - 0.08, 22), FACE_CAM, 6.0)
    # a tall screen high on the left wall
    # a tall screen jutting from the left tower, turned towards the street
    tq = (math.pi / 2, 0, math.pi / 4)
    box3('tele_tall_frame', (4.1, 0.3, 9.3), (-HALF + 1.6, 22.2, 12.6), (0, 0, math.pi / 4), m_frame, world_c)
    screen('tele_tall', 'screen_quiet.png', 3.86, 9.0, (-HALF + 1.6 + 0.12, 22.2 - 0.12, 12.6), tq, 5.0)
    for dz in (-3.5, 0, 3.5):
        box('tele_tall_arm', (1.8, 0.12, 0.12), (-HALF + 0.6, 23.0, 12.6 + dz), m_frame, world_c)
    # the curfew banner strung across the street on a gantry
    # a skybridge for the Bureau's people, its curfew screen hung under it
    box('skybridge', (STREET_W + 3, 3.2, 3.4), (0, 26.6, 15.4), mat_pbr('skybridge', (0.06, 0.065, 0.075), 0.25, 0.6), world_c)
    plane('skybridge_glass', STREET_W + 2.8, 1.4, (0, 24.98, 15.8), FACE_CAM, mat_emit('skybridge_glass', (0.85, 0.92, 1), 2.5), world_c)
    # the curfew banner on its own gantry, in front of the tall screen so both can be read
    BY_, BZ_ = 19.6, 11.4
    box('banner_frame', (6.2, 0.2, 1.2), (0, BY_ + 0.12, BZ_), m_frame, world_c)
    screen('banner', 'screen_curfew.png', 6.0, 1.08, (0, BY_, BZ_), FACE_CAM, 4.5)
    box('banner_gantry', (STREET_W, 0.12, 0.12), (0, BY_ + 0.12, BZ_ + 1.4), m_frame, world_c)
    for dx in (-2.4, 2.4):
        box('banner_hanger', (0.05, 0.05, 0.8), (dx, BY_ + 0.12, BZ_ + 0.95), m_frame, world_c)

    # paper notices pasted on the left wall, near the camera
    for j, (ny, nz, tilt) in enumerate([(4.2, 1.55, 0.04), (4.95, 1.7, -0.05), (5.6, 1.5, 0.02)]):
        o = screen(f'notice_{j}', 'notice.png', 0.52, 0.74, (-HALF + 0.03, ny, nz), FACE_RIGHT, 0, lit=False)
        o.rotation_euler = (math.pi / 2 + tilt, 0, math.pi / 2)

    # cameras: on every pole and all along both walls, each with a small red light
    m_led = mat_emit('cam_led', (1, 0.02, 0.02), 40)
    cam_spots = [(t.x, t.y, t.z - 2.0) for t in tops] + [
        (side * (HALF - 0.2), grnd.uniform(3, 50), grnd.uniform(3.0, 5.5)) for side in (-1, 1) for _ in range(9)]
    for (cx_, cy_, cz_) in cam_spots:
        side = -1 if cx_ < 0 else 1
        place_asset(grnd.choice(['security_camera_01', 'security_camera_02']), (cx_ - side * 0.05, cy_, cz_),
                    -side * math.pi / 2 + grnd.uniform(-0.4, 0.4), c=world_c)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(cx_ - side * 0.32, cy_ - 0.05, cz_ + 0.1))
        led = bpy.context.active_object; led.data.materials.append(m_led); link(led, world_c)

    # a patrol drone hovering over the street, searchlight down through the haze
    dx_, dy_, dz_ = -0.5, 15.0, 6.2
    m_drone = mat_pbr('drone', (0.02, 0.02, 0.025), 0.3, 0.7)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(dx_, dy_, dz_))
    body = bpy.context.active_object; body.name = 'patrol_body'; body.scale = (1.3, 1.0, 0.45); body.data.materials.append(m_drone); link(body, world_c)
    for ax, ay in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        box('patrol_arm', (0.55, 0.05, 0.04), (dx_ + ax * 0.32, dy_ + ay * 0.28, dz_ + 0.05), m_drone, world_c).rotation_euler = (0, 0, ax * ay * 0.7)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=0.01, location=(dx_ + ax * 0.55, dy_ + ay * 0.48, dz_ + 0.12))
        rotor = bpy.context.active_object; rotor.name = 'patrol_rotor'; rotor.data.materials.append(mat_pbr('rotor', (0.05, 0.05, 0.05), 0.5)); link(rotor, world_c)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(dx_, dy_ - 0.38, dz_))
    eye_ = bpy.context.active_object; eye_.name = 'patrol_eye'; eye_.data.materials.append(mat_emit('drone_eye', (1, 0.05, 0.03), 60)); link(eye_, world_c)
    for o_ in bpy.data.objects:                  # the drone itself hovers on the page (render_hover.py); its searchlight stays in the plate
        if o_.name.startswith('patrol_'): o_.hide_render = True
    bpy.ops.object.light_add(type='SPOT', location=(dx_, dy_, dz_ - 0.2))
    sl = bpy.context.active_object; sl.data.energy = 900; sl.data.color = (0.75, 0.85, 1.0)
    sl.data.spot_size = 0.42; sl.data.spot_blend = 0.4; sl.data.shadow_soft_size = 0.05
    sl.rotation_euler = (0.25, 0, 0); link(sl, world_c)

    # ---- the magnifying glass: leaning on a ledge on the left, where you only see it if you look
    def magnifier():
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        m_brass = mat_pbr('brass', (0.85, 0.6, 0.28), 0.22, 1.0)
        m_wood = mat_pbr('handle_wood', (0.07, 0.025, 0.012), 0.35)
        m_lens = bpy.data.materials.new('lens'); m_lens.use_nodes = True
        bs = m_lens.node_tree.nodes['Principled BSDF']
        bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.02
        bs.inputs['IOR'].default_value = 1.5
        blockers = {}
        def try_spot(loc, rot, string_top=None):
            nonlocal dg
            root = bpy.data.objects.new('magnifier', None); world_c.objects.link(root)
            parts = []
            bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.012, location=(0, 0, 0.27), rotation=(math.pi / 2, 0, 0))
            parts.append((bpy.context.active_object, m_brass))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.104, depth=0.008, location=(0, 0, 0.27), rotation=(math.pi / 2, 0, 0))
            parts.append((bpy.context.active_object, m_lens))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.04, location=(0, 0, 0.155))
            parts.append((bpy.context.active_object, m_brass))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.017, depth=0.15, location=(0, 0, 0.075))
            parts.append((bpy.context.active_object, m_wood))
            for o, m in parts:
                o.name = 'magnifier_part'; o.data.materials.append(m); link(o, world_c); o.parent = root
            root.location = loc; root.rotation_euler = rot
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            centre = root.matrix_world @ Vector((0, 0, 0.27))
            d = centre - cam_pos
            ok3, at, _, _, ob, _ = scene.ray_cast(dg, cam_pos, d.normalized(), distance=d.length + 0.5)
            if ok3 and ob.name.startswith('magnifier'):
                if string_top is not None:          # tied to whatever it hangs from
                    hz = root.matrix_world.translation
                    bpy.ops.mesh.primitive_cylinder_add(radius=0.003, depth=string_top - hz.z, location=(hz.x, hz.y, (string_top + hz.z) / 2))
                    st = bpy.context.active_object; st.name = 'magnifier_string'; st.data.materials.append(mat_pbr('string', (0.6, 0.55, 0.45), 0.9))
                    link(st, world_c)
                bpy.ops.object.light_add(type='POINT', location=centre + Vector((0.5, -0.5, 0.2)))
                gl = bpy.context.active_object; gl.data.energy = 6; gl.data.color = (1, 0.85, 0.6)
                gl.data.shadow_soft_size = 0.02; link(gl, world_c)
                print("MAGNIFIER at", tuple(round(v, 2) for v in root.location))
                return root
            if ok3: blockers[ob.name.split('.')[0]] = blockers.get(ob.name.split('.')[0], 0) + 1
            for o, _ in parts: bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.objects.remove(root, do_unlink=True)
            return None
        # first choice: hanging upside down on a string from the front of the oden stall's roof, among the lanterns
        for dy in (0.75, 0.45, -0.45, 0.0):
            r = try_spot((sx + 0.66, STALL_Y + dy, 2.18), (math.pi, 0, 0.9), string_top=2.3)
            if r: return r
        for y in (9.0, 10.5, 8.0, 12.0, 7.0, 13.5, 15.0, 17.0, 18.5, 21.0, 22.5, 6.0, 11.0, 14.0, 16.0, 19.5):
            for fl in (1, 2, 3, 4):
                z0 = fl * 3.0
                top = None
                for dx in (0.05, 0.09, 0.14, 0.2, 0.3):
                    ok2, t_, *_ = scene.ray_cast(dg, Vector((-HALF + dx, y, z0 + 0.45)), Vector((0, 0, -1)), distance=1.3)
                    if ok2 and z0 - 0.7 < t_.z < z0 + 0.3 and (top is None or t_.z > top.z): top = t_
                if top is None: continue
                r = try_spot((top.x, y, top.z), (0, -0.22, -0.55))   # leans back on the wall, turned towards the street
                if r: return r
        print("MAGNIFIER: no visible spot; blocked by", sorted(blockers.items(), key=lambda kv: -kv[1])[:8])
        return None
    cam_pos = Vector(CAM)
    MAG[0] = magnifier()

    m_arm = mat_pbr('arm_steel', (0.32, 0.33, 0.35), 0.35, 1.0)
    def billboard_lamps(cx, cy, cz, w, h, c, energy=22):
        """Two gooseneck lamps over a light box, lighting its face like a real billboard."""
        for lx in (cx - w / 4, cx + w / 4):
            top = cz + h / 2
            box3('lamp_arm', (0.03, 0.55, 0.03), (lx, cy - 0.22, top + 0.16), (0.55, 0, 0), m_arm, c)
            box3('lamp_head', (0.24, 0.13, 0.08), (lx, cy - 0.5, top + 0.3), (0.7, 0, 0), m_arm, c)
            plane('lamp_lens', 0.2, 0.08, (lx, cy - 0.47, top + 0.255), (math.pi + 0.7, 0, 0), mat_emit('lamp_lens', (1, .93, .82), 30), c)
            bpy.ops.object.light_add(type='SPOT', location=(lx, cy - 0.47, top + 0.24))
            sl_ = bpy.context.active_object
            sl_.rotation_euler = (Vector((lx, cy - 0.05, cz)) - Vector((lx, cy - 0.47, top + 0.24))).to_track_quat('-Z', 'Y').to_euler()
            sl_.data.energy = energy; sl_.data.color = (1, 0.92, 0.8); sl_.data.spot_size = 1.3; sl_.data.spot_blend = 0.5
            sl_.data.shadow_soft_size = 0.03; link(sl_, c)

    # ---- the poster: a white light box hanging off the right-hand building on a bracket
    box('poster_frame', (PW + 0.1, 0.08, PH + 0.1), (PX, PY, PZ), m_frame, board_c)
    plane('poster_face', PW, PH, (PX, PY - 0.045, PZ), (math.pi / 2, 0, 0), m_board, board_c)
    arm_z = PZ + PH / 2 + 0.75
    x0 = PX - PW / 2 + 0.12
    box('poster_arm', (HALF - x0 + 0.05, 0.07, 0.07), ((HALF + x0) / 2, PY, arm_z), m_frame, board_c)
    box('poster_plate', (0.04, 0.35, 1.2), (HALF - 0.02, PY, arm_z - 0.45), m_frame, board_c)
    bl = math.hypot(HALF - (PX + 0.3), 0.9); ang = math.atan2(0.9, HALF - (PX + 0.3))
    box3('poster_brace', (bl, 0.05, 0.05), ((HALF + PX + 0.3) / 2, PY, arm_z - 0.45), (0, ang, 0), m_frame, board_c)
    for rx in (PX - PW / 2 + 0.2, PX + PW / 2 - 0.2):
        box('poster_rod', (0.025, 0.025, 0.75), (rx, PY, PZ + PH / 2 + 0.375), m_frame, board_c)
    billboard_lamps(PX, PY, PZ, PW, PH, board_c)
    box('conduit', (HALF - PX + 0.1, 0.035, 0.035), ((HALF + PX) / 2, PY + 0.07, PZ + PH / 2 + 0.06), m_arm, board_c)
    box('junction', (0.16, 0.08, 0.2), (PX + PW / 2 - 0.1, PY + 0.06, PZ + PH / 2 + 0.16), m_arm, board_c)
    box('ad_plate', (0.62, 0.02, 0.1), (PX + PW / 2 - 0.36, PY - 0.06, PZ - PH / 2 - 0.12), m_arm, board_c)
    text_obj('ad_plate_txt', '安寧広告 207', 'ZenKakuGothicNew-Black.ttf', 0.06, (PX + PW / 2 - 0.36, PY - 0.072, PZ - PH / 2 - 0.12),
             (math.pi / 2, 0, 0), mat_pbr('plate_ink', (0.9, 0.9, 0.9), 0.5), board_c)

    # ---- the approved companies' billboards: the same kind of light box as ours, some hung off walls, one big one
    def billboard(name, img, cx, cy, cz, w, h, wall_side, strength=2.2):
        box(f'{name}_frame', (w + 0.1, 0.08, h + 0.1), (cx, cy, cz), m_frame, world_c)
        plane(name, w, h, (cx, cy - 0.045, cz), (math.pi / 2, 0, 0), img_mat(name, ROOT + '/regime/' + img, strength), world_c)
        az = cz + h / 2 + 0.35
        xw = wall_side * HALF; xn = cx - wall_side * (w / 2 - 0.12)
        box(f'{name}_arm', (abs(xw - xn) + 0.05, 0.07, 0.07), ((xw + xn) / 2, cy, az), m_arm, world_c)
        box(f'{name}_wallplate', (0.04, 0.35, 0.9), (xw - wall_side * 0.02, cy, az - 0.3), m_arm, world_c)
        for rx in (cx - w / 2 + 0.15, cx + w / 2 - 0.15):
            box(f'{name}_rod', (0.025, 0.025, 0.35), (rx, cy, cz + h / 2 + 0.175), m_frame, world_c)
        billboard_lamps(cx, cy, cz, w, h, world_c, 12 * w)
    billboard('ad_annei', 'ad_annei.png', -HALF + 0.85, 16.0, 4.6, 1.0, 1.36, -1)
    # the main ones hang where the camera can read them (left of the cat's board, clear of the tall screen)
    billboard('ad_hikari', 'ad_hikari.png', -HALF + 0.7, 12.0, 7.6, 0.9, 2.4, -1)
    billboard('ad_wako', 'ad_wako.png', -HALF + 1.75, 27.0, 5.8, 3.0, 1.5, -1, 1.8)
    billboard('ad_kofuku', 'ad_kofuku.png', -HALF + 0.8, 24.0, 3.6, 1.0, 1.36, -1)
    billboard('ad_midori', 'ad_midori.png', -HALF + 1.9, 42.0, 10.7, 3.4, 1.7, -1, 1.8)

    # ---- the city keeps going past what we can see, in three bands:
    # the corporate tier (5-14 m) repeats deeper down the street, each company twice at most, alternating sides;
    for name, img, side, y_, z_, w_, h_ in [('ad_hikari_2', 'ad_hikari.png', -1, 47.5, 10.5, 1.2, 3.2),
                                            ('ad_wako_2', 'ad_wako.png', 1, 51.0, 12.5, 3.6, 1.8),
                                            ('ad_annei_2', 'ad_annei.png', -1, 55.0, 7.4, 1.3, 1.77),
                                            ('ad_kofuku_2', 'ad_kofuku.png', 1, 57.0, 9.0, 1.3, 1.77)]:
        billboard(name, img, side * (HALF - 0.4 - w_ / 2), y_, z_, w_, h_, side)
        EXTRA_LABELS.append((name, name.rsplit('_', 1)[0]))
    # the corporate band on the end tower, either side of the Bureau's eye
    for name, img, x_, w_, h_ in [('ad_midori_end', 'ad_midori.png', -9.5, 6.0, 3.0), ('ad_gaisen_end', 'ad_gaisen.png', 9.5, 2.6, 3.5)]:
        box(f'{name}_frame', (w_ + 0.3, 0.4, h_ + 0.3), (x_, STREET_END - 0.4, 14.5), m_frame, world_c)
        plane(name, w_, h_, (x_, STREET_END - 0.62, 14.5), (math.pi / 2, 0, 0), img_mat(name, ROOT + '/regime/' + img, 3.0), world_c)
        EXTRA_LABELS.append((name, name.rsplit('_', 1)[0]))
    # and the Bureau's band above everything: its screens repeat high on the deep towers and the end tower, steady, all the same
    m_gov_edge = mat_emit('gov_edge', (0.9, 0.95, 1), 8)
    for name, img, x_, y_, z_, w_, h_, rz in [('gov_tall_r', 'screen_quiet.png', HALF - 0.7, 44.0, 22.0, 4.3, 10.0, -math.pi / 4),
                                              ('gov_tall_l', 'screen_quiet.png', -HALF + 0.7, 53.0, 27.0, 4.3, 10.0, math.pi / 4),
                                              ('gov_eye_r', 'screen_eye.png', HALF - 1.5, 56.0, 33.5, 9.0, 5.06, -math.pi / 6),
                                              ('gov_curfew_end', 'screen_curfew.png', 0.0, STREET_END - 0.1, 31.5, 18.0, 3.24, 0.0)]:
        rot_ = (math.pi / 2, 0, rz)
        box3(f'{name}_frame', (w_ + 0.4, 0.35, h_ + 0.4), (x_, y_ + 0.25, z_), (0, 0, rz), m_frame, world_c)
        screen(name, img, w_, h_, (x_, y_, z_), rot_, 5.5)
        box3(f'{name}_edge', (w_ + 0.5, 0.36, 0.06), (x_, y_ + 0.25, z_ + h_ / 2 + 0.25), (0, 0, rz), m_gov_edge, world_c)
        EXTRA_LABELS.append((name, {'screen_quiet.png': 'tele_tall', 'screen_eye.png': 'tele_big', 'screen_curfew.png': 'banner'}[img]))
    billboard('ad_gaisen', 'ad_gaisen.png', HALF - 0.8, 30.5, 4.7, 1.0, 1.36, 1)
    plane('ad_tonari', 0.45, 0.75, (-HALF + 0.28, BENCH_Y + 1.2, 1.5), (math.pi / 2, 0, math.pi / 2 - 0.9), img_mat('ad_tonari', ROOT + '/regime/ad_tonari.png'), world_c)

    # ---- 止まれ painted on the road, and a stop line
    m_paint = mat_pbr('road_paint', (0.78, 0.78, 0.74), 0.45)
    text_obj('road_txt', '止まれ', 'ZenKakuGothicNew-Black.ttf', 0.95, (0.9, 11.0, 0.004), (0, 0, 0), m_paint, world_c, extrude=0.002)
    box('stop_line', (2.6, 0.3, 0.006), (1.1, 12.2, 0.003), m_paint, world_c)

    # ---- a sodium street lamp: an orange pool down the street
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=5.6, location=(HALF - 0.25, 24.0, 2.8))
    lp = bpy.context.active_object; lp.data.materials.append(m_arm); link(lp, world_c)
    box('lamp_reach', (1.1, 0.06, 0.06), (HALF - 0.8, 24.0, 5.6), m_arm, world_c)
    box('sodium_head', (0.5, 0.22, 0.1), (HALF - 1.3, 24.0, 5.55), m_arm, world_c)
    plane('sodium_lens', 0.42, 0.16, (HALF - 1.3, 24.0, 5.49), (math.pi, 0, 0), mat_emit('sodium', (1, 0.55, 0.15), 40), world_c)
    bpy.ops.object.light_add(type='SPOT', location=(HALF - 1.3, 24.0, 5.45))
    sp = bpy.context.active_object; sp.data.energy = 900; sp.data.color = (1, 0.55, 0.18); sp.data.spot_size = 1.9; sp.data.spot_blend = 0.6
    link(sp, world_c)

    # ---- rain haze, so the neon blooms in the air
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, STREET_END / 2, 22))
    hz = bpy.context.active_object; hz.name = 'haze'; hz.scale = (STREET_W + 2, STREET_END + 10, 44)
    hm = bpy.data.materials.new('haze'); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear()
    vo = hn.nodes.new('ShaderNodeVolumePrincipled'); vo.inputs['Density'].default_value = 0.016
    vo.inputs['Color'].default_value = (0.75, 0.8, 0.95, 1)
    for (wx, wy, wz, e, col) in [(2.2, 14, 26, 5500, (1, 0.12, 0.6)), (-2.2, 38, 30, 12000, (0, 0.75, 1)), (0, 56, 34, 9000, (0.9, 0.95, 1))]:
        bpy.ops.object.light_add(type='AREA', location=(wx, wy, wz))
        wl = bpy.context.active_object; wl.data.energy = e; wl.data.size = 5; wl.data.color = col
        wl.rotation_euler = (Vector((wx * -0.3, wy - 6, 0)) - wl.location).to_track_quat('-Z', 'Y').to_euler(); link(wl, world_c)
    ho = hn.nodes.new('ShaderNodeOutputMaterial'); hn.links.new(vo.outputs[0], ho.inputs['Volume'])
    hz.data.materials.append(hm); link(hz, world_c)

    # ---- world: dim city glow, reflections from a night HDRI
    world = bpy.data.worlds.new('night'); scene.world = world
    world.use_nodes = True
    wn = world.node_tree; env = wn.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(glob.glob(f"{PHV}/hdri/shanghai_bund*.hdr")[0])
    wn.links.new(env.outputs['Color'], wn.nodes['Background'].inputs['Color'])
    wn.nodes['Background'].inputs['Strength'].default_value = 0.05

    # ---- camera: a person in the street, looking down it; the poster close on the right
    cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam
    cam_d.lens = 24; cam_d.sensor_width = 36
    cam.location = CAM
    look = Vector((-0.04, 1.0, math.tan(math.radians(11))))
    cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = (Vector((PX, PY, PZ)) - Vector(CAM)).length
    cam_d.dof.aperture_fstop = 4.0

    # ---- render settings
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev_type in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type == dev_type)
                break
        except Exception:
            pass
    scene.cycles.device = 'GPU'
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1200

    dnd = random.Random(41)
    # ---- the Bureau's notice board on the left: WANTED, and the scraps of cat posters it tore down
    bx, by = -HALF + 0.75, 6.2
    box3('board_frame', (1.9, 0.06, 1.05), (bx, by, 1.55), (0, 0, 0.6), m_sign_body, world_c)
    for lx_ in (-0.8, 0.8):
        box3('board_leg', (0.05, 0.05, 1.05), (bx + lx_ * math.cos(0.6), by + lx_ * math.sin(0.6), 0.52), (0, 0, 0.6), m_sign_body, world_c)
    nrm = Vector((math.sin(0.6), -math.cos(0.6), 0)) * 0.04
    along = Vector((math.cos(0.6), math.sin(0.6), 0))
    plane('wanted', 1.05, 0.7, Vector((bx, by, 1.6)) + nrm - along * 0.35, (math.pi / 2, 0, 0.6), img_mat('wanted', ROOT + '/regime/wanted.png'), world_c)
    for k in range(3):
        pos = Vector((bx, by, 1.45 + dnd.uniform(-0.15, 0.2))) + nrm * (1.2 + k * 0.1) + along * (0.35 + k * 0.2)
        o_ = plane(f'torn_{k}', 0.3, 0.41, pos, (math.pi / 2, dnd.uniform(-0.15, 0.15), 0.6), img_alpha(f'torn_{k}', ROOT + f'/regime/torn_{k}.png'), world_c)
    bpy.ops.object.light_add(type='SPOT', location=(bx + 0.4, by - 0.9, 2.6))
    bl_ = bpy.context.active_object; bl_.data.energy = 30; bl_.data.color = (0.8, 0.9, 1); bl_.data.spot_size = 1.2
    bl_.rotation_euler = (Vector((bx, by, 1.5)) - bl_.location).to_track_quat('-Z', 'Y').to_euler(); link(bl_, world_c)

    # ---- a checkpoint across the street: booth, barrier, a red light that never stops
    cy_ = 44.0
    box('booth', (1.2, 1.3, 2.4), (HALF - 0.75, cy_, 1.2), mat_pbr('booth', (0.16, 0.17, 0.19), 0.5, 0.3), world_c)
    plane('booth_window', 0.9, 0.8, (HALF - 0.75, cy_ - 0.66, 1.5), (math.pi / 2, 0, 0), mat_emit('booth_window', (0.8, 0.9, 1.0), 3), world_c)
    plane('checkpoint', 1.5, 0.5, (HALF - 0.75, cy_ - 0.67, 2.75), (math.pi / 2, 0, 0), img_mat('checkpoint', ROOT + '/regime/checkpoint.png', 2.5), world_c)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(HALF - 0.75, cy_, 2.55))
    rl = bpy.context.active_object; rl.data.materials.append(mat_emit('beacon', (1, 0.04, 0.02), 50)); link(rl, world_c)
    bpy.ops.object.light_add(type='POINT', location=(HALF - 0.75, cy_ - 0.3, 2.6))
    pl_ = bpy.context.active_object; pl_.data.energy = 250; pl_.data.color = (1, 0.05, 0.03); link(pl_, world_c)
    m_red = mat_pbr('barrier_red', (0.6, 0.02, 0.02), 0.4); m_wht = mat_pbr('barrier_white', (0.85, 0.85, 0.85), 0.4)
    x0 = HALF - 1.4
    for k in range(9):
        box('barrier', (0.4, 0.08, 0.08), (x0 - 0.2 - k * 0.4, cy_ - 0.2, 1.0), m_red if k % 2 else m_wht, world_c)
    box('barrier_post', (0.15, 0.15, 1.1), (x0 + 0.05, cy_ - 0.2, 0.55), m_sign_body, world_c)

    # ---- rubbish against the walls
    for _ in range(14):
        side = dnd.choice((-1, 1)); yy = dnd.uniform(5, 50)
        if side < 0 and (abs(yy - STALL_Y) < 1.8 or abs(yy - BENCH_Y) < 1.6 or abs(yy - CATS[1]) < 1.0): continue
        if side > 0 and abs(yy - cy_) < 1.5: continue
        place_asset('trashbag', (side * (HALF - 0.35), yy, 0), dnd.uniform(0, 6.28), c=world_c)

    box('drain', (0.3, 0.6, 0.02), (HALF - 0.45, 9.5, 0.006), mat_pbr('drain', (0.03, 0.03, 0.03), 0.4, 0.9), world_c)
    for k in range(6):
        box('drain_slot', (0.22, 0.03, 0.021), (HALF - 0.45, 9.25 + k * 0.1, 0.007), mat_pbr('drain_hole', (0, 0, 0), 1), world_c)
    plane('drain_scrap', 0.16, 0.22, (HALF - 0.42, 9.35, 0.02), (0, 0, 0.5), img_alpha('drain_scrap', ROOT + '/regime/torn_2.png'), world_c)
    for k in range(9):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.035, location=(HALF - 0.45 + dnd.uniform(-0.25, 0.2), 9.5 + dnd.uniform(-0.5, 0.5), 0.008),
                                            rotation=(math.pi / 2, 0, dnd.uniform(0, 6.28)))
        cb = bpy.context.active_object; cb.data.materials.append(mat_pbr('butt', (0.7, 0.6, 0.45), 0.8)); link(cb, world_c)

    import importlib.util
    spec = importlib.util.spec_from_file_location('people', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'people.py'))
    people = importlib.util.module_from_spec(spec); spec.loader.exec_module(people)
    people.add_people(world_c, sx, STALL_Y, (-HALF + 0.55, BENCH_Y), HALF)

    decay(dnd)
    return scene, cam


MAG = [None]

EN = {
    '喫茶ねこ': 'Café Cat', 'ラーメン': 'Ramen', '居酒屋': 'Izakaya (pub)', 'カラオケ': 'Karaoke', '焼鳥': 'Yakitori (grilled chicken)',
    '薬': 'Pharmacy', '24時間': 'Open 24 hours', '古着': 'Used clothes', '寿司': 'Sushi', '夜猫': 'Night Cat',
    '占い': 'Fortune telling', 'ゲーム': 'Games', '書店': 'Bookshop', '銭湯': 'Public bath', '餃子': 'Dumplings',
    '中華': 'Chinese food', '酒場': 'Tavern', '珈琲': 'Coffee', '電器': 'Electronics', '理容': 'Barber', 'バー': 'Bar',
    'スナック': 'Snack bar', '麻雀': 'Mahjong', '質': 'Pawnshop', '整体': 'Bone-setter', '花屋': 'Florist',
    '弁当': 'Bento (boxed lunch)', 'たこ焼': 'Takoyaki (octopus balls)', 'ネコ舎': 'The Cat House', '写真': 'Photo studio',
    '鍼灸': 'Acupuncture', '洋食': 'Western food', '定食': 'Set meals', '立飲み': 'Standing bar', 'うどん': 'Udon noodles',
    'そば': 'Soba noodles', 'おでん屋台': 'Oden stall (simmered hot pot)', 'NEKO': 'Cat', '止まれ': 'Stop', 'おでん': 'Oden', '酒': 'Sake', '安寧広告 207': 'Annei Advertising · ad space 207',
}
REGIME = {
    'tele_big': ('見守っています。', 'We are watching over you.\nBureau of Civic Safety\nViolations reported today: 1,204. Reporting is mandatory. Curfew from 23:00.'),
    'tele_tall': ('静かな街は安全な街', 'A quiet street is a safe street.'),
    'banner': ('市民番号を常に携帯せよ', 'Carry your citizen number at all times.\nCurfew 23:00 to 05:00. No more than three may gather.'),
    'ad_annei': ('あなたの家は、あなたを聞いています。', 'Your home is listening to you.\nAnnei Electric'),
    'ad_hikari': ('正しい朝。', 'A correct morning.\nHikari Dairy · milk'),
    'ad_wako': ('すべての通話を、聞いています。', 'Every call is heard.\nWako Telecom\nFor your safety, every word is kept.'),
    'ad_gaisen': ('勝利の味', 'The taste of victory.\nGaisen shochu'),
    'ad_tonari': ('となりの人を、見守ろう。', 'Keep an eye on your neighbour.\nTonari, the neighbourhood app · Report'),
    'notice_0': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\nBeware of cat drawings.'),
    'notice_1': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\nBeware of cat drawings.'),
    'notice_2': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\nBeware of cat drawings.'),
}

def screen_rect(scene, cam, objs, dg):
    """Rect [x,y,w,h] in % of frame of the objects' bounding boxes, or None if off screen or hidden."""
    from bpy_extras.object_utils import world_to_camera_view
    pts, centres = [], []
    for o in objs:
        e = o.evaluated_get(dg)
        corners = [e.matrix_world @ Vector(c) for c in e.bound_box]
        vs = [world_to_camera_view(scene, cam, c) for c in corners]
        if any(v.z <= 0 for v in vs): return None
        pts += vs
        centres.append(sum(corners, Vector()) / 8)
    x0 = max(0, min(v.x for v in pts)); x1 = min(1, max(v.x for v in pts))
    y0 = max(0, min(v.y for v in pts)); y1 = min(1, max(v.y for v in pts))
    if x1 - x0 < 0.004 or y1 - y0 < 0.004: return None
    # seen if a ray from the camera reaches (near enough) the middle of most of the pieces
    seen = 0
    for c in centres:
        d = c - cam.location
        ok, at, *_ = scene.ray_cast(dg, cam.location, d.normalized(), distance=d.length + 1)
        if not ok or (at - cam.location).length >= d.length - 0.06: seen += 1
    if seen * 2 < len(centres): return None
    return [round(x0 * 100, 3), round((1 - y1) * 100, 3), round((x1 - x0) * 100, 3), round((y1 - y0) * 100, 3)]

def export_labels(scene, cam):
    import re
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for o, body in TEXTS:
        txt = 'おでん屋台' if o.name.startswith('noren_txt') else body
        if txt not in EN: continue
        key = 'noren' if txt == 'おでん屋台' else o.name
        groups.setdefault(key, (txt, []))[1].append(o)
    labels = []
    for key, (txt, objs) in groups.items():
        r = screen_rect(scene, cam, objs, dg)
        if r: labels.append({'jp': txt, 'en': EN[txt], 'rect': r})
    REGIME['wanted'] = ('指名手配 見かけたら、すぐ通報。', 'WANTED. If you see them, report them at once.\nUnauthorised gathering · ¥300,000\nIllegal communication · ¥500,000\nThe one who draws the cats · ¥1,000,000')
    REGIME['checkpoint'] = ('検問中 市民番号を提示せよ', 'CHECKPOINT. Show your citizen number.')
    for k in range(3):
        REGIME[f'torn_{k}'] = ('Whis…', 'What is left of a cat poster the Bureau tore down.')
    for name in FORTUNE:
        REGIME[name] = ('営業停止', 'BUSINESS SUSPENDED\nClosed for unauthorised prediction of the future and incitement of anxiety.')
    REGIME['pawn_card'] = ('旧型端末 通信不可 ¥500', 'Old handsets · no network · ¥500')
    REGIME['drain_scrap'] = ('…', 'A scrap of a cat poster, half way down the drain.')
    REGIME['ad_kofuku'] = ('穏やかな眠りは、市民の務め。幸福製薬', 'Peaceful sleep is a citizen\'s duty. Sleep tablets, calming tonic. Kōfuku Pharma.')
    REGIME['ad_midori'] = ('目的地は、すでに決まっています。ミドリ交通', 'Your destination has already been decided. Midori Transit commuter pods.')
    for name, src in EXTRA_LABELS:
        if src in REGIME: REGIME[name] = REGIME[src]
    for o in bpy.data.objects:
        if o.name.startswith('cashsticker_'):
            REGIME[o.name] = ('現金使用は記録されます', 'Cash use is recorded.')
    for name in CLOSED:
        REGIME[name] = ('営業停止', 'BUSINESS SUSPENDED\nClosed by order of the Bureau of Civic Safety, for an unauthorised gathering.')
    for o in bpy.data.objects:
        if o.name.startswith('vendfront_'):
            REGIME[o.name] = ('ヒカリ ¥120', 'Hikari drinks · ¥120')
    for name, (jp, en) in REGIME.items():
        o = bpy.data.objects.get(name)
        r = o and screen_rect(scene, cam, [o], dg)
        if r: labels.append({'jp': jp, 'en': en, 'rect': r})
    glass = None
    if MAG[0]:
        glass = screen_rect(scene, cam, [c for c in MAG[0].children], dg)
    print("LABELS", len(labels), "of", len(groups) + len(REGIME), "GLASS", glass)
    return {'frame': [1920, 1200], 'glass': glass, 'labels': labels}

def decay(dnd):
    bpy.context.view_layer.update()
    def centre(o):
        return o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)
    emissive = []
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT') or not o.material_slots: continue
        m = o.material_slots[0].material
        if m and m.node_tree and 'Emission' in m.node_tree.nodes and not o.name.startswith(('poster', 'board', 'ad_', 'tele', 'banner', 'lamp', 'shop', 'menu', 'vend', 'crane', 'serv', 'booth', 'checkpoint', 'room')):
            emissive.append((o, m, centre(o)))
    killed = set()
    for o, body in TEXTS:
        if not o.name.startswith(('signtxt', 'tenant_txt', 'fascia_txt', 'wall_neon', 'roof_txt', 'end_txt')): continue
        if not (body in BANNED or dnd.random() < 0.16): continue
        c = centre(o)
        for e, m, ec in emissive:
            if (ec - c).length < 0.75: killed.add(m)
        if o.material_slots and o.material_slots[0].material in [m for _, m, _ in emissive]:
            killed.add(o.material_slots[0].material)
    for m in killed:
        m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.015
        m.node_tree.nodes['Emission'].inputs['Color'].default_value = (0.2, 0.2, 0.22, 1)
    for g in FLICK:
        FLICK[g] = [(m, st) for m, st in FLICK[g] if m not in killed]
    grimed = 0
    for m in bpy.data.materials:
        if not m.name.startswith(('plaster_', 'tile_', 'shop_wall', 'booth')) or not m.node_tree: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5, 5, 0.45)
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 6
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (0.32, 0.3, 0.28, 1)
        ramp.color_ramp.elements[1].position = 0.62
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.4
        mr.inputs['To Min'].default_value = 0.45; mr.inputs['To Max'].default_value = 1.0
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'
        nt.links.new(geo.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
        bc = b.inputs['Base Color']
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(src, mul.inputs['A'])
        else:
            mul.inputs['A'].default_value = bc.default_value
        tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
        nt.links.new(ramp.outputs['Color'], tint.inputs['A']); nt.links.new(mr.outputs['Result'], tint.inputs['B'])
        nt.links.new(tint.outputs['Result'], mul.inputs['B']); nt.links.new(mul.outputs['Result'], bc)
        grimed += 1
    print("DECAY dead materials", len(killed), "grimed", grimed)

def board_quad(scene, cam):
    """The poster face's corners on screen, in % of the frame: TL TR BR BL (for the HTML overlay)."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    fy = PY - 0.046
    pts = [(PX - PW / 2, fy, PZ + PH / 2), (PX + PW / 2, fy, PZ + PH / 2), (PX + PW / 2, fy, PZ - PH / 2), (PX - PW / 2, fy, PZ - PH / 2)]
    vs = [world_to_camera_view(scene, cam, Vector(p)) for p in pts]
    quad = [[round(v.x * 100, 3), round((1 - v.y) * 100, 3)] for v in vs]
    print("BOARD_QUAD", quad)
    return quad


scene, cam = build()
quad = board_quad(scene, cam)
import json
os.makedirs(ROOT + "/renders", exist_ok=True)
open(ROOT + "/renders/board_quad.json", "w").write(json.dumps({"quad": quad, "frame": [1920, 1200]}))
open(ROOT + "/renders/labels.json", "w", encoding="utf-8").write(json.dumps(export_labels(scene, cam), ensure_ascii=False))

if MODE == 'test':
    scene.render.resolution_percentage = 50
    scene.cycles.samples = 48
elif MODE == 'still':                # one preview with every sign lit
    scene.render.resolution_percentage = 50
    scene.cycles.samples = 48
elif MODE == 'plate':
    scene.render.resolution_x, scene.render.resolution_y = 2880, 1800
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 384

def light_groups(on):
    for g, mats in FLICK.items():
        for m, s0 in mats:
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = s0 if g in on else s0 * 0.03

print("FLICK", {g: len(v) for g, v in FLICK.items()})
for g_, mats_ in FLICK.items():                 # so later renders over street.blend can match the steady plate
    for m_, s0_ in mats_:
        m_['flick'] = g_; m_['s0'] = s0_
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/street.blend")
def assign_lightgroups(scene):
    vl = scene.view_layers[0]
    for g in FLICK:
        if f'f{g}' not in [l.name for l in vl.lightgroups]:
            vl.lightgroups.add(name=f'f{g}')
    mg = {m.name: g for g, mats in FLICK.items() for m, _ in mats}
    n = 0
    for o in scene.objects:
        for sl in getattr(o, 'material_slots', []):
            if sl.material and sl.material.name in mg:
                o.lightgroup = f'f{mg[sl.material.name]}'; n += 1; break
    print("LIGHTGROUP objects", n)

def save_as(path, fmt):
    st = scene.render.image_settings
    if fmt == 'EXR':
        try: st.file_format = 'OPEN_EXR_MULTILAYER'
        except TypeError:
            st.file_format = 'OPEN_EXR'; st.media_type = 'MULTI_LAYER_IMAGE'
        st.color_depth = '16'
    else:
        if hasattr(st, 'media_type'): st.media_type = 'IMAGE'
        st.file_format = 'PNG'; st.color_mode = 'RGB'; st.color_depth = '8'
    bpy.data.images['Render Result'].save_render(filepath=path, scene=scene)

def split_glow(off_p, on_p, exr_p, out_fmt):
    """glow_g = (lit - steady) * (group g's share of the light there), each a PNG for the page."""
    import numpy as np, OpenImageIO as oiio
    def read(p):
        inp = oiio.ImageInput.open(p); sp = inp.spec(); a = np.asarray(inp.read_image(0, 0, 0, sp.nchannels, 'float')); inp.close()
        return a.reshape(sp.height, sp.width, sp.nchannels), list(sp.channelnames)
    def blur(a, r):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'), axis=ax)
            a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
        return a
    off, _ = read(off_p); on, _ = read(on_p)
    diff = np.clip(on[..., :3] - off[..., :3], 0, 1)
    def read_parts(p):
        """Every part of a multi-part EXR, channels side by side."""
        inp = oiio.ImageInput.open(p); arrs, names = [], []; k = 0
        while inp.seek_subimage(k, 0):
            sp = inp.spec(); a = np.asarray(inp.read_image(k, 0, 0, sp.nchannels, 'float')).reshape(sp.height, sp.width, sp.nchannels)
            arrs.append(a); names += [(sp.getattribute('name') or '') + '.' + c for c in sp.channelnames]; k += 1
        inp.close()
        return np.concatenate(arrs, -1), names
    ex, names = read_parts(exr_p)
    lum = {}
    for g in FLICK:
        idx = [i for i, n in enumerate(names) if f'_f{g}.' in n or n.split('.')[-2:-1] == [f'f{g}']][:3]
        if len(idx) < 3: print("no light group channels for", g, [n for n in names if 'f' in n.split('.')[-2]][:20]); return
        lum[g] = blur(ex[..., idx].sum(-1), 3)
    tot = sum(lum.values()) + 1e-4
    for g in FLICK:
        share = (lum[g] / tot)[..., None]
        a = (np.clip(diff * share, 0, 1) * 255 + 0.5).astype(np.uint8)
        out = oiio.ImageOutput.create(out_fmt.format(g=g))
        out.open(out_fmt.format(g=g), oiio.ImageSpec(a.shape[1], a.shape[0], 3, 'uint8')); out.write_image(a); out.close()
    print("SPLIT", [out_fmt.format(g=g) for g in FLICK])

if MODE != 'save' and OUT:
    scene.cycles.seed = 0
    assign_lightgroups(scene)
    light_groups(())
    bpy.ops.render.render(write_still=False); save_as(OUT, 'PNG'); print("RENDERED", OUT)
    light_groups((1, 2, 3))
    on_p = OUT.replace('.png', '_on.png'); exr_p = OUT.replace('.png', '_on.exr')
    st = scene.render.image_settings
    try: st.file_format = 'OPEN_EXR_MULTILAYER'
    except TypeError:
        st.file_format = 'OPEN_EXR'; st.media_type = 'MULTI_LAYER_IMAGE'
    st.color_depth = '16'
    scene.render.filepath = exr_p
    bpy.ops.render.render(write_still=True); save_as(on_p, 'PNG'); print("RENDERED", on_p)
    split_glow(OUT, on_p, exr_p, OUT.replace('.png', '_g{g}.png'))
