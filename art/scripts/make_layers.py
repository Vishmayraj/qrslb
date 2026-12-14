"""Turn a render set (base.png, base_f1..3.png) into web layers:
static/street.webp (steady street) and static/glow_1..3.webp (each flicker group's own light, added on top).
py -3.11 -I make_layers.py <base.png> <static_dir> [width]"""
import sys, os, json, shutil
from PIL import Image, ImageChops

base_p, out = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
os.makedirs(out, exist_ok=True)
base = Image.open(base_p).convert('RGB')
h = round(base.height * width / base.width)
def fit(im): return im.resize((width, h), Image.LANCZOS) if im.width != width else im

fit(base).save(f'{out}/street.webp', quality=82, method=6)
sizes = {'street.webp': os.path.getsize(f'{out}/street.webp')}
for g in (1, 2, 3):
    split = base_p.replace('.png', f'_g{g}.png')       # already the group's own light (light-group split)
    if os.path.exists(split):
        d = Image.open(split).convert('RGB').point(lambda v: 0 if v < 4 else v)
    else:
        p = base_p.replace('.png', f'_f{g}.png')
        if not os.path.exists(p): continue
        d = ImageChops.subtract(Image.open(p).convert('RGB'), base)
        d = d.point(lambda v: 0 if v < 6 else v)      # drop denoiser speckle
    fit(d).save(f'{out}/glow_{g}.webp', quality=70, method=6)
    sizes[f'glow_{g}.webp'] = os.path.getsize(f'{out}/glow_{g}.webp')
quad = os.path.join(os.path.dirname(base_p), 'board_quad.json')
if os.path.exists(quad): shutil.copy(quad, f'{out}/board_quad.json')
labels = os.path.join(os.path.dirname(base_p), 'labels.json')
if os.path.exists(labels): shutil.copy(labels, f'{out}/labels.json')
print(json.dumps({k: f'{v // 1024} KB' for k, v in sizes.items()}))
