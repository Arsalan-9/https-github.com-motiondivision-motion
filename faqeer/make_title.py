#!/usr/bin/env python3
"""Title card for FAQEER KI SADA — 1080x1920."""
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

W, H = 1080, 1920
AMIRI = "faqeer/fonts/Amiri-Regular.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def ur(text):
    return get_display(arabic_reshaper.reshape(text))

# ---- background: deep warm terracotta-dark gradient with clay grain ----
img = Image.new("RGB", (W, H))
d = ImageDraw.Draw(img)
top = (38, 22, 16)
mid = (58, 34, 24)
bot = (24, 14, 10)
for y in range(H):
    t = y / H
    if t < 0.5:
        k = t / 0.5
        c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
    else:
        k = (t - 0.5) / 0.5
        c = tuple(int(mid[i] + (bot[i] - mid[i]) * k) for i in range(3))
    d.line([(0, y), (W, y)], fill=c)

# clay grain: modulate brightness with soft noise
rng = random.Random(7)
noise = Image.new("L", (W, H), 128)
nd = ImageDraw.Draw(noise)
for _ in range(70000):
    x, y = rng.randrange(W), rng.randrange(H)
    nd.point((x, y), fill=rng.randrange(112, 145))
noise = noise.filter(ImageFilter.GaussianBlur(0.8))
from PIL import ImageEnhance
img = ImageEnhance.Brightness(img).enhance(1.0)
bright = ImageEnhance.Brightness(img).enhance(1.14)
img = Image.composite(bright, img, noise.point(lambda p: abs(p - 128) * 6))

# soft warm radial glow center-upper
glow = Image.new("L", (W, H), 0)
gd = ImageDraw.Draw(glow)
cx, cy, r = W // 2, int(H * 0.44), 620
for i in range(r, 0, -6):
    a = int(34 * (1 - i / r) ** 2)
    gd.ellipse([cx - i, cy - i * 1.35, cx + i, cy + i * 1.35], fill=a)
glow = glow.filter(ImageFilter.GaussianBlur(60))
warm = Image.new("RGB", (W, H), (214, 138, 74))
img = Image.composite(warm, img, glow)

draw = ImageDraw.Draw(img)

# vignette
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
for i in range(300):
    a = int(120 * (i / 300) ** 2.2)
    vd.rectangle([i, i, W - i, H - i], outline=a)
vig = vig.filter(ImageFilter.GaussianBlur(120))
dark = Image.new("RGB", (W, H), (8, 4, 3))
img = Image.composite(dark, img, vig)
draw = ImageDraw.Draw(img)

CREAM = (238, 226, 205)
GOLD = (212, 175, 122)
MUT = (196, 180, 156)

f_title = ImageFont.truetype(AMIRI, 200)
f_sub = ImageFont.truetype(SERIF, 46)
f_tag_ur = ImageFont.truetype(AMIRI, 56)
f_tag_en = ImageFont.truetype(SERIF, 34)
f_credit = ImageFont.truetype(SERIF, 26)

def center_text(y, text, font, fill, tracking=0):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    x = (W - w) // 2 - bbox[0]
    draw.text((x, y), text, font=font, fill=fill)
    return bbox[3] - bbox[1]

def spaced(y, text, font, fill, spacing):
    widths = [draw.textbbox((0, 0), ch, font=font)[2] for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = (W - total) // 2
    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += cw + spacing
    return total

# ---- layout ----
# ornament rule
def rule(y, w=340):
    x0 = (W - w) // 2
    draw.line([(x0, y), (x0 + w, y)], fill=GOLD, width=2)
    draw.ellipse([W // 2 - 5, y - 5, W // 2 + 5, y + 5], fill=GOLD)

y = 560
center_text(y, ur("فقیر کی صدا"), f_title, CREAM)
y += 320
rule(y)
y += 46
spaced(y, "THE  CALL  OF  THE  FAQEER", f_sub, GOLD, 6)
y += 150
center_text(y, ur("دنیا اپنے کام میں مصروف تھی،"), f_tag_ur, MUT)
y += 88
center_text(y, ur("اور ایک فقیر دنیا کو جگانے نکلا تھا۔"), f_tag_ur, MUT)
y += 110
center_text(y, "The world was busy with its affairs,", f_tag_en, (160, 148, 128))
y += 48
center_text(y, "and a faqeer had come to awaken it.", f_tag_en, (160, 148, 128))
y += 330
rule(y, 240)
y += 42
spaced(y, "A  STOP-MOTION  CLAYMATION  SHORT", f_credit, (150, 134, 112), 5)

img.save("faqeer/title.png")
print("title card saved", img.size)
