"""The street as the magnifying glass sees it: the same scene with every sign, ad and notice in English.
blender -b art/street.blend --python render_en.py -- <out.png> [test]"""
import bpy, ast, os, sys, math, re
from mathutils import Vector

ART = r"C:/Projects/QRSLB/art"
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; TEST = len(args) > 1 and args[1] == 'test'

# the translations, read straight from the street script so there is one list
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_street.py'), encoding='utf-8').read()
EN = next(ast.literal_eval(n.value) for n in ast.parse(src).body
          if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'EN')

# 1. every regime picture swaps for its English twin
swapped = 0
for im in bpy.data.images:
    p = im.filepath.replace('\\', '/')
    if '/regime/' in p:
        en = p.replace('/regime/', '/regime_en/')
        if os.path.exists(bpy.path.abspath(en)):
            im.filepath = en; im.reload(); swapped += 1
print("IMAGES", swapped)


def sign_words(en):
    """What a shop would actually paint: the short name, no gloss in brackets."""
    s = re.split(r'\s*[\(\n]', en)[0].strip()
    return s.upper() if len(s) <= 16 else s


# 2. signs built one character per object (lanterns, noren, sidewalk boards): put the word back together,
#    then share its English out over the same pieces
bpy.context.view_layer.update()
singles = [o for o in bpy.data.objects if o.type == 'FONT' and len(o.data.body.strip()) == 1 and not o.data.body.isascii()]
used = set(); regrouped = 0
for o in singles:
    if o in used: continue
    base = o.name.split('.')[0]
    group = [o]; frontier = [o]
    while frontier:
        q = frontier.pop()
        for p in singles:
            if p in used or p in group or p.name.split('.')[0] != base: continue
            if (p.matrix_world.translation - q.matrix_world.translation).length < 1.2:
                group.append(p); frontier.append(p)
    used.update(group)
    pos = [g.matrix_world.translation for g in group]
    span = [max(v[i] for v in pos) - min(v[i] for v in pos) for i in range(3)]
    if span[2] >= max(span[0], span[1]):
        group.sort(key=lambda g: -g.matrix_world.translation.z)         # stacked top to bottom
    else:
        ax = 0 if span[0] > span[1] else 1                              # side by side: read in the order a viewer sees
        group.sort(key=lambda g: g.matrix_world.translation[ax] * (1 if ax == 1 else -1))
    word = ''.join(g.data.body for g in group)
    if len(group) < 2: continue                                         # a lone character: the main pass handles it
    hit = word if word in EN else next((k for k in sorted(EN, key=len) if k.startswith(word) and len(k) > len(word)), None)
    if not hit: continue
    en = re.split(r'\s*[\(\n]', EN[hit])[0].strip().upper()
    n = len(group); k_, chunks = len(en) / n, []
    for i in range(n): chunks.append(en[round(i * k_): round((i + 1) * k_)].strip() or '·')
    for g, c in zip(group, chunks):
        w0, h0 = g.dimensions.x, g.dimensions.y
        g.data.body = c
        bpy.context.view_layer.update()
        w1, h1 = g.dimensions.x, g.dimensions.y
        if w1 > 1e-4 and h1 > 1e-4 and w0 > 1e-4:
            kk = min(w0 * 1.6 / w1, h0 / h1)
            g.scale = (g.scale.x * kk, g.scale.y * kk, g.scale.z)
        g['en_done'] = True
    regrouped += 1
print("REGROUPED", regrouped)

# 3. every other 3D sign rewritten in English, fitted to the space the Japanese took
done, missing = 0, set()
for o in bpy.data.objects:
    if o.type != 'FONT' or o.get('en_done'): continue
    jp = o.data.body
    key = jp.replace('\n', '')
    if key not in EN:
        missing.add(key); continue
    w0, h0 = o.dimensions.x, o.dimensions.y
    if w0 < 1e-4 or h0 < 1e-4: continue
    tall = '\n' in jp and h0 > 1.6 * w0
    words = sign_words(EN[key])
    o.data.body = words
    o.data.space_line = 0.92
    if tall:                               # vertical signs: English runs sideways, top to bottom
        o.rotation_mode = 'XYZ'
        o.matrix_basis = o.matrix_basis @ __import__('mathutils').Matrix.Rotation(-math.pi / 2, 4, 'Z')
        box_w, box_h = h0, w0
    else:
        box_w, box_h = w0, h0
    bpy.context.view_layer.update()
    w1, h1 = o.dimensions.x, o.dimensions.y
    k = min(box_w / max(w1, 1e-4), box_h / max(h1, 1e-4))
    if not tall and ' ' in words and len(words) > 8:                    # two lines if that lets it be bigger
        cut = min((i for i, ch in enumerate(words) if ch == ' '), key=lambda i: abs(i - len(words) / 2))
        o.data.body = words[:cut] + '\n' + words[cut + 1:]
        bpy.context.view_layer.update()
        w2, h2 = o.dimensions.x, o.dimensions.y
        k2 = min(box_w * 1.15 / max(w2, 1e-4), box_h * 1.6 / max(h2, 1e-4))
        if k2 > k * 1.2: k = k2
        else: o.data.body = words
    k *= 0.92
    o.scale = (o.scale.x * k, o.scale.y * k, o.scale.z)
    done += 1
print("TEXTS", done, "untranslated", sorted(missing)[:30])

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = (1440, 900) if TEST else (2880, 1800)
sc.render.resolution_percentage = 100
sc.cycles.samples = 48 if TEST else 256
sc.cycles.use_denoising = True
st = sc.render.image_settings
if hasattr(st, 'media_type'): st.media_type = 'IMAGE'
st.file_format = 'PNG'; st.color_mode = 'RGB'; st.color_depth = '8'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU', e)
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
