"""Ads for the regime's approved companies (all fictional, original art) + a closure notice + vending fronts.
py -3.11 -I gen_ads.py <out_dir>"""
import sys, os, math
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
FONTS = r"C:/Projects/QRSLB/art/fonts"
def f(name, size): return ImageFont.truetype(f"{FONTS}/{name}", size)
GOTH = 'ZenKakuGothicNew-Black.ttf'; DELA = 'DelaGothicOne-Regular.ttf'; ROUND = 'MPLUSRounded1c-ExtraBold.ttf'

def vtext(d, x, y, s, font, fill, step):
    for ch in s:
        d.text((x, y), ch, font=font, fill=fill); y += step

# 1. ANNEI ELECTRIC: a smart speaker shaped like an ear. "Your home is listening to you."
im = Image.new('RGB', (1000, 1360), (238, 240, 236)); d = ImageDraw.Draw(im)
d.ellipse([300, 300, 700, 700], fill=(30, 34, 40))
d.ellipse([360, 360, 640, 640], outline=(120, 200, 255), width=14)
d.arc([420, 420, 580, 580], 200, 520, fill=(120, 200, 255), width=14)
for r in (260, 330, 400):
    d.arc([500 - r, 500 - r, 500 + r, 500 + r], -40, 40, fill=(30, 34, 40), width=10)
d.text((80, 830), "あなたの家は、", font=f(DELA, 86), fill=(25, 25, 30))
d.text((80, 950), "あなたを聞いています。", font=f(DELA, 74), fill=(25, 25, 30))
d.rectangle([0, 1180, 1000, 1360], fill=(20, 60, 140))
d.text((80, 1215), "安寧電機  ANNEI", font=f(DELA, 80), fill=(255, 255, 255))
im.save(f"{out}/ad_annei.png")

# 2. HIKARI DAIRY: a milk bottle. "A correct morning."
im = Image.new('RGB', (900, 2400), (255, 214, 40)); d = ImageDraw.Draw(im)
d.rounded_rectangle([300, 300, 600, 1000], 60, fill=(255, 255, 255))
d.rectangle([370, 200, 530, 320], fill=(255, 255, 255)); d.rectangle([360, 170, 540, 215], fill=(200, 30, 40))
d.text((340, 560), "牛乳", font=f(DELA, 110), fill=(200, 30, 40))
vtext(d, 360, 1120, "正しい朝。", f(DELA, 170), (40, 30, 10), 190)
d.rectangle([0, 2140, 900, 2400], fill=(200, 30, 40))
d.text((90, 2190), "ヒカリ乳業", font=f(DELA, 130), fill=(255, 255, 255))
im.save(f"{out}/ad_hikari.png")

# 3. WAKO TELECOM: "Every call is heard." (wide billboard)
im = Image.new('RGB', (2400, 1200), (8, 120, 110)); d = ImageDraw.Draw(im)
d.rounded_rectangle([160, 200, 640, 1000], 70, fill=(240, 250, 248))
d.rounded_rectangle([200, 280, 600, 860], 20, fill=(8, 60, 56))
d.ellipse([370, 900, 430, 960], fill=(8, 120, 110))
for i, r in enumerate((90, 150, 210)):
    d.arc([400 - r, 560 - r, 400 + r, 560 + r], -50, 50, fill=(120, 255, 220), width=18)
d.text((800, 300), "すべての通話を、", font=f(DELA, 150), fill=(255, 255, 255))
d.text((800, 500), "聞いています。", font=f(DELA, 200), fill=(255, 255, 255))
d.text((810, 820), "和光通信  WAKO TELECOM", font=f(GOTH, 90), fill=(170, 255, 230))
d.text((810, 960), "あなたの安全のため、言葉はすべて保存されます", font=f(GOTH, 60), fill=(120, 210, 190))
im.save(f"{out}/ad_wako.png")

# 4. GAISEN shochu: "The taste of victory."
im = Image.new('RGB', (1000, 1360), (20, 16, 14)); d = ImageDraw.Draw(im)
d.polygon([(500, 120), (560, 300), (750, 300), (600, 410), (660, 600), (500, 480), (340, 600), (400, 410), (250, 300), (440, 300)], fill=(230, 180, 60))
d.rounded_rectangle([400, 640, 600, 1120], 30, fill=(200, 210, 200)); d.rectangle([450, 560, 550, 660], fill=(200, 210, 200))
d.rectangle([410, 820, 590, 980], fill=(150, 20, 20)); d.text((440, 840), "凱旋", font=f(DELA, 60), fill=(240, 220, 160))
vtext(d, 120, 660, "勝利の味", f(DELA, 120), (240, 220, 160), 130)
d.text((640, 1200), "焼酎 凱旋", font=f(GOTH, 70), fill=(230, 180, 60))
im.save(f"{out}/ad_gaisen.png")

# 5. TONARI app: "Look out for your neighbour." Report button.
im = Image.new('RGB', (600, 1000), (255, 255, 255)); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 80, 450, 560], 40, outline=(20, 20, 20), width=14)
d.ellipse([230, 200, 370, 340], fill=(240, 70, 50)); d.text((262, 228), "!", font=f(DELA, 80), fill=(255, 255, 255))
d.rounded_rectangle([200, 400, 400, 480], 20, fill=(240, 70, 50)); d.text((235, 410), "通報", font=f(DELA, 50), fill=(255, 255, 255))
d.text((60, 620), "となりの人を、", font=f(DELA, 66), fill=(20, 20, 20))
d.text((60, 710), "見守ろう。", font=f(DELA, 80), fill=(240, 70, 50))
d.text((60, 880), "隣組アプリ TONARI", font=f(GOTH, 50), fill=(20, 20, 20))
im.save(f"{out}/ad_tonari.png")

# 6. closure notice pasted on a shutter
im = Image.new('RGB', (600, 800), (232, 228, 216)); d = ImageDraw.Draw(im)
d.rectangle([14, 14, 586, 786], outline=(170, 10, 10), width=8)
d.text((70, 70), "営業停止", font=f(DELA, 110), fill=(170, 10, 10))
for i, t in enumerate(["本店は市民生活安全局の", "命令により営業を", "停止しました。", "", "無許可の集会のため。"]):
    d.text((60, 280 + i * 70), t, font=f(GOTH, 46), fill=(25, 25, 25))
im.save(f"{out}/notice_closed.png")

# 7. vending machine front: rows of cans, prices, brand band
im = Image.new('RGB', (500, 900), (240, 244, 248)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 500, 130], fill=(200, 30, 40)); d.text((40, 25), "ヒカリ", font=f(DELA, 80), fill=(255, 255, 255))
cols = [(200, 30, 40), (30, 90, 200), (240, 190, 30), (20, 150, 90), (250, 250, 250), (30, 30, 30), (250, 120, 30)]
for r in range(4):
    for c in range(5):
        x = 30 + c * 92; y = 160 + r * 150
        d.rounded_rectangle([x, y, x + 64, y + 100], 12, fill=cols[(r * 5 + c * 3) % len(cols)], outline=(150, 150, 150), width=2)
        d.rectangle([x, y + 108, x + 64, y + 128], fill=(20, 20, 20)); d.text((x + 6, y + 108), "¥120", font=f(GOTH, 16), fill=(120, 255, 120))
d.rectangle([40, 790, 460, 870], fill=(30, 30, 34))
im.save(f"{out}/vend_front.png")
print("ok", sorted(os.listdir(out)))

# 8. the Bureau's WANTED board: three faces, the last one only a question mark: whoever draws the cats
im = Image.new('RGB', (1200, 800), (222, 216, 200)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 1200, 150], fill=(150, 10, 12)); d.text((60, 20), "指名手配", font=f(DELA, 110), fill=(255, 240, 230))
d.text((560, 50), "見かけたら、すぐ通報。", font=f(GOTH, 60), fill=(255, 225, 220))
for i, cap in enumerate(["無許可集会", "不正通信", "猫の絵の作者"]):
    x = 70 + i * 380
    d.rectangle([x, 200, x + 300, 560], fill=(60, 60, 64))
    if i < 2:
        d.ellipse([x + 95, 250, x + 205, 370], fill=(30, 30, 32)); d.rounded_rectangle([x + 55, 380, x + 245, 560], 60, fill=(30, 30, 32))
    else:
        d.text((x + 105, 270), "?", font=f(DELA, 200), fill=(230, 230, 230))
    d.text((x, 580), cap, font=f(GOTH, 46), fill=(25, 25, 25))
    d.text((x, 650), "報奨金 ¥" + ["300,000", "500,000", "1,000,000"][i], font=f(GOTH, 38), fill=(150, 10, 12))
d.text((60, 730), "市民生活安全局", font=f(GOTH, 40), fill=(60, 60, 60))
im.save(f"{out}/wanted.png")

# 9. what is left of a cat poster after the Bureau tore it down: a strip of white paper, half a pixel cat
import random
rnd = random.Random(5)
for k in range(3):
    im = Image.new('RGBA', (500, 680), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0, 0), (500, 0)] + [(500 - rnd.randint(0, 160), y) for y in range(60, 680, 60)] + [(0, 680)]
    d.polygon(pts, fill=(246, 246, 244, 255))
    px = 18; ox, oy = 40 + k * 10, 260
    cat = ["..o.....o..", ".owo...owo.", ".owwooowwo.", "owwwwwwwwwo", "owwewwwewwo", "owwwwpwwwwo", ".owwwwwwwo.", "..ooooooo.."]
    for r, row in enumerate(cat):
        for c, ch in enumerate(row):
            if ch == '.': continue
            col = {'o': (12, 12, 16), 'w': (255, 255, 255), 'e': (12, 12, 16), 'p': (240, 40, 122)}[ch]
            if ox + c * px < 330 - k * 30:
                d.rectangle([ox + c * px, oy + r * px, ox + c * px + px - 1, oy + r * px + px - 1], fill=col + (255,))
    d.text((40, 60), "Whis", font=f(DELA, 90), fill=(12, 12, 16, 255))
    for _ in range(40):                                   # grime and glue
        x, y = rnd.randint(0, 480), rnd.randint(0, 660); d.point((x, y), fill=(120, 120, 110, 255))
    im.save(f"{out}/torn_{k}.png")

# 10. checkpoint sign
im = Image.new('RGB', (900, 300), (180, 10, 14)); d = ImageDraw.Draw(im)
d.text((70, 40), "検問中", font=f(DELA, 160), fill=(255, 255, 255))
d.text((560, 110), "市民番号を", font=f(GOTH, 56), fill=(255, 220, 220)); d.text((560, 180), "提示せよ", font=f(GOTH, 56), fill=(255, 220, 220))
im.save(f"{out}/checkpoint.png")
print("extra ok")

# 11. Kofuku Pharma: "Peaceful sleep is a citizen's duty."
im = Image.new('RGB', (1000, 1360), (226, 240, 236)); d = ImageDraw.Draw(im)
d.ellipse([330, 180, 670, 520], fill=(255, 255, 255), outline=(40, 150, 130), width=14)
d.rounded_rectangle([420, 290, 580, 410], 60, fill=(40, 150, 130))
d.text((90, 640), "穏やかな眠りは、", font=f(DELA, 92), fill=(20, 60, 55))
d.text((90, 770), "市民の務め。", font=f(DELA, 120), fill=(20, 60, 55))
d.text((90, 960), "睡眠補助錠 ・ 安定トニック", font=f(GOTH, 54), fill=(60, 110, 100))
d.rectangle([0, 1180, 1000, 1360], fill=(40, 150, 130)); d.text((80, 1215), "幸福製薬  KŌFUKU", font=f(DELA, 80), fill=(255, 255, 255))
im.save(f"{out}/ad_kofuku.png")

# 12. Midori Transit: "Your destination has already been decided."
im = Image.new('RGB', (2400, 1200), (20, 110, 60)); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 330, 750, 700], 120, fill=(235, 245, 238)); d.rectangle([250, 400, 650, 540], fill=(30, 40, 45))
d.ellipse([220, 640, 360, 780], fill=(30, 30, 30)); d.ellipse([540, 640, 680, 780], fill=(30, 30, 30))
d.text((880, 300), "目的地は、", font=f(DELA, 170), fill=(255, 255, 255))
d.text((880, 520), "すでに決まっています。", font=f(DELA, 130), fill=(255, 255, 255))
d.text((890, 850), "ミドリ交通 ・ 自動通勤ポッド", font=f(GOTH, 80), fill=(180, 240, 200))
im.save(f"{out}/ad_midori.png")

# 13. the pawnshop's card: "Legacy terminals — no network"
im = Image.new('RGB', (500, 260), (236, 228, 205)); d = ImageDraw.Draw(im)
d.text((30, 40), "旧型端末", font=f(GOTH, 80), fill=(30, 30, 30)); d.text((30, 150), "通信不可  ¥500", font=f(GOTH, 60), fill=(140, 20, 20))
im.save(f"{out}/pawn_card.png")

# 14. the sticker on every vending machine's coin slot
im = Image.new('RGB', (400, 160), (180, 12, 16)); d = ImageDraw.Draw(im)
d.text((20, 20), "現金使用は", font=f(DELA, 56), fill=(255, 255, 255)); d.text((20, 88), "記録されます", font=f(DELA, 50), fill=(255, 225, 225))
im.save(f"{out}/cash_sticker.png")

# 15. the fortune teller's closure notice: a different reason
im = Image.new('RGB', (600, 800), (232, 228, 216)); d = ImageDraw.Draw(im)
d.rectangle([14, 14, 586, 786], outline=(170, 10, 10), width=8)
d.text((70, 70), "営業停止", font=f(DELA, 110), fill=(170, 10, 10))
for i, t in enumerate(["本店は市民生活安全局の", "命令により営業を", "停止しました。", "", "無許可の未来予測", "および不安の扇動のため。"]):
    d.text((60, 280 + i * 70), t, font=f(GOTH, 46), fill=(25, 25, 25))
im.save(f"{out}/notice_closed_fortune.png")
print("more ok")
