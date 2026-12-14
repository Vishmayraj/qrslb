"""Download the Poly Haven (CC0) assets for the QRSLB street scene."""
import json, os, sys, urllib.request

MODELS = ['modular_urban_apartments_facade', 'rollershutter_door', 'rollershutter_window_01',
          'rollershutter_window_02', 'exterior_aircon_unit', 'modular_electricity_poles',
          'modular_electric_cables', 'street_lamp_01', 'street_lamp_02', 'modular_street_seating',
          'utility_box_01', 'utility_box_02', 'metal_trash_can', 'plastic_crate_01', 'plastic_crate_02',
          'potted_plant_01', 'potted_plant_02', 'potted_plant_04', 'planter_box_01', 'planter_box_02',
          'planter_pot_clay', 'shrub_01', 'security_camera_01', 'security_camera_02', 'street_rat',
          'modular_metal_gutter', 'water_manhole_cover', 'trashbag', 'modular_airduct_circular_01']
HDRIS = ['shanghai_bund', 'modern_buildings_night']
TEXTURES = ['worn_asphalt', 'concrete_pavement_02', 'herringbone_pavement_02', 'asphalt_02']
UA = {'User-Agent': 'qrslb-scene-builder'}
OUT = sys.argv[1]

def get_json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA)))

def fetch(url, dest):
    if os.path.exists(dest):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dest + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(dest + '.part', dest)

def gltf(asset, res):
    files = get_json(f'https://api.polyhaven.com/files/{asset}')
    entry = files['gltf'][res]['gltf']
    base = os.path.join(OUT, asset)
    fetch(entry['url'], os.path.join(base, os.path.basename(entry['url'])))
    for rel, inc in entry.get('include', {}).items():
        fetch(inc['url'], os.path.join(base, rel))

credits = []
for a in MODELS:
    gltf(a, '1k'); credits.append(a); print('model', a, flush=True)
for a in TEXTURES:
    gltf(a, '2k'); credits.append(a); print('texture', a, flush=True)
for a in HDRIS:
    url = get_json(f'https://api.polyhaven.com/files/{a}')['hdri']['2k']['hdr']['url']
    fetch(url, os.path.join(OUT, 'hdri', os.path.basename(url))); credits.append(a); print('hdri', a, flush=True)
with open(os.path.join(OUT, 'SOURCES.txt'), 'w') as f:
    f.write('All assets from https://polyhaven.com, licensed CC0.\n' + '\n'.join(f'https://polyhaven.com/a/{c}' for c in credits) + '\n')
print('DONE')
