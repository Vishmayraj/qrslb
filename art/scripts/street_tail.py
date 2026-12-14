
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
            multiply(m, (0.34, 0.33, 0.35))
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
                    skin(place(facade[wname], (x, origin_y, z), rot, c=world_c), wall_mat)
                    if iname and iname in facade:
                        place(facade[iname], (x, origin_y, z), rot, c=world_c)
                    if fl == 0:
                        tint = rnd.choice([CYAN, MAGENTA, WHITE, AMBER, (1, .8, .55), (1, .85, .7), TEAL])
                        m = mat_emit(f'shop_{idx}', tint, rnd.uniform(3, 7)) if lit else m_interior_dark
                        if lit: shops.append((side, y))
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
            box(f'mass_{side}_{y}', (6, span, floors * 3.0), (x + side * 3.6, y_start + span / 2, floors * 1.5), m_backwall, world_c)
            if rnd.random() < 0.45 and y_start > 4:   # a rooftop sign facing down the street
                col = rnd.choice(SIGNC)
                rw = rnd.uniform(2.2, 3.4); rh = rnd.uniform(1.0, 1.6)
                rx = x + side * (rw / 2 + 0.2); ry = y_start + span / 2; rz = floors * 3.0 + 0.9 + rh / 2
                box('roof_sign', (rw, 0.2, rh), (rx, ry, rz), mat_emit('roofsign', col, rnd.uniform(4, 9)), world_c)
                text_obj('roof_txt', rnd.choice(NAMES), rnd.choice(FONTLIST), rh * 0.55, (rx, ry - 0.11, rz), (math.pi / 2, 0, 0),
                         mat_pbr('roof_ink', (0.01, 0.01, 0.01), 0.5), world_c)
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
    for j, ex in enumerate([-2.2, 0.2, 2.4]):
        name = rnd.choice(NAMES); col = rnd.choice(SIGNC); h = 1.1 * len(name) + 0.6
        box('end_sign', (0.95, 0.25, h), (ex, STREET_END - 0.5, 4 + h / 2 + j), mat_emit('end_sign', col, 8), world_c)
        text_obj('end_txt', name, rnd.choice(FONTLIST), 0.75, (ex, STREET_END - 0.63, 4 + h / 2 + j), (math.pi / 2, 0, 0),
                 mat_pbr('end_ink', (0.01, 0.01, 0.01), 0.5), world_c, vertical=True)

    # ---- distant city: tall blocks whose windows light at random, above the roofline
    def city_mat(name):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree; nt_.nodes.clear()
        out = nt_.nodes.new('ShaderNodeOutputMaterial'); em = nt_.nodes.new('ShaderNodeEmission')
        br = nt_.nodes.new('ShaderNodeTexBrick'); br.offset = 0
        br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 3.0
        br.inputs['Mortar Size'].default_value = 0.6; br.inputs['Bias'].default_value = -0.55
        br.inputs['Color1'].default_value = (*rnd.choice([(1, .75, .45), (.75, .85, 1), (1, .9, .75)]), 1)
        br.inputs['Color2'].default_value = (0.004, 0.004, 0.006, 1); br.inputs['Mortar'].default_value = (0.003, 0.003, 0.005, 1)
        nt_.links.new(wall_coords(nt_), br.inputs['Vector']); nt_.links.new(br.outputs['Color'], em.inputs['Color'])
        em.inputs['Strength'].default_value = rnd.uniform(0.8, 2.0)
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

    def tube_rect(cx_, cy_, cz_, w, h, col, strength, plane_='xz'):
        cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.018; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(3); sp.use_cyclic_u = True
        if plane_ == 'xz':
            pts = [(cx_ - w / 2, cy_, cz_ - h / 2), (cx_ + w / 2, cy_, cz_ - h / 2), (cx_ + w / 2, cy_, cz_ + h / 2), (cx_ - w / 2, cy_, cz_ + h / 2)]
        else:
            pts = [(cx_, cy_ - w / 2, cz_ - h / 2), (cx_, cy_ + w / 2, cz_ - h / 2), (cx_, cy_ + w / 2, cz_ + h / 2), (cx_, cy_ - w / 2, cz_ + h / 2)]
        for p_, co in zip(sp.points, pts): p_.co = (*co, 1)
        o = bpy.data.objects.new('tube', cu); o.data.materials.append(mat_emit('tube', col, strength)); world_c.objects.link(o)

    k = 0
    # ---- vertical blade signs, three tiers, some with a neon tube border
    y = 4.0
    while y < STREET_END - 4:
        for side, tier in ((-1, 0), (1, 0), (-1, 1), (1, 1), (-1, 2), (1, 2)):
            if side < 0 and y < 6.5: continue                 # keep the near left edge clean
            if side > 0 and y < PY + 2.5: continue              # nothing between the camera and the poster
            if rnd.random() > (0.85, 0.6, 0.3)[tier]: continue
            name = rnd.choice(NAMES); colour = rnd.choice(SIGNC)
            w = rnd.choice([0.42, 0.5, 0.58, 0.66]); h = w * 0.95 * len(name) + 0.3
            zc = (rnd.uniform(3.2, 4.4), rnd.uniform(6.4, 8.6), rnd.uniform(10.0, 13.5))[tier] + h / 2 - 0.8
            if not free(side, y, zc - h / 2, zc + h / 2): continue
            xc = side * (HALF - w / 2 - 0.25)
            if rnd.random() < 0.55:
                box(f'sign_{k}', (w, 0.16, h), (xc, y, zc), mat_emit(f'signlight_{k}', colour, rnd.uniform(5, 12)), world_c)
                ink = mat_pbr(f'ink_{k}', (0.01, 0.01, 0.01), 0.5) if rnd.random() < 0.7 else mat_emit(f'ink2_{k}', rnd.choice(SIGNC), 4)
                for face in (-1, 1):
                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.085, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), ink, world_c, vertical=True)
            else:
                box(f'sign_{k}', (w, 0.16, h), (xc, y, zc), m_sign_body, world_c)
                for face in (-1, 1):
                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.09, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), mat_emit(f'neon_{k}', colour, rnd.uniform(14, 30)), world_c, vertical=True)
                tube_rect(xc, y - 0.1, zc, w - 0.06, h - 0.06, rnd.choice(SIGNC), 20)
            box(f'bracket_{k}', (0.3, 0.05, 0.05), (side * (HALF - 0.12), y, zc + h / 2 - 0.2), m_sign_body, world_c)
            k += 1
        y += rnd.uniform(1.8, 3.4)

    # ---- stacked tenant signs: a column of small lit boxes, one per bar or clinic upstairs
    for side, ty in [(-1, 9.5), (1, 12.5), (-1, 18.0), (1, 23.5), (-1, 30.0), (1, 34.0), (-1, 41.0), (1, 47.0)]:
        n = rnd.randint(5, 9); bw = rnd.choice([0.6, 0.7]); bh = 0.42
        if not free(side, ty, 2.8, 2.8 + n * 0.46): continue
        xc = side * (HALF - bw / 2 - 0.2)
        for j in range(n):
            zc = 2.9 + j * (bh + 0.05)
            box('tenant', (bw, 0.18, bh), (xc, ty, zc), mat_emit('tenant', rnd.choice(SIGNC + [WHITE, WHITE]), rnd.uniform(4, 9)), world_c)
            label = rnd.choice(SHORT)
            for face in (-1, 1):
                text_obj('tenant_txt', label, rnd.choice(FONTLIST), bh * 0.62, (xc, ty + face * 0.095, zc),
                         (math.pi / 2, 0, 0 if face < 0 else math.pi), mat_pbr('tenant_ink', (0.01, 0.01, 0.01), 0.5), world_c)
        box('tenant_pole', (0.06, 0.06, n * 0.47 + 0.4), (side * (HALF - 0.15), ty, 2.7 + n * 0.235), m_sign_body, world_c)

    # ---- flat neon on the walls, lanterns and awnings over the shops
    for side, sy in shops:
        if side > 0 and sy < PY + 1: continue
        x = side * (HALF - 0.08)
        r = rnd.random()
        if r < 0.45:          # shop fascia, lit
            col = rnd.choice(SIGNC)
            box('fascia', (0.12, 2.6, 0.55), (x, sy + 1.5, 2.95), mat_emit('fascia', col, rnd.uniform(3, 7)), world_c)
            text_obj('fascia_txt', rnd.choice(NAMES), rnd.choice(FONTLIST), 0.36, (x - side * 0.07, sy + 1.5, 2.95),
                     (math.pi / 2, 0, -side * math.pi / 2), mat_pbr('fink', (0.01, 0.01, 0.01), 0.5), world_c)
        elif r < 0.7:         # neon letters straight on the wall, with a tube frame
            col = rnd.choice(SIGNC); zc = rnd.uniform(3.4, 4.4)
            if free(side, sy + 1.5, zc - .4, zc + .4):
                text_obj('wall_neon', rnd.choice(NAMES + ['OPEN', 'BAR', 'NEKO']), rnd.choice(FONTLIST), 0.5,
                         (x - side * 0.04, sy + 1.5, zc), (math.pi / 2, 0, -side * math.pi / 2), mat_emit('wneon', col, 25), world_c)
                tube_rect(x - side * 0.05, sy + 1.5, zc, 2.3, 0.8, rnd.choice(SIGNC), 18, plane_='yz')
        if rnd.random() < 0.35:   # paper lanterns
            col = rnd.choice([(1, 0.12, 0.04), (1, 0.12, 0.04), (1, 0.85, 0.6)])
            for j in range(rnd.randint(2, 4)):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.45))
                ln = bpy.context.active_object; ln.scale = (1, 1, 1.4); ln.data.materials.append(mat_emit('lantern', col, 6)); link(ln, world_c)
                box('lantern_cap', (0.22, 0.22, 0.06), (side * (HALF - 0.4), sy + 0.5 + j * 0.65, 2.75), m_sign_body, world_c)
        elif rnd.random() < 0.5:  # awning
            box3('awning', (1.0, 2.8, 0.05), (side * (HALF - 0.5), sy + 1.5, 2.6), (0, side * 0.32, 0),
                 mat_pbr('awning', rnd.choice(AWNINGS), 0.7), world_c)

    # ---- vending machines (glowing fronts) along the walls
    for (side, vy) in [(-1, 9.0), (1, 15.5), (-1, 21.5), (-1, 27.0), (1, 33.0), (1, 40.0)]:
        vx = side * (HALF - 0.45)
        for j in range(rnd.randint(1, 2)):
            box('vend', (0.75, 1.0, 1.85), (vx, vy + j * 1.05, 0.925), m_vending_body, world_c)
            plane('vendfront', 0.9, 1.3, (vx - side * 0.38, vy + j * 1.05, 1.15), (math.pi / 2, 0, -side * math.pi / 2),
                  mat_emit('vendlight', rnd.choice([(0.85, 0.95, 1.0), (1, .9, .8), (0.9, 1, 0.95)]), 6), world_c)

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
            side = rnd.choice([-1, 1]); a = rnd.choice(names_)
            place_asset(a, (side * (HALF - wall_off), rnd.uniform(ymin, ymax), 0), rnd.uniform(0, 6.28), pick=PICKS.get(a), c=world_c)
    scatter(['potted_plant_01', 'potted_plant_02', 'potted_plant_04', 'planter_pot_clay', 'planter_box_01', 'planter_box_02', 'shrub_01'], 34)
    scatter(['plastic_crate_01', 'plastic_crate_02', 'metal_trash_can', 'trashbag', 'utility_box_01', 'utility_box_02'], 16)
    for i in range(8):
        side = rnd.choice([-1, 1])
        place_asset(rnd.choice(['security_camera_01', 'security_camera_02']), (side * (HALF - 0.2), rnd.uniform(6, 40), rnd.uniform(3.2, 4.2)),
                    -side * math.pi / 2, c=world_c)
    place_asset('water_manhole_cover', (-0.4, 8.5, 0.005), 0.4, c=world_c)
    # bus stop on the left, for the sleeper
    place_asset('modular_street_seating', (-HALF + 0.55, 11.5, 0), -math.pi / 2, pick=lambda n: not n.startswith('connector'), c=world_c)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=2.6, location=(-HALF + 0.4, 13.4, 1.3))
    sp = bpy.context.active_object; sp.data.materials.append(m_pole); link(sp, world_c)
    box('busstop_sign', (0.05, 0.42, 0.55), (-HALF + 0.4, 13.4, 2.45), mat_emit('busstop', (0.9, 0.95, 1), 4), world_c)

    for (side, ly) in [(-1, 12.0), (1, 22.0), (-1, 32.0), (1, 42.0), (-1, 52.0)]:
        bpy.ops.object.light_add(type='POINT', location=(side * (HALF - 0.9), ly, 4.6))
        l = bpy.context.active_object; l.data.energy = 70; l.data.color = (1.0, 0.8, 0.6); l.data.shadow_soft_size = 0.15
        link(l, world_c)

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

    # ---- rain haze, so the neon blooms in the air
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, STREET_END / 2, 8))
    hz = bpy.context.active_object; hz.name = 'haze'; hz.scale = (STREET_W + 2, STREET_END + 10, 16)
    hm = bpy.data.materials.new('haze'); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear()
    vo = hn.nodes.new('ShaderNodeVolumePrincipled'); vo.inputs['Density'].default_value = 0.014
    vo.inputs['Color'].default_value = (0.75, 0.8, 0.9, 1)
    ho = hn.nodes.new('ShaderNodeOutputMaterial'); hn.links.new(vo.outputs[0], ho.inputs['Volume'])
    hz.data.materials.append(hm); link(hz, world_c)

    # ---- world: dim city glow, reflections from a night HDRI
    world = bpy.data.worlds.new('night'); scene.world = world
    world.use_nodes = True
    wn = world.node_tree; env = wn.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(glob.glob(f"{PHV}/hdri/shanghai_bund*.hdr")[0])
    wn.links.new(env.outputs['Color'], wn.nodes['Background'].inputs['Color'])
    wn.nodes['Background'].inputs['Strength'].default_value = 0.12

    # ---- camera: a person in the street, looking down it; the poster close on the right
    cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam
    cam_d.lens = 24; cam_d.sensor_width = 36
    cam.location = CAM
    look = Vector((-0.04, 1.0, math.tan(math.radians(7))))
    cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = (Vector((PX, PY, PZ)) - Vector(CAM)).length
    cam_d.dof.aperture_fstop = 2.8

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
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
    scene.view_settings.exposure = 0.3
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1200
    return scene, cam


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

if MODE == 'test':
    scene.render.resolution_percentage = 50
    scene.cycles.samples = 48
elif MODE == 'plate':
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 512

bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/street.blend")
if MODE != 'save' and OUT:
    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("RENDERED", OUT)
