"""The same regime art, in English: what the magnifying glass shows. Same file names and sizes as art/regime.
py -3.11 -I gen_en.py <out_dir>"""
import sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
FONTS = r"C:/Projects/QRSLB/art/fonts"
def f(name, size): return ImageFont.truetype(f"{FONTS}/{name}", size)
GOTH = 'ZenKakuGothicNew-Black.ttf'; DELA = 'DelaGothicOne-Regular.ttf'


def fit(d, xy, s, face, size, max_w, fill, anchor='la'):
    """Draw s at the largest size up to `size` that fits in max_w."""
    while size > 8 and d.textlength(s, font=f(face, size)) > max_w: size -= 2
    d.text(xy, s, font=f(face, size), fill=fill, anchor=anchor)
    return size


def lines(d, x, y, rows, face, size, max_w, fill, gap=1.12):
    """Several lines at one shared size, the largest that fits them all."""
    while size > 8 and max(d.textlength(r, font=f(face, size)) for r in rows) > max_w: size -= 2
    for r in rows:
        col = fill(r) if callable(fill) else fill
        d.text((x, y), r, font=f(face, size), fill=col); y += int(size * gap)
    return y


def eye(d, cx, cy, r, col, w):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
    ew, eh = r * 0.78, r * 0.42
    top = [(cx + ew * math.cos(t), cy - eh * math.sin(t)) for t in [i * math.pi / 40 for i in range(41)]]
    bot = [(cx + ew * math.cos(t), cy + eh * math.sin(t)) for t in [i * math.pi / 40 for i in range(41)]]
    d.line(top, fill=col, width=w); d.line(bot, fill=col, width=w)
    d.ellipse([cx - eh * .78, cy - eh * .78, cx + eh * .78, cy + eh * .78], outline=col, width=w)
    d.ellipse([cx - eh * .32, cy - eh * .32, cx + eh * .32, cy + eh * .32], fill=col)


def scan(img, strength=38):
    d = ImageDraw.Draw(img, 'RGBA')
    for y in range(0, img.height, 4):
        d.line([(0, y), (img.width, y)], fill=(0, 0, 0, strength))
    return Image.blend(img, img.filter(ImageFilter.GaussianBlur(6)), 0.25)


BG = (6, 14, 34); INK = (205, 232, 255); RED = (255, 40, 40)
BUREAU = "BUREAU OF CIVIC SAFETY"

# ---- the Bureau's screens
im = Image.new('RGB', (1600, 900), BG); d = ImageDraw.Draw(im)
eye(d, 470, 450, 300, INK, 16)
lines(d, 860, 280, ["WE ARE", "WATCHING", "OVER YOU."], DELA, 130, 700, INK, 1.08)
fit(d, (866, 700), BUREAU, GOTH, 46, 700, (120, 160, 210))
d.rectangle([0, 860, 1600, 900], fill=RED)
fit(d, (24, 864), "VIOLATIONS REPORTED TODAY: 1,204  ·  REPORTING IS MANDATORY  ·  CURFEW FROM 23:00", GOTH, 30, 1550, (255, 235, 235))
scan(im).save(f"{out}/screen_eye.png")

im = Image.new('RGB', (600, 1400), BG); d = ImageDraw.Draw(im)
eye(d, 300, 230, 160, INK, 10)
y = lines(d, 60, 470, ["A QUIET", "STREET", "IS A"], DELA, 110, 480, INK, 1.1)
lines(d, 60, y + 30, ["SAFE", "STREET."], DELA, 120, 480, (255, 90, 90), 1.1)
scan(im).save(f"{out}/screen_quiet.png")

im = Image.new('RGB', (2000, 360), (150, 8, 12)); d = ImageDraw.Draw(im)
eye(d, 180, 180, 130, (255, 230, 230), 9)
fit(d, (360, 50), "CARRY YOUR CITIZEN NUMBER AT ALL TIMES", DELA, 110, 1580, (255, 240, 240))
fit(d, (370, 230), "CURFEW 23:00 — 05:00  ·  NO MORE THAN THREE MAY GATHER", GOTH, 64, 1580, (255, 200, 200))
scan(im, 30).save(f"{out}/screen_curfew.png")

im = Image.new('RGB', (700, 1000), (226, 222, 210)); d = ImageDraw.Draw(im)
d.rectangle([20, 20, 680, 980], outline=(30, 30, 30), width=6)
eye(d, 350, 170, 110, (30, 30, 30), 8)
fit(d, (90, 320), "NOTICE", DELA, 120, 520, (20, 20, 20))
lines(d, 80, 500, ["Unauthorised posters will", "be removed on sight, and", "whoever put them up", "must be reported.", "", "BEWARE OF CAT DRAWINGS.", "", "Bureau of Civic Safety"], GOTH, 50, 540,
      lambda r: (170, 10, 10) if r.startswith("BEWARE") else (25, 25, 25), 1.25)
im.save(f"{out}/notice.png")

# ---- the approved companies
im = Image.new('RGB', (1000, 1360), (238, 240, 236)); d = ImageDraw.Draw(im)
d.ellipse([300, 300, 700, 700], fill=(30, 34, 40)); d.ellipse([360, 360, 640, 640], outline=(120, 200, 255), width=14)
d.arc([420, 420, 580, 580], 200, 520, fill=(120, 200, 255), width=14)
for r in (260, 330, 400): d.arc([500 - r, 500 - r, 500 + r, 500 + r], -40, 40, fill=(30, 34, 40), width=10)
lines(d, 80, 820, ["Your home", "is listening to you."], DELA, 86, 840, (25, 25, 30), 1.2)
d.rectangle([0, 1180, 1000, 1360], fill=(20, 60, 140)); fit(d, (80, 1215), "ANNEI ELECTRIC", DELA, 80, 840, (255, 255, 255))
im.save(f"{out}/ad_annei.png")

im = Image.new('RGB', (900, 2400), (255, 214, 40)); d = ImageDraw.Draw(im)
d.rounded_rectangle([300, 300, 600, 1000], 60, fill=(255, 255, 255))
d.rectangle([370, 200, 530, 320], fill=(255, 255, 255)); d.rectangle([360, 170, 540, 215], fill=(200, 30, 40))
fit(d, (450, 620), "MILK", DELA, 110, 260, (200, 30, 40), 'mm')
lines(d, 90, 1150, ["A", "CORRECT", "MORNING."], DELA, 170, 720, (40, 30, 10), 1.15)
d.rectangle([0, 2140, 900, 2400], fill=(200, 30, 40)); fit(d, (90, 2190), "HIKARI DAIRY", DELA, 130, 720, (255, 255, 255))
im.save(f"{out}/ad_hikari.png")

im = Image.new('RGB', (2400, 1200), (8, 120, 110)); d = ImageDraw.Draw(im)
d.rounded_rectangle([160, 200, 640, 1000], 70, fill=(240, 250, 248)); d.rounded_rectangle([200, 280, 600, 860], 20, fill=(8, 60, 56))
d.ellipse([370, 900, 430, 960], fill=(8, 120, 110))
for r in (90, 150, 210): d.arc([400 - r, 560 - r, 400 + r, 560 + r], -50, 50, fill=(120, 255, 220), width=18)
lines(d, 800, 290, ["Every call", "is heard."], DELA, 200, 1500, (255, 255, 255), 1.05)
fit(d, (810, 820), "WAKO TELECOM", GOTH, 90, 1500, (170, 255, 230))
fit(d, (810, 960), "For your safety, every word is kept.", GOTH, 60, 1500, (120, 210, 190))
im.save(f"{out}/ad_wako.png")

im = Image.new('RGB', (1000, 1360), (20, 16, 14)); d = ImageDraw.Draw(im)
d.polygon([(500, 120), (560, 300), (750, 300), (600, 410), (660, 600), (500, 480), (340, 600), (400, 410), (250, 300), (440, 300)], fill=(230, 180, 60))
d.rounded_rectangle([400, 640, 600, 1120], 30, fill=(200, 210, 200)); d.rectangle([450, 560, 550, 660], fill=(200, 210, 200))
d.rectangle([410, 820, 590, 980], fill=(150, 20, 20)); fit(d, (500, 900), "GAISEN", DELA, 44, 160, (240, 220, 160), 'mm')
lines(d, 60, 650, ["THE", "TASTE", "OF", "VICTORY."], DELA, 84, 320, (240, 220, 160), 1.15)
fit(d, (620, 1200), "GAISEN SHOCHU", GOTH, 60, 360, (230, 180, 60))
im.save(f"{out}/ad_gaisen.png")

im = Image.new('RGB', (600, 1000), (255, 255, 255)); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 80, 450, 560], 40, outline=(20, 20, 20), width=14)
d.ellipse([230, 200, 370, 340], fill=(240, 70, 50)); d.text((300, 270), "!", font=f(DELA, 80), fill=(255, 255, 255), anchor='mm')
d.rounded_rectangle([200, 400, 400, 480], 20, fill=(240, 70, 50)); fit(d, (300, 440), "REPORT", DELA, 44, 180, (255, 255, 255), 'mm')
fit(d, (60, 620), "Keep an eye on", DELA, 66, 480, (20, 20, 20))
fit(d, (60, 710), "your neighbour.", DELA, 80, 480, (240, 70, 50))
fit(d, (60, 880), "TONARI APP", GOTH, 50, 480, (20, 20, 20))
im.save(f"{out}/ad_tonari.png")

im = Image.new('RGB', (1000, 1360), (226, 240, 236)); d = ImageDraw.Draw(im)
d.ellipse([330, 180, 670, 520], fill=(255, 255, 255), outline=(40, 150, 130), width=14)
d.rounded_rectangle([420, 290, 580, 410], 60, fill=(40, 150, 130))
lines(d, 90, 620, ["Peaceful sleep is", "a citizen's duty."], DELA, 92, 820, (20, 60, 55), 1.25)
fit(d, (90, 960), "Sleep tablets · calming tonic", GOTH, 54, 820, (60, 110, 100))
d.rectangle([0, 1180, 1000, 1360], fill=(40, 150, 130)); fit(d, (80, 1215), "KŌFUKU PHARMA", DELA, 80, 840, (255, 255, 255))
im.save(f"{out}/ad_kofuku.png")

im = Image.new('RGB', (2400, 1200), (20, 110, 60)); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 330, 750, 700], 120, fill=(235, 245, 238)); d.rectangle([250, 400, 650, 540], fill=(30, 40, 45))
d.ellipse([220, 640, 360, 780], fill=(30, 30, 30)); d.ellipse([540, 640, 680, 780], fill=(30, 30, 30))
lines(d, 880, 280, ["Your destination has", "already been decided."], DELA, 130, 1440, (255, 255, 255), 1.3)
fit(d, (890, 850), "MIDORI TRANSIT · AUTOMATED COMMUTER PODS", GOTH, 80, 1440, (180, 240, 200))
im.save(f"{out}/ad_midori.png")

# ---- notices, stickers, cards
def closed(path, reason):
    im = Image.new('RGB', (600, 800), (232, 228, 216)); d = ImageDraw.Draw(im)
    d.rectangle([14, 14, 586, 786], outline=(170, 10, 10), width=8)
    fit(d, (60, 70), "CLOSED", DELA, 120, 480, (170, 10, 10))
    fit(d, (64, 210), "BY ORDER", DELA, 60, 480, (170, 10, 10))
    lines(d, 60, 330, ["This business has been", "suspended by order of the", "Bureau of Civic Safety", ""] + reason, GOTH, 40, 480, (25, 25, 25), 1.3)
    im.save(path)
closed(f"{out}/notice_closed.png", ["for an unauthorised", "gathering."])
closed(f"{out}/notice_closed_fortune.png", ["for unauthorised prediction", "of the future and incitement", "of anxiety."])

im = Image.new('RGB', (500, 900), (240, 244, 248)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 500, 130], fill=(200, 30, 40)); fit(d, (40, 30), "HIKARI", DELA, 80, 420, (255, 255, 255))
cols = [(200, 30, 40), (30, 90, 200), (240, 190, 30), (20, 150, 90), (250, 250, 250), (30, 30, 30), (250, 120, 30)]
for r in range(4):
    for c in range(5):
        x = 30 + c * 92; y = 160 + r * 150
        d.rounded_rectangle([x, y, x + 64, y + 100], 12, fill=cols[(r * 5 + c * 3) % len(cols)], outline=(150, 150, 150), width=2)
        d.rectangle([x, y + 108, x + 64, y + 128], fill=(20, 20, 20)); d.text((x + 6, y + 108), "¥120", font=f(GOTH, 16), fill=(120, 255, 120))
d.rectangle([40, 790, 460, 870], fill=(30, 30, 34))
im.save(f"{out}/vend_front.png")

im = Image.new('RGB', (1200, 800), (222, 216, 200)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 1200, 150], fill=(150, 10, 12)); fit(d, (50, 24), "WANTED", DELA, 104, 470, (255, 240, 230))
fit(d, (560, 56), "If you see them, report them at once.", GOTH, 40, 600, (255, 225, 220))
for i, (cap, fee) in enumerate([("Unauthorised gathering", "¥300,000"), ("Illegal communication", "¥500,000"), ("The one who draws the cats", "¥1,000,000")]):
    x = 70 + i * 380
    d.rectangle([x, 200, x + 300, 560], fill=(60, 60, 64))
    if i < 2:
        d.ellipse([x + 95, 250, x + 205, 370], fill=(30, 30, 32)); d.rounded_rectangle([x + 55, 380, x + 245, 560], 60, fill=(30, 30, 32))
    else:
        d.text((x + 105, 270), "?", font=f(DELA, 200), fill=(230, 230, 230))
    fit(d, (x, 585), cap, GOTH, 40, 330, (25, 25, 25))
    fit(d, (x, 650), "Reward " + fee, GOTH, 38, 330, (150, 10, 12))
fit(d, (60, 730), "Bureau of Civic Safety", GOTH, 40, 900, (60, 60, 60))
im.save(f"{out}/wanted.png")

im = Image.new('RGB', (900, 300), (180, 10, 14)); d = ImageDraw.Draw(im)
fit(d, (60, 50), "CHECKPOINT", DELA, 120, 560, (255, 255, 255))
lines(d, 640, 100, ["Show your", "citizen", "number."], GOTH, 50, 240, (255, 220, 220), 1.15)
im.save(f"{out}/checkpoint.png")

im = Image.new('RGB', (500, 260), (236, 228, 205)); d = ImageDraw.Draw(im)
fit(d, (30, 40), "OLD HANDSETS", GOTH, 70, 440, (30, 30, 30)); fit(d, (30, 150), "No network  ¥500", GOTH, 56, 440, (140, 20, 20))
im.save(f"{out}/pawn_card.png")

im = Image.new('RGB', (400, 160), (180, 12, 16)); d = ImageDraw.Draw(im)
fit(d, (20, 22), "CASH USE IS", DELA, 56, 360, (255, 255, 255)); fit(d, (20, 90), "RECORDED", DELA, 56, 360, (255, 225, 225))
im.save(f"{out}/cash_sticker.png")

# the torn cat posters are already in English ("Whis…"): copy them as they are
src = os.path.join(os.path.dirname(out.rstrip('/\\')), 'regime')
for k in range(3):
    Image.open(f"{src}/torn_{k}.png").save(f"{out}/torn_{k}.png")
print("en ok", len(os.listdir(out)))
