#!/usr/bin/env python3
"""Draws the share image (assets/img/og.png) shown when a page is posted or texted.
Run again if the name, role, area or the hero photo changes:  python3 _src/make_assets.py

It stays a PNG on purpose: Facebook, LinkedIn, iMessage and the rest do not accept SVG share images.
Needs Pillow. The fonts and the photo come from this site's own assets folder.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = Path(__file__).resolve().parent
ASSETS = SRC.parent / "assets"
site = json.loads((SRC / "data.json").read_text(encoding="utf-8"))["site"]

W, H = 1200, 630
SKY_TOP, SKY, SKY_DEEP = (219, 230, 244), (211, 223, 240), (180, 198, 223)
NAVY, INK_SOFT, FILM, PERF, AMBER = (18, 29, 49), (59, 74, 99), (11, 17, 28), (211, 223, 240), (233, 181, 75)


def display(size):
    return ImageFont.truetype(str(ASSETS / "fonts" / "league-gothic-latin-400-normal.woff2"), size)


def text(size, weight):
    f = ImageFont.truetype(str(ASSETS / "fonts" / "source-sans-3-latin-wght-normal.woff2"), size)
    f.set_variation_by_axes([weight])
    return f


# The light table: a pale blue field, a little deeper toward the bottom.
img = Image.new("RGB", (W, H), SKY)
px = img.load()
for y in range(H):
    t = y / (H - 1)
    a, b, u = (SKY_TOP, SKY, t / 0.38) if t < 0.38 else (SKY, SKY_DEEP, (t - 0.38) / 0.62)
    row = tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3))
    for x in range(W):
        px[x, y] = row
img = img.convert("RGBA")

# Evan on the right, with a soft light behind him.
person = Image.open(ASSETS / "img" / "evan-leuck-hero-1100.webp").convert("RGBA")
ph = 610
person = person.resize((round(person.width * ph / person.height), ph), Image.LANCZOS)
px0, py0 = W - person.width + 58, 62          # his far shoulder runs off the right edge
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse([px0 - 90, py0 - 10, px0 + person.width * 0.8, py0 + ph - 40], fill=(255, 255, 255, 150))
img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(70)))
img.alpha_composite(person, (px0, py0))

# The film strip crosses in front of him, as it does on the site.
SW, SH = W + 240, 168
strip = Image.new("RGBA", (SW, SH), FILM + (255,))
sd = ImageDraw.Draw(strip)
for x in range(10, SW, 36):
    sd.rounded_rectangle([x, 10, x + 16, 20], 3, fill=PERF + (235,))
    sd.rounded_rectangle([x, 128, x + 16, 138], 3, fill=PERF + (235,))
for i, x in enumerate(range(8, SW, 218)):
    shade = (26 + (i % 3) * 7, 37 + (i % 3) * 8, 58 + (i % 3) * 10)
    sd.rounded_rectangle([x, 30, x + 210, 120], 3, fill=shade + (255,))
edge = text(11, 700)
for x in range(12, SW, 324):
    sd.text((x, 146), "EVAN LEUCK", font=edge, fill=AMBER + (230,))
    sd.polygon([(x + 86, 148), (x + 93, 152), (x + 86, 156)], fill=AMBER + (230,))
    sd.text((x + 104, 146), "PHOTO AND VIDEO", font=edge, fill=AMBER + (230,))
shadow = Image.new("RGBA", (SW, SH + 80), (0, 0, 0, 0))
ImageDraw.Draw(shadow).rectangle([0, 30, SW, SH + 20], fill=NAVY + (95,))
shadow = shadow.filter(ImageFilter.GaussianBlur(22)).rotate(2.4, resample=Image.BICUBIC, expand=True)
img.alpha_composite(shadow, (-120, 448))
strip = strip.rotate(2.4, resample=Image.BICUBIC, expand=True)
img.alpha_composite(strip, (-120, 440))

# Name and role.
d = ImageDraw.Draw(img)
d.text((72, 70), site["name"].upper(), font=display(190), fill=NAVY)
d.text((76, 268), site["role"], font=text(39, 600), fill=NAVY)
d.text((76, 322), "Based in " + site["area"], font=text(34, 400), fill=INK_SOFT)

(ASSETS / "img").mkdir(parents=True, exist_ok=True)
img.convert("RGB").save(ASSETS / "img" / "og.png", optimize=True)
print("wrote", ASSETS / "img" / "og.png")
