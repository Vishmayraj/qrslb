"""The street's people, made with MPFB from the MakeHuman system assets (CC0), on the Mixamo rig.
blender -b --python make_cast.py -- <out_dir>      (needs MPFB enabled: run without --factory-startup)
Writes art/cast.blend (one collection per person) and <out_dir>/cast_sheet.png."""
import bpy, os, sys, math, addon_utils, importlib
from mathutils import Vector

ART = r"C:/Projects/QRSLB/art"
ASSETS = ART + "/mpfb_assets"
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else ART + "/renders/looks"
PKG = 'bl_ext.user_default.mpfb'
addon_utils.enable(PKG, default_set=True)
HumanService = importlib.import_module(PKG + '.services.humanservice').HumanService
AssetService = importlib.import_module(PKG + '.services.assetservice').AssetService

_roots = AssetService.get_asset_roots
def _project_roots(*a, **k):
    sub = a[0] if a else k.get('asset_subdir', 'clothes')
    return [os.path.join(ASSETS, sub)] + list(_roots(*a, **k))
AssetService.get_asset_roots = staticmethod(_project_roots)

def age(years):
    """MakeHuman's age slider: 0.5 is 25, 1.0 is 90."""
    return 0.5 + (years - 25) / 65 * 0.5 if years >= 25 else 0.1875 + (years - 11) / 14 * 0.3125

# Citizens dress in the colours the city allows: grey, navy, brown, black. Only the regime's lights have colour.
CAST = [
    # passers-by, one at a time
    dict(name='salaryman', role='walks home with a shopping bag', clip='bag', g=1.0, y=46, w=0.55, m=0.45, h=0.5,
         skin='middleage_asian_male', hair='short02', brows='eyebrow001', clothes=['male_elegantsuit01', 'shoes02']),
    dict(name='office_worker', role='walks, phone to her ear', clip='walk', g=0.0, y=29, w=0.4, m=0.4, h=0.45,
         skin='young_asian_female', hair='bob01', brows='eyebrow010', clothes=['female_elegantsuit01', 'shoes05']),
    dict(name='courier', role='walks fast, head down', clip='walk', g=1.0, y=22, w=0.4, m=0.6, h=0.55,
         skin='young_asian_male', hair='short04', brows='eyebrow003', clothes=['male_worksuit01', 'shoes01']),
    dict(name='grandmother', role='walks slowly under an umbrella', clip='walk', g=0.0, y=72, w=0.55, m=0.3, h=0.3,
         skin='old_asian_female', hair='ponytail01', brows='eyebrow011', clothes=['female_casualsuit01', 'shoes06']),
    dict(name='student', role='walks staring at his phone', clip='walk', g=1.0, y=19, w=0.35, m=0.4, h=0.6,
         skin='young_asian_male', hair='short01', brows='eyebrow005', clothes=['male_casualsuit03', 'shoes03']),
    # the market
    dict(name='oden_vendor', role='tends the pot at the yatai', clip='phone', g=1.0, y=66, w=0.6, m=0.45, h=0.45,
         skin='old_asian_male', hair='short03', brows='eyebrow007', clothes=['male_worksuit01', 'shoes04']),
    dict(name='fruit_seller', role='minds the melon crates, on the phone', clip='phone', g=0.0, y=52, w=0.6, m=0.4, h=0.4,
         skin='middleage_asian_female', hair='braid01', brows='eyebrow012', clothes=['female_casualsuit01', 'shoes06']),
    dict(name='customer', role='eats at the stall, back to us', clip=None, g=1.0, y=38, w=0.5, m=0.5, h=0.5,
         skin='middleage_asian_male', hair='short02', brows='eyebrow002', clothes=['male_casualsuit06', 'shoes02', 'fedora01']),
    dict(name='sleeper', role='drunk, asleep on the bench', clip=None, g=1.0, y=50, w=0.7, m=0.35, h=0.5,
         skin='middleage_asian_male', hair='short03', brows='eyebrow004', clothes=['male_elegantsuit01', 'shoes02']),
]

def build(c):
    info = HumanService._create_default_human_info_dict()
    info['name'] = c['name']
    info['phenotype'].update(dict(gender=c['g'], age=age(c['y']), weight=c['w'], muscle=c['m'], height=c['h'],
                                  race=dict(asian=1.0, caucasian=0.0, african=0.0)))
    info['rig'] = 'mixamo'
    info['eyes'] = 'high-poly.mhclo'
    info['eyebrows'] = c['brows'] + '.mhclo'
    info['eyelashes'] = 'eyelashes01.mhclo'
    info['teeth'] = 'teeth_base.mhclo'
    info['tongue'] = 'tongue01.mhclo'
    info['hair'] = c['hair'] + '.mhclo'
    info['clothes'] = [x + '.mhclo' for x in c['clothes']]
    info['skin_mhmat'] = c['skin'] + '.mhmat'
    info['skin_material_type'] = 'ENHANCED_SSS'
    settings = HumanService.get_default_deserialization_settings()
    settings['subdiv_levels'] = 0
    before = set(bpy.data.objects)
    base = HumanService.deserialize_from_dict(info, settings)
    new = [o for o in bpy.data.objects if o not in before]
    coll = bpy.data.collections.new(c['name']); bpy.context.scene.collection.children.link(coll)
    for o in new:
        for u in list(o.users_collection): u.objects.unlink(o)
        coll.objects.link(o)
    root = next((o for o in new if o.type == 'ARMATURE'), base)
    return root, new

DYES = [(0.035, 0.04, 0.05, 1), (0.06, 0.045, 0.035, 1), (0.04, 0.05, 0.045, 1)]   # charcoal, brown, grey-green
DYED = []
def drab(objs):
    """Clothes in the city's colours: pull every clothes material towards grey."""
    for o in objs:
        if o.type != 'MESH' or not any(k in o.name.lower() for k in ('suit', 'shoes', 'fedora')): continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or m.get('drab'): continue
            if 'female_casualsuit' in o.name.lower():
                m = m.copy(); sl.material = m                  # each person dyed their own colour
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not bsdf or not bsdf.inputs['Base Color'].is_linked: continue
            link = bsdf.inputs['Base Color'].links[0]
            if 'female_casualsuit' in o.name.lower():      # the stock tee carries a logo: dye the whole outfit one dull colour
                nt.links.remove(link); bsdf.inputs['Base Color'].default_value = DYES[len(DYED) % len(DYES)]; DYED.append(o.name)
            else:
                hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.2; hs.inputs['Value'].default_value = 0.55
                nt.links.new(link.from_socket, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bsdf.inputs['Base Color'])
            m['drab'] = True

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable(PKG, default_set=True)
sc = bpy.context.scene
roots = []
for i, c in enumerate(CAST):
    root, objs = build(c)
    drab(objs)
    root.location = (i * 0.8 - (len(CAST) - 1) * 0.4, 0, 0)
    roots.append(root)
    print("MADE", c['name'], root.name, len(objs))

bpy.ops.wm.save_as_mainfile(filepath=ART + "/cast.blend")

# a lineup under a cold street light, to judge the faces
cam_d = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.lens = 35; cam.location = (0, -9.5, 1.2); cam.rotation_euler = (math.radians(88), 0, 0)
for (x, y, z, e, col) in [(-3, -4, 4, 900, (0.85, 0.9, 1.0)), (3, -3, 2.5, 500, (1, 0.6, 0.75)), (0, 3, 3, 400, (0.4, 0.8, 1))]:
    ld = bpy.data.lights.new('l', 'AREA'); ld.energy = e; ld.size = 2; ld.color = col
    lo = bpy.data.objects.new('l', ld); lo.location = (x, y, z); sc.collection.objects.link(lo)
    lo.rotation_euler = (Vector((0, 0, 1.2)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.025, 0.035, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = True
except Exception as e:
    print('GPU setup', e); sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Khronos PBR Neutral'
sc.render.resolution_x, sc.render.resolution_y = 2400, 900
sc.render.filepath = OUT + "/cast_sheet.png"
bpy.ops.render.render(write_still=True)
print("CAST DONE")
