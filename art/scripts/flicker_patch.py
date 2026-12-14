"""Neon borders + flicker groups for build_street.py. Uses its own RNG so the street layout stays as it is."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(a, b, count=1):
    global s
    assert s.count(a) >= 1, a[:70]
    s = s.replace(a, b, count)

# flicker bookkeeping next to the RNG
rep("rnd = random.Random(7)\n", """rnd = random.Random(7)
frnd = random.Random(11)        # flicker groups and border colours only; keeps the layout seed untouched
FLICK = {1: [], 2: [], 3: []}   # group -> [(material, strength)]
CUR = [0]                       # the flicker group of the sign being built (0 = steady)

def sign_group():
    CUR[0] = frnd.choice([0, 0, 0, 1, 2, 3])
    return CUR[0]
""")

# every emissive material made while a sign is being built joins that sign's group
rep("""    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m""", """    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    if CUR[0]:
        FLICK[CUR[0]].append((m, strength))
    return m""")

# blade signs: pick a group, and give light boxes a tube border on the face the camera sees
rep("""            xc = side * (HALF - w / 2 - 0.25)
            if rnd.random() < 0.55:""", """            xc = side * (HALF - w / 2 - 0.25)
            sign_group()
            if rnd.random() < 0.55:""")
rep("""                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.085, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), ink, world_c, vertical=True)
""", """                    text_obj(f'signtxt_{k}', name, rnd.choice(FONTLIST), w * 0.72, (xc, y + face * 0.085, zc),
                             (math.pi / 2, 0, 0 if face < 0 else math.pi), ink, world_c, vertical=True)
                tube_rect(xc, y - 0.1, zc, w + 0.05, h + 0.05, frnd.choice(SIGNC), 7)
""")
rep("""            box(f'bracket_{k}', (0.3, 0.05, 0.05)""", """            CUR[0] = 0
            box(f'bracket_{k}', (0.3, 0.05, 0.05)""")

# tenant columns: each box flickers on its own, each gets a thin border
rep("""            zc = 2.9 + j * (bh + 0.05)
            box('tenant',""", """            zc = 2.9 + j * (bh + 0.05)
            sign_group()
            tube_rect(xc, ty - 0.1, zc, bw + 0.03, bh + 0.03, frnd.choice(SIGNC), 5)
            box('tenant',""")
rep("""        box('tenant_pole',""", """        CUR[0] = 0
        box('tenant_pole',""")

# shop fascias and wall neon
rep("""            col = rnd.choice(SIGNC)
            box('fascia',""", """            col = rnd.choice(SIGNC)
            sign_group()
            tube_rect(x - side * 0.07, sy + 1.5, 2.95, 2.64, 0.6, frnd.choice(SIGNC), 6, plane_='yz')
            box('fascia',""")
rep("""                     (math.pi / 2, 0, -side * math.pi / 2), mat_pbr('fink', (0.01, 0.01, 0.01), 0.5), world_c)
""", """                     (math.pi / 2, 0, -side * math.pi / 2), mat_pbr('fink', (0.01, 0.01, 0.01), 0.5), world_c)
            CUR[0] = 0
""")
rep("""            if free(side, sy + 1.5, zc - .4, zc + .4):
                text_obj('wall_neon',""", """            if free(side, sy + 1.5, zc - .4, zc + .4):
                sign_group()
                text_obj('wall_neon',""")
rep("""                tube_rect(x - side * 0.05, sy + 1.5, zc, 2.3, 0.8, rnd.choice(SIGNC), 8, plane_='yz')
""", """                tube_rect(x - side * 0.05, sy + 1.5, zc, 2.3, 0.8, rnd.choice(SIGNC), 8, plane_='yz')
                CUR[0] = 0
""")

# rooftop signs: border + group
rep("""                box('roof_sign', (rw, 0.2, rh), (rx, ry, rz),""", """                sign_group()
                tube_rect(rx, ry - 0.12, rz, rw + 0.06, rh + 0.06, frnd.choice(SIGNC), 7)
                box('roof_sign', (rw, 0.2, rh), (rx, ry, rz),""")
rep("""                for dx in (-rw / 3, rw / 3):
                    box('roof_leg',""", """                CUR[0] = 0
                for dx in (-rw / 3, rw / 3):
                    box('roof_leg',""")

# render passes: steady street with flicker groups dimmed, then each group lit on its own
rep("""bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/street.blend")
if MODE != 'save' and OUT:
    scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print("RENDERED", OUT)
""", """def light_groups(on):
    for g, mats in FLICK.items():
        for m, s0 in mats:
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = s0 if g in on else s0 * 0.03

print("FLICK", {g: len(v) for g, v in FLICK.items()})
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/street.blend")
if MODE != 'save' and OUT:
    scene.cycles.seed = 0
    passes = [('', ())] + ([] if MODE == 'still' else [(f'_f{g}', (g,)) for g in FLICK])
    if MODE == 'still':
        light_groups((1, 2, 3))
    for suffix, on in passes:
        if MODE != 'still':
            light_groups(on)
        scene.render.filepath = OUT.replace('.png', suffix + '.png')
        bpy.ops.render.render(write_still=True)
        print("RENDERED", scene.render.filepath)
""")
rep("""elif MODE == 'plate':""", """elif MODE == 'still':                # one preview with every sign lit
    scene.render.resolution_percentage = 50
    scene.cycles.samples = 48
elif MODE == 'plate':""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
