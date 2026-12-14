"""Images for the regime's telescreens and notices (original art; Japanese slogans).
py -3.11 -I gen_regime.py <out_dir>"""
import sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
FONTS = r"C:/Projects/QRSLB/art/fonts"
def f(name, size): return ImageFont.truetype(f"{FONTS}/{name}", size)
GOTH = 'ZenKakuGothicNew-Black.ttf'; DELA = 'DelaGothicOne-Regular.ttf'

BG = (6, 14, 34); INK = (205, 232, 255); RED = (255, 40, 40)

def eye(d, cx, cy, r, col, w):
    """The Bureau's mark: an open eye inside a ring."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
    ew, eh = r * 0.78, r * 0.42
    pts_top = [(cx + ew * math.cos(t), cy - eh * math.sin(t)) for t in [i * math.pi / 40 for i in range(41)]]
    pts_bot = [(cx + ew * math.cos(t), cy + eh * math.sin(t)) for t in [i * math.pi / 40 for i in range(41)]]
    d.line(pts_top, fill=col, width=w); d.line(pts_bot, fill=col, width=w)
    d.ellipse([cx - eh * .78, cy - eh * .78, cx + eh * .78, cy + eh * .78], outline=col, width=w)
    d.ellipse([cx - eh * .32, cy - eh * .32, cx + eh * .32, cy + eh * .32], fill=col)

def scan(img, strength=38):
    d = ImageDraw.Draw(img, 'RGBA')
    for y in range(0, img.height, 4):
        d.line([(0, y), (img.width, y)], fill=(0, 0, 0, strength))
    glow = img.filter(ImageFilter.GaussianBlur(6))
    return Image.blend(img, glow, 0.25)

# 1. the big screen: the eye and "we are watching over you"
im = Image.new('RGB', (1600, 900), BG); d = ImageDraw.Draw(im)
eye(d, 470, 450, 300, INK, 16)
d.text((860, 300), "見守って", font=f(DELA, 150), fill=INK)
d.text((860, 470), "います。", font=f(DELA, 150), fill=INK)
d.text((866, 680), "市民生活安全局", font=f(GOTH, 52), fill=(120, 160, 210))
d.rectangle([0, 860, 1600, 900], fill=RED)
d.text((24, 862), "本日の違反報告 1,204件 ・ 通報は義務です ・ 夜間外出は23時まで", font=f(GOTH, 30), fill=(255, 235, 235))
scan(im).save(f"{out}/screen_eye.png")

# 2. vertical screen: "a quiet street is a safe street"
im = Image.new('RGB', (600, 1400), BG); d = ImageDraw.Draw(im)
eye(d, 300, 230, 160, INK, 10)
y = 470
for ch in "静かな街は":
    d.text((70, y), ch, font=f(DELA, 120), fill=INK); y += 130
y = 470
for ch in "安全な街":
    d.text((330, y + 60), ch, font=f(DELA, 120), fill=(255, 90, 90)); y += 130
scan(im).save(f"{out}/screen_quiet.png")

# 3. wide strip: citizen number + curfew, cold white on red
im = Image.new('RGB', (2000, 360), (150, 8, 12)); d = ImageDraw.Draw(im)
eye(d, 180, 180, 130, (255, 230, 230), 9)
d.text((360, 60), "市民番号を常に携帯せよ", font=f(DELA, 120), fill=(255, 240, 240))
d.text((370, 230), "外出禁止令 23:00 — 05:00 ・ 集会は三人まで", font=f(GOTH, 64), fill=(255, 200, 200))
scan(im, 30).save(f"{out}/screen_curfew.png")

# 4. paper notice on a wall (unlit print)
im = Image.new('RGB', (700, 1000), (226, 222, 210)); d = ImageDraw.Draw(im)
d.rectangle([20, 20, 680, 980], outline=(30, 30, 30), width=6)
eye(d, 350, 170, 110, (30, 30, 30), 8)
d.text((90, 320), "告 示", font=f(DELA, 120), fill=(20, 20, 20))
lines = ["無許可の掲示物は", "発見次第撤去し、", "掲示者を通報すること。", "", "猫の絵に注意。", "", "市民生活安全局"]
for i, t in enumerate(lines):
    d.text((80, 500 + i * 64), t, font=f(GOTH, 50), fill=(25, 25, 25) if t != "猫の絵に注意。" else (170, 10, 10))
im.save(f"{out}/notice.png")
print("ok", sorted(os.listdir(out)))
