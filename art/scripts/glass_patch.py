"""The hidden magnifying glass + the sign labels the lens translates. Patches build_street.py.
Writes renders/labels.json: {"frame":[w,h], "glass":[x,y,w,h], "labels":[{"jp","en","rect":[x,y,w,h]}]} in % of the frame."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)

# every text object is remembered, so its place on screen can be exported
rep("""    c.objects.link(o)
    return o

# ───────────────────────────── scene""", """    c.objects.link(o)
    TEXTS.append((o, body))
    return o

TEXTS = []

# ───────────────────────────── scene""")

rep("""    # ---- the poster: a white light box hanging""", """    # ---- the magnifying glass: leaning on a ledge on the left, where you only see it if you look
    def magnifier():
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        m_brass = mat_pbr('brass', (0.85, 0.6, 0.28), 0.22, 1.0)
        m_wood = mat_pbr('handle_wood', (0.07, 0.025, 0.012), 0.35)
        m_lens = bpy.data.materials.new('lens'); m_lens.use_nodes = True
        bs = m_lens.node_tree.nodes['Principled BSDF']
        bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.02
        bs.inputs['IOR'].default_value = 1.5
        for y in (9.0, 10.5, 8.0, 12.0, 7.0, 13.5, 15.0):
            for fl in (1, 2):
                z0 = fl * 3.0
                ok, hit, *_ = scene.ray_cast(dg, Vector((0, y, z0 - 0.05)), Vector((-1, 0, 0)), distance=6)
                if not ok: continue
                ok2, top, *_ = scene.ray_cast(dg, Vector((hit.x + 0.07, y, z0 + 0.4)), Vector((0, 0, -1)), distance=1.2)
                if not ok2 or not (z0 - 0.6 < top.z < z0 + 0.1): continue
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
                root.location = (top.x + 0.05, y, top.z)
                root.rotation_euler = (0, -0.22, -0.55)       # leans back on the wall, turned towards the street
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                centre = root.matrix_world @ Vector((0, 0, 0.27))
                d = centre - cam_pos
                ok3, at, _, _, ob, _ = scene.ray_cast(dg, cam_pos, d.normalized(), distance=d.length + 0.5)
                if ok3 and ob.name.startswith('magnifier'):
                    bpy.ops.object.light_add(type='POINT', location=centre + Vector((0.5, -0.5, 0.2)))
                    gl = bpy.context.active_object; gl.data.energy = 6; gl.data.color = (1, 0.85, 0.6)
                    gl.data.shadow_soft_size = 0.02; link(gl, world_c)
                    print("MAGNIFIER at", tuple(round(v, 2) for v in root.location))
                    return root
                for o, _ in parts: bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.objects.remove(root, do_unlink=True)
        print("MAGNIFIER: no visible spot")
        return None
    cam_pos = Vector(CAM)
    MAG[0] = magnifier()

    # ---- the poster: a white light box hanging""")

rep("""def board_quad(scene, cam):""", """MAG = [None]

EN = {
    '喫茶ねこ': 'Café Cat', 'ラーメン': 'Ramen', '居酒屋': 'Izakaya (pub)', 'カラオケ': 'Karaoke', '焼鳥': 'Yakitori (grilled chicken)',
    '薬': 'Pharmacy', '24時間': 'Open 24 hours', '古着': 'Used clothes', '寿司': 'Sushi', '夜猫': 'Night Cat',
    '占い': 'Fortune telling', 'ゲーム': 'Games', '書店': 'Bookshop', '銭湯': 'Public bath', '餃子': 'Dumplings',
    '中華': 'Chinese food', '酒場': 'Tavern', '珈琲': 'Coffee', '電器': 'Electronics', '理容': 'Barber', 'バー': 'Bar',
    'スナック': 'Snack bar', '麻雀': 'Mahjong', '質': 'Pawnshop', '整体': 'Bone-setter', '花屋': 'Florist',
    '弁当': 'Bento (boxed lunch)', 'たこ焼': 'Takoyaki (octopus balls)', 'ネコ舎': 'The Cat House', '写真': 'Photo studio',
    '鍼灸': 'Acupuncture', '洋食': 'Western food', '定食': 'Set meals', '立飲み': 'Standing bar', 'うどん': 'Udon noodles',
    'そば': 'Soba noodles', 'おでん屋台': 'Oden stall (simmered hot pot)', 'NEKO': 'Cat',
}
REGIME = {
    'tele_big': ('見守っています。', 'We are watching over you.\\nBureau of Civic Safety\\nViolations reported today: 1,204. Reporting is mandatory. Curfew from 23:00.'),
    'tele_tall': ('静かな街は安全な街', 'A quiet street is a safe street.'),
    'banner': ('市民番号を常に携帯せよ', 'Carry your citizen number at all times.\\nCurfew 23:00 to 05:00. No more than three may gather.'),
    'notice_0': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\\nBeware of cat drawings.'),
    'notice_1': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\\nBeware of cat drawings.'),
    'notice_2': ('告示', 'NOTICE. Unauthorised postings will be torn down on sight, and whoever put them up reported.\\nBeware of cat drawings.'),
}

def screen_rect(scene, cam, objs, dg):
    \"\"\"Rect [x,y,w,h] in % of frame of the objects' bounding boxes, or None if off screen or hidden.\"\"\"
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
    for name, (jp, en) in REGIME.items():
        o = bpy.data.objects.get(name)
        r = o and screen_rect(scene, cam, [o], dg)
        if r: labels.append({'jp': jp, 'en': en, 'rect': r})
    glass = None
    if MAG[0]:
        glass = screen_rect(scene, cam, [c for c in MAG[0].children], dg)
    print("LABELS", len(labels), "of", len(groups) + len(REGIME), "GLASS", glass)
    return {'frame': [1920, 1200], 'glass': glass, 'labels': labels}

def board_quad(scene, cam):""")

rep("""open(ROOT + "/renders/board_quad.json", "w").write(json.dumps({"quad": quad, "frame": [1920, 1200]}))
""", """open(ROOT + "/renders/board_quad.json", "w").write(json.dumps({"quad": quad, "frame": [1920, 1200]}))
open(ROOT + "/renders/labels.json", "w", encoding="utf-8").write(json.dumps(export_labels(scene, cam), ensure_ascii=False))
""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
