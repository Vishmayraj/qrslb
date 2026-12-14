"""Make the street agree with the regime, and feel like it: banned shops shut, dead signs, grime, buffed graffiti,
a notice board with the WANTED poster and torn cat posters, a checkpoint, more rubbish."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)

# cats and gatherings are banned: those shops are shut by order, whatever their sign says
rep("""        if not lit:                             # shuttered; some by order of the Bureau""",
"""        kind = srnd.choices(['food', 'goods', 'game', 'serv'], [45, 25, 12, 18])[0]
        name = srnd.choice(KINDS[kind])
        if name in BANNED: lit = False
        if not lit:                             # shuttered; some by order of the Bureau""")
rep("""            box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), m_shopwall, world_c)
            return None
        kind = srnd.choices(['food', 'goods', 'game', 'serv'], [45, 25, 12, 18])[0]
        name = srnd.choice(KINDS[kind])
""", """            box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), m_shopwall, world_c)
            for _ in range(srnd.randint(1, 3)):      # graffiti, painted over in a grey that doesn't quite match
                bw_, bh_ = srnd.uniform(0.5, 1.3), srnd.uniform(0.3, 0.8)
                plane('buff', bw_, bh_, (o(0.2) - side * 0.025, yc + srnd.uniform(-0.9, 0.9), srnd.uniform(0.5, 1.9)), face,
                      srnd.choice(m_buff), world_c)
            if name in BANNED:
                box('dead_fascia', (0.12, 2.6, 0.5), (side * (HALF - 0.08), yc, 2.95), m_sign_body, world_c)
                text_obj('dead_fascia_txt', name, 'ZenKakuGothicNew-Black.ttf', 0.3, (side * (HALF - 0.15), yc, 2.95), face,
                         mat_pbr('dead_ink', (0.12, 0.12, 0.12), 0.6), world_c)
            return None
""")
rep("""    m_closed = img_mat('closed_notice', ROOT + '/regime/notice_closed.png')""",
"""    m_closed = img_mat('closed_notice', ROOT + '/regime/notice_closed.png')
    m_buff = [mat_pbr(f'buff_{i}', c, 0.8) for i, c in enumerate([(0.2, 0.24, 0.32), (0.16, 0.2, 0.27), (0.3, 0.3, 0.3)])]""")
rep("""rnd = random.Random(7)
CLOSED = []""", """rnd = random.Random(7)
CLOSED = []
BANNED = {'喫茶ねこ', '夜猫', 'ネコ舎', 'NEKO', 'カラオケ', '麻雀'}     # cats, and anything people gather for""")

# a notice board, a checkpoint, rubbish, then the decay pass, all at the end of build()
rep("""    scene.render.resolution_x, scene.render.resolution_y = 1920, 1200
    return scene, cam""", """    scene.render.resolution_x, scene.render.resolution_y = 1920, 1200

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

    decay(dnd)
    return scene, cam""")

# the decay pass: banned and broken signs go dark; walls get streaks and dirt at the foot
rep("""def board_quad(scene, cam):""", '''def decay(dnd):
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

def board_quad(scene, cam):''')

# an image material with transparency (for torn paper)
rep("""_fonts = {}
def font(fname):""", """def img_alpha(name, path):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
    out = nt_.nodes.new('ShaderNodeOutputMaterial'); tx = nt_.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path)
    bs = nt_.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.9
    nt_.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt_.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
    nt_.links.new(bs.outputs[0], out.inputs[0])
    return m

_fonts = {}
def font(fname):""")

# what the glass says about the new things
rep("""    for name in CLOSED:""", """    REGIME['wanted'] = ('指名手配 見かけたら、すぐ通報。', 'WANTED. If you see them, report them at once.\\nUnauthorised gathering · ¥300,000\\nIllegal communication · ¥500,000\\nThe one who draws the cats · ¥1,000,000')
    REGIME['checkpoint'] = ('検問中 市民番号を提示せよ', 'CHECKPOINT. Show your citizen number.')
    for k in range(3):
        REGIME[f'torn_{k}'] = ('Whis…', 'What is left of a cat poster the Bureau tore down.')
    for name in CLOSED:""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
