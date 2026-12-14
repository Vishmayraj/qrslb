"""Pack rendered life layers for the page, and write frontend/static/life/life.json:
each layer as a VP9 WebM with alpha at the full 24 fps (encoded by Blender's own FFmpeg, see encode_webm.py), and as an
animated WebP at 12 fps for browsers that can't play transparent VP9 (Safari).
py -3.11 -I pack_life.py <renders/life dir> <frontend/static/life dir> [name ...]
Walkers get the street's haze back (they were rendered without the fog volume): further away, foggier."""
import sys, os, json, glob, math, shutil, subprocess, tempfile
import numpy as np
from PIL import Image

SRC, DST = sys.argv[1], sys.argv[2]
ONLY = set(sys.argv[3:])
BLENDER = r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
TMP = tempfile.mkdtemp(prefix='qrslb_pack_')
JOBS = []
os.makedirs(DST, exist_ok=True)
PLATE = os.path.join(os.path.dirname(os.path.dirname(SRC.rstrip('/\\'))), 'renders', 'plate_on.png')
DENSITY = 0.016                                          # the haze volume's density, per metre

fog = None
if os.path.exists(PLATE):
    p = np.asarray(Image.open(PLATE).convert('RGB'), dtype=np.float32)
    h, w, _ = p.shape
    fog = np.median(p[int(h * .55):int(h * .66), int(w * .44):int(w * .56)].reshape(-1, 3), axis=0)
print("FOG", fog)


def feathered(im, px):
    """An opaque patch of the plate, its edges fading out so no seam shows."""
    w, h = im.size
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / px; y = np.minimum(np.arange(h), np.arange(h)[::-1]) / px
    a = np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)
    a = a * a * (3 - 2 * a)
    im = im.convert('RGBA'); im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im


def pack(frames, meta, name, depths=None):
    ims = [Image.open(f).convert('RGBA') for f in frames]
    if meta.get('feather'):
        ims = [feathered(im, meta['feather']) for im in ims]
    W, H = ims[0].size
    box = None                                           # the union of what is ever drawn
    for im in ims:
        b = im.getchannel('A').point(lambda a: 255 if a > 6 else 0).getbbox()
        if b: box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    if box is None: return None
    out = []
    for i, im in enumerate(ims):
        im = im.crop(box)
        if depths is not None and fog is not None:
            a = np.asarray(im, dtype=np.float32)
            t = math.exp(-DENSITY * max(0.0, depths[i] - 2.0))
            a[..., :3] = a[..., :3] * t + fog * (1 - t)
            im = Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
        out.append(im)
    if (box[2] - box[0]) % 2: box = (box[0], box[1], box[2] + 1, box[3])   # VP9 wants even sizes
    if (box[3] - box[1]) % 2: box = (box[0], box[1], box[2], box[3] + 1)
    out = [im if im.size == (box[2] - box[0], box[3] - box[1]) else im.crop((0, 0, box[2] - box[0], box[3] - box[1])) for im in out]
    x, y, rw, rh = meta['rect']                          # % of the plate; narrow to the box
    rect = [x + box[0] / W * rw, y + box[1] / H * rh, (box[2] - box[0]) / W * rw, (box[3] - box[1]) / H * rh]
    fps = meta['fps']
    long_ = len(out) > 300                               # a walk across the whole street: fogged and blurred, so lighter
    # the video: every frame, through Blender's FFmpeg (queued, encoded together at the end)
    d = os.path.join(TMP, name); os.makedirs(d, exist_ok=True)
    pngs = []
    for i, im in enumerate(out):
        f = os.path.join(d, f"{i:04d}.png"); im.save(f, compress_level=1); pngs.append(f.replace('\\', '/'))
    JOBS.append(dict(frames=pngs, out=os.path.abspath(os.path.join(DST, name + '.webm')).replace('\\', '/'), fps=fps,
                     crf=meta.get('crf', 'LOW' if long_ else 'MEDIUM')))
    # the fallback: half the frames (a third for the long walks), lighter
    step = (3 if long_ else 2) if fps >= 24 else 1
    lite = out[::step]
    path = os.path.join(DST, name + '.webp')
    dur = int(1000 * step / fps)
    lite[0].save(path, save_all=True, append_images=lite[1:], duration=dur, loop=0, quality=45 if long_ else 55, method=6, alpha_quality=50,
                 lossless=False, allow_mixed=True)
    print("PACKED", name, len(out), out[0].size, f"webp {os.path.getsize(path) / 1024:.0f} KB")
    return dict(src=f"/static/life/{name}.webp", webm=f"/static/life/{name}.webm", rect=[round(v, 3) for v in rect],
                ms=round(len(out) * 1000 / fps))


life = {'walkers': [], 'loops': []}
old = os.path.join(DST, 'life.json')
if os.path.exists(old):
    life = json.load(open(old))
for mf in sorted(glob.glob(os.path.join(SRC, '*.json'))):
    meta = json.load(open(mf)); name = os.path.splitext(os.path.basename(mf))[0]
    frames = sorted(glob.glob(os.path.join(SRC, f"{name}_[0-9][0-9][0-9][0-9].png")))
    if not frames or (ONLY and name not in ONLY): continue
    if meta.get('sky'):                                  # things that pass overhead now and then
        e = pack(frames, meta, name, meta.get('depth'))
        if e:
            e['name'] = name
            life['sky'] = [k for k in life.get('sky', []) if k.get('name') != name] + [e]
    elif 'who' in meta:
        e = pack(frames, meta, name, meta.get('depth'))
        if e:
            e['who'] = name
            life['walkers'] = [w for w in life['walkers'] if w.get('who') != name] + [e]
    else:
        e = pack(frames, meta, name)
        if e:
            e['name'] = name
            life['loops'] = [l for l in life['loops'] if l.get('name') != name] + [e]
ORDER = ['stall', 'hover', 'sphynx', 'black']                  # back to front: opaque patches first
life['loops'].sort(key=lambda l: ORDER.index(l['name']) if l['name'] in ORDER else len(ORDER))
gl = os.path.join(SRC, 'glass_layers.json')                   # the glass and the spot it leaves
if os.path.exists(gl):
    g = json.load(open(gl))
    off = feathered(Image.open(os.path.join(SRC, 'glass_off.png')), 6)
    off.save(os.path.join(DST, 'glass_off.webp'), quality=88)
    Image.open(os.path.join(SRC, 'glass_on.png')).convert('RGBA').save(os.path.join(DST, 'glass_on.webp'), quality=90)
    life['glass'] = dict(off='/static/life/glass_off.webp', on='/static/life/glass_on.webp', rect=[round(v, 3) for v in g['rect']])
    print("GLASS packed", life['glass']['rect'])
if JOBS:
    jf = os.path.join(TMP, 'jobs.json'); json.dump(JOBS, open(jf, 'w'))
    res = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'encode_webm.py'), '--', jf],
                         capture_output=True, text=True)
    for line in res.stdout.splitlines():
        if line.startswith('WEBM'): print(line)
    if res.returncode: print(res.stdout[-2000:], res.stderr[-2000:]); sys.exit('encode failed')
shutil.rmtree(TMP, ignore_errors=True)
json.dump(life, open(old, 'w'), indent=1)
print("LIFE", len(life['walkers']), "walkers,", len(life['loops']), "loops,", len(life.get('sky', [])), "overhead")
