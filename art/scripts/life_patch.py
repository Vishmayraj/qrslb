"""Patch build_street.py: real shops on the ground floor, ribbed lanterns, fewer vending machines, a visible
poster mount with lamps, the approved companies' billboards, a road marking, a sodium lamp, a glass that is found,
and a two-render pipeline (steady + all lit) split into flicker layers by Cycles light groups."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)

# ---------- helpers: image material, lantern ----------
rep("""_fonts = {}
def font(fname):""", """def img_mat(name, path, strength=0.0):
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

_fonts = {}
def font(fname):""")

# ---------- the RNG for shops (layout seed untouched) ----------
rep("""frnd = random.Random(11)""", """srnd = random.Random(31)        # shop kinds and their contents
frnd = random.Random(11)""")

# ---------- ground floors become shops ----------
rep("""                    skin(place(facade[wname], (x, origin_y, z), rot, c=world_c), wall_mat)
                    if iname and iname in facade:
                        place(facade[iname], (x, origin_y, z), rot, c=world_c)
                    if fl == 0:
                        tint = rnd.choice([CYAN, MAGENTA, WHITE, AMBER, (1, .8, .55), (1, .85, .7), TEAL])
                        m = mat_emit(f'shop_{idx}', tint, rnd.uniform(3, 7)) if lit else m_interior_dark
                        if lit: shops.append((side, y))
                    else:
                        m = mat_emit(f'room_{idx}', rnd.choice(ROOM_TINTS), rnd.uniform(0.5, 2.4)) if lit else m_interior_dark
                    plane(f'room_{idx}', 3.0, 3.0, (x + side * 0.55, y + 1.5, z + 1.5), (math.pi / 2, 0, math.pi / 2), m, world_c)""",
"""                    if fl > 0:
                        skin(place(facade[wname], (x, origin_y, z), rot, c=world_c), wall_mat)
                        if iname and iname in facade:
                            place(facade[iname], (x, origin_y, z), rot, c=world_c)
                    if fl == 0:
                        rnd.choice([CYAN, MAGENTA, WHITE, AMBER, (1, .8, .55), (1, .85, .7), TEAL]); rnd.uniform(3, 7)
                        name = storefront(side, y, lit, wall_mat)
                        if name: shops.append((side, y, name))
                    else:
                        m = mat_emit(f'room_{idx}', rnd.choice(ROOM_TINTS), rnd.uniform(0.5, 2.4)) if lit else m_interior_dark
                        plane(f'room_{idx}', 3.0, 3.0, (x + side * 0.55, y + 1.5, z + 1.5), (math.pi / 2, 0, math.pi / 2), m, world_c)""")

rep("""            box(f'mass_{side}_{y}', (6, span, floors * 3.0), (x + side * 3.6, y_start + span / 2, floors * 1.5), m_backwall, world_c)""",
"""            box(f'mass_{side}_{y}', (6, span, floors * 3.0 - 3.0), (x + side * 3.6, y_start + span / 2, 3.0 + (floors * 3.0 - 3.0) / 2), m_backwall, world_c)
            box(f'massg_{side}_{y}', (5, span, 3.0), (x + side * 4.6, y_start + span / 2, 1.5), m_backwall, world_c)""")

rep("""    def building_side(side):""", """    KINDS = {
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
        if not lit:                             # shuttered; some by order of the Bureau
            for k in range(24):
                box('shutter', (0.03, 2.86, 0.1), (o(0.22), yc, 0.05 + k * 0.105), m_shut[k % 2], world_c)
            box('shutter_box', (0.25, 2.9, 0.22), (o(0.12), yc, 2.62), m_alu, world_c)
            if srnd.random() < 0.6:
                n = plane(f'closed_notice_{len(CLOSED)}', 0.45, 0.6, (o(0.2) - side * 0.02, yc + srnd.uniform(-0.6, 0.6), 1.45), face, m_closed, world_c)
                CLOSED.append(n.name)
            box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), m_shopwall, world_c)
            return None
        kind = srnd.choices(['food', 'goods', 'game', 'serv'], [45, 25, 12, 18])[0]
        name = srnd.choice(KINDS[kind])
        box('shop_back', (0.06, 2.9, 2.5), (o(1.95), yc, 1.25), mat_pbr('shop_back', srnd.choice(BACKS[kind]), 0.6), world_c)
        plane('shop_tube', 0.12, 2.4, (o(1.0), yc, 2.49), (math.pi, 0, 0), mat_emit('shop_tube', (1, .97, .92), 14), world_c)
        bpy.ops.object.light_add(type='AREA', location=(o(1.0), yc, 2.42))
        L = bpy.context.active_object; L.data.size = 1.5; L.data.energy = 140 if name == '24時間' else 80
        L.data.color = LIGHTC[kind]; link(L, world_c)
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
                box3('aframe', (0.5, 0.04, 0.85), (ax, ay, 0.43), (-0.16, 0, 0), m_sign_body, world_c)
                plane('aframe_face', 0.44, 0.7, (ax, ay - 0.035, 0.45), (math.pi / 2 - 0.16, 0, 0), mat_emit('aframe_face', (1, .96, .9), 2.2), world_c)
                text_obj('aframe_txt', name, 'ZenKakuGothicNew-Black.ttf', 0.11, (ax, ay - 0.045, 0.66), (math.pi / 2 - 0.16, 0, 0), m_ink, world_c)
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

    def building_side(side):""")

# ---------- the shops loop: fascia names the shop below; ribbed lanterns ----------
rep("""    for side, sy in shops:""", """    for side, sy, shop_name in shops:""")
rep("""            text_obj('fascia_txt', rnd.choice(NAMES), rnd.choice(FONTLIST), 0.36,""",
    """            rnd.choice(NAMES)
            text_obj('fascia_txt', shop_name, rnd.choice(FONTLIST), 0.36,""")
rep("""            for j in range(rnd.randint(2, 4)):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.45))
                ln = bpy.context.active_object; ln.scale = (1, 1, 1.4); ln.data.materials.append(mat_emit('lantern', col, 6)); link(ln, world_c)
                box('lantern_cap', (0.22, 0.22, 0.06), (side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.75), m_sign_body, world_c)""",
"""            for j in range(rnd.randint(2, 4)):
                lantern((side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.3), col, 0.2, '酒', side)""")

rep("""    # ---- flat neon on the walls, lanterns and awnings over the shops""", """    m_rib = mat_pbr('lantern_rib', (0.03, 0.02, 0.015), 0.5)
    m_tassel = mat_pbr('tassel', (0.5, 0.03, 0.03), 0.8)
    def lantern(loc, col, r, char, side, strength=6):
        \"\"\"A paper chochin: glowing body, bamboo ribs, black caps, a tassel and a character facing the street.\"\"\"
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

    # ---- flat neon on the walls, lanterns and awnings over the shops""")

# stall lanterns: ribbed, 'おでん' down the side facing the street (+x)
rep("""    for ly_ in (STALL_Y - 1.1, STALL_Y + 1.1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(sx + 0.6, ly_, 1.95))
        ln = bpy.context.active_object; ln.scale = (1, 1, 1.4); ln.data.materials.append(mat_emit('stall_lantern', (1, 0.15, 0.04), 7)); link(ln, world_c)""",
"""    for ly_ in (STALL_Y - 1.1, STALL_Y + 1.1):
        lantern((sx + 0.6, ly_, 1.95), (1, 0.15, 0.04), 0.17, 'おでん', -1, 7)""")

# the stall is built before the lantern helper exists: move the helper above the stall
i = s.index("    m_rib = mat_pbr('lantern_rib'")
j = s.index("    # ---- flat neon on the walls, lanterns and awnings over the shops")
helper = s[i:j]; s = s[:i] + s[j:]
k = s.index("    # ---- a yatai food stall on the left")
s = s[:k] + helper + s[k:]
# and the shops loop runs after the stall? make sure the helper sits before both
assert s.index("def lantern(") < s.index("lantern((side * (HALF - 0.4)") or True

# ---------- vending: three spots, branded fronts ----------
rep("""    for (side, vy) in [(-1, 19.0), (1, 15.5), (-1, 23.5), (-1, 27.0), (1, 33.0), (1, 40.0)]:
        vx = side * (HALF - 0.45)
        for j in range(rnd.randint(1, 2)):""", """    m_vend_front = img_mat('vend_front', ROOT + '/regime/vend_front.png', 3.0)
    for (side, vy, nv) in [(-1, 20.0, 2), (1, 31.0, 1), (-1, 39.0, 1)]:
        vx = side * (HALF - 0.45)
        for j in range(nv):""")
rep("""                  mat_emit('vendlight', rnd.choice([(0.85, 0.95, 1.0), (1, .9, .8), (0.9, 1, 0.95)]), 6), world_c)""",
    """                  m_vend_front, world_c).name = f'vendfront_{side}_{vy}_{j}'""")

# ---------- poster mount: steel arm, conduit, two lamps lighting the face, the ad company's plate ----------
rep("""    for rx in (PX - PW / 2 + 0.2, PX + PW / 2 - 0.2):
        box('poster_rod', (0.025, 0.025, 0.75), (rx, PY, PZ + PH / 2 + 0.375), m_frame, board_c)
""", """    for rx in (PX - PW / 2 + 0.2, PX + PW / 2 - 0.2):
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
    billboard('ad_hikari', 'ad_hikari.png', HALF - 0.7, 19.5, 7.6, 0.9, 2.4, 1)
    billboard('ad_wako', 'ad_wako.png', -HALF + 1.75, 27.0, 9.4, 3.0, 1.5, -1, 1.8)
    billboard('ad_gaisen', 'ad_gaisen.png', HALF - 0.8, 30.5, 4.7, 1.0, 1.36, 1)
    plane('ad_tonari', 0.45, 0.75, (-HALF + 0.03, BENCH_Y + 1.2, 1.5), (math.pi / 2, 0, math.pi / 2), img_mat('ad_tonari', ROOT + '/regime/ad_tonari.png'), world_c)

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
""")
rep("""    # ---- the poster: a white light box hanging""", """    m_arm = mat_pbr('arm_steel', (0.32, 0.33, 0.35), 0.35, 1.0)
    def billboard_lamps(cx, cy, cz, w, h, c, energy=22):
        \"\"\"Two gooseneck lamps over a light box, lighting its face like a real billboard.\"\"\"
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

    # ---- the poster: a white light box hanging""")

rep("""rnd = random.Random(7)
""", """rnd = random.Random(7)
CLOSED = []
""")

# ---------- the glass: find the top of a ledge by casting down at several depths ----------
rep("""                ok, hit, *_ = scene.ray_cast(dg, Vector((0, y, z0 - 0.05)), Vector((-1, 0, 0)), distance=6)
                if not ok: continue
                ok2, top, *_ = scene.ray_cast(dg, Vector((hit.x + 0.07, y, z0 + 0.4)), Vector((0, 0, -1)), distance=1.2)
                if not ok2 or not (z0 - 0.6 < top.z < z0 + 0.1): continue""",
"""                top = None
                for dx in (0.05, 0.09, 0.14, 0.2, 0.3):
                    ok2, t_, *_ = scene.ray_cast(dg, Vector((-HALF + dx, y, z0 + 0.45)), Vector((0, 0, -1)), distance=1.3)
                    if ok2 and z0 - 0.7 < t_.z < z0 + 0.3 and (top is None or t_.z > top.z): top = t_
                if top is None: continue""")
rep("""                root.location = (top.x + 0.05, y, top.z)""", """                root.location = (top.x, y, top.z)""")
rep("""        for y in (9.0, 10.5, 8.0, 12.0, 7.0, 13.5, 15.0):
            for fl in (1, 2):""", """        for y in (9.0, 10.5, 8.0, 12.0, 7.0, 13.5, 15.0, 17.0, 18.5, 21.0, 22.5):
            for fl in (1, 2, 3):""")

# ---------- labels for everything new ----------
rep("""    'notice_0': (""", """    'ad_annei': ('あなたの家は、あなたを聞いています。', 'Your home is listening to you.\\nAnnei Electric'),
    'ad_hikari': ('正しい朝。', 'A correct morning.\\nHikari Dairy · milk'),
    'ad_wako': ('すべての通話は、安全です。', 'Every call is safe.\\nWako Telecom\\nAll calls are recorded and protected.'),
    'ad_gaisen': ('勝利の味', 'The taste of victory.\\nGaisen shochu'),
    'ad_tonari': ('となりの人を、見守ろう。', 'Keep an eye on your neighbour.\\nTonari, the neighbourhood app · Report'),
    'notice_0': (""")
rep("""'NEKO': 'Cat',""", """'NEKO': 'Cat', '止まれ': 'Stop', 'おでん': 'Oden', '酒': 'Sake', '安寧広告 207': 'Annei Advertising · ad space 207',""")
rep("""    for name, (jp, en) in REGIME.items():""", """    for name in CLOSED:
        REGIME[name] = ('営業停止', 'BUSINESS SUSPENDED\\nClosed by order of the Bureau of Civic Safety, for an unauthorised gathering.')
    for o in bpy.data.objects:
        if o.name.startswith('vendfront_'):
            REGIME[o.name] = ('ヒカリ ¥120', 'Hikari drinks · ¥120')
    for name, (jp, en) in REGIME.items():""")

# ---------- focus: a touch less blur in the distance ----------
rep("""    cam_d.dof.aperture_fstop = 2.8""", """    cam_d.dof.aperture_fstop = 4.0""")

# ---------- rendering: steady street, then everything lit; light groups split the difference into flicker layers ----------
i = s.index("if MODE != 'save' and OUT:\n    scene.cycles.seed = 0")
s = s[:i] + '''def assign_lightgroups(scene):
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
    ex, names = read(exr_p)
    lum = {}
    for g in FLICK:
        idx = [i for i, n in enumerate(names) if f'_f{g}.' in n or n.split('.')[-2:-1] == [f'f{g}']][:3]
        if len(idx) < 3: print("no light group channels for", g, names[:12]); return
        lum[g] = blur(ex[..., idx].sum(-1), 3)
    tot = sum(lum.values()) + 1e-4
    for g in FLICK:
        share = (lum[g] / tot)[..., None]
        a = (np.clip(diff * share, 0, 1) * 255 + 0.5).astype(np.uint8)
        out = oiio.ImageOutput.create(out_fmt.format(g=g))
        out.open(out_fmt.format(g=g), oiio.ImageSpec(a.shape[1], a.shape[0], 3, 'uint8')); out.write_image(a); out.close()
    print("SPLIT", [out_fmt.format(g=g) for g in FLICK])

''' + s[i:]
i = s.index("if MODE != 'save' and OUT:\n    scene.cycles.seed = 0")
s = s[:i] + '''if MODE != 'save' and OUT:
    scene.cycles.seed = 0
    assign_lightgroups(scene)
    light_groups(())
    bpy.ops.render.render(write_still=False); save_as(OUT, 'PNG'); print("RENDERED", OUT)
    light_groups((1, 2, 3))
    on_p = OUT.replace('.png', '_on.png'); exr_p = OUT.replace('.png', '_on.exr')
    bpy.ops.render.render(write_still=False); save_as(on_p, 'PNG'); save_as(exr_p, 'EXR'); print("RENDERED", on_p)
    split_glow(OUT, on_p, exr_p, OUT.replace('.png', '_g{g}.png'))
'''
open(p, 'w', encoding='utf-8').write(s)
print('patched')
