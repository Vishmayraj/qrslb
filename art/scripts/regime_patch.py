"""Add the regime (telescreens, notices, cameras, a patrol drone) to build_street.py. Own RNG, layout untouched."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

BLOCK = '''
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
    box('tele_big_frame', (7.9, 0.4, 4.6), (0, STREET_END - 0.6, 17), m_frame, world_c)
    screen('tele_big', 'screen_eye.png', 7.5, 4.22, (0, STREET_END - 0.82, 17), FACE_CAM, 3.0)
    # a tall screen high on the left wall
    box('tele_tall_frame', (0.3, 2.4, 5.4), (-HALF + 1.05, 24, 11.5), m_frame, world_c)
    screen('tele_tall', 'screen_quiet.png', 2.2, 5.13, (-HALF + 1.21, 24, 11.5), FACE_RIGHT, 2.4)
    for dz in (-1.6, 1.6):
        box('tele_tall_arm', (1.0, 0.08, 0.08), (-HALF + 0.5, 24, 11.5 + dz), m_frame, world_c)
    # the curfew banner strung across the street on a gantry
    box('gantry', (STREET_W, 0.12, 0.12), (0, 31, 8.35), m_frame, world_c)
    box('banner_frame', (5.8, 0.18, 1.12), (0, 31, 7.6), m_frame, world_c)
    screen('banner', 'screen_curfew.png', 5.6, 1.01, (0, 30.9, 7.6), FACE_CAM, 2.2)
    for dx in (-2.2, 2.2):
        box('banner_hanger', (0.04, 0.04, 0.6), (dx, 31, 8.05), m_frame, world_c)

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
    body = bpy.context.active_object; body.scale = (1.3, 1.0, 0.45); body.data.materials.append(m_drone); link(body, world_c)
    for ax, ay in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        box('drone_arm', (0.55, 0.05, 0.04), (dx_ + ax * 0.32, dy_ + ay * 0.28, dz_ + 0.05), m_drone, world_c).rotation_euler = (0, 0, ax * ay * 0.7)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=0.01, location=(dx_ + ax * 0.55, dy_ + ay * 0.48, dz_ + 0.12))
        rotor = bpy.context.active_object; rotor.data.materials.append(mat_pbr('rotor', (0.05, 0.05, 0.05), 0.5)); link(rotor, world_c)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(dx_, dy_ - 0.38, dz_))
    eye_ = bpy.context.active_object; eye_.data.materials.append(mat_emit('drone_eye', (1, 0.05, 0.03), 60)); link(eye_, world_c)
    bpy.ops.object.light_add(type='SPOT', location=(dx_, dy_, dz_ - 0.2))
    sl = bpy.context.active_object; sl.data.energy = 900; sl.data.color = (0.75, 0.85, 1.0)
    sl.data.spot_size = 0.42; sl.data.spot_blend = 0.4; sl.data.shadow_soft_size = 0.05
    sl.rotation_euler = (0.25, 0, 0); link(sl, world_c)

'''
anchor = "    # ---- the poster: a white light box"
assert anchor in s and 'grnd = random.Random(23)' not in s
s = s.replace(anchor, BLOCK + anchor, 1)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
