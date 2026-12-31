#!/usr/bin/env python3
"""Draws the share image (assets/img/og.png) used when a page is posted or texted.
Run again if the name, role or area changes:  python3 _src/make_assets.py
Needs Pillow and the Source Sans 3 font installed on the machine that runs it."""
import glob
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "assets" / "img"
site = json.loads((SRC / "data.json").read_text(encoding="utf-8"))["site"]

W, H = 1200, 630
ROOM, ROSE, VIOLET, WHITE, PALE = (28, 23, 29), (201, 107, 128), (84, 82, 150), (255, 255, 255), (201, 207, 223)


def font(size, weight):
    paths = [p for p in glob.glob("/usr/share/fonts/**/SourceSans3*.ttf", recursive=True) if "Italic" not in p]
    f = ImageFont.truetype(paths[0], size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def glow(color, center, radius, strength):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = center
    d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=color + (int(255 * strength),))
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.45))


img = Image.new("RGBA", (W, H), ROOM + (255,))
img = Image.alpha_composite(img, glow(ROSE, (40, 700), 420, 0.75))
img = Image.alpha_composite(img, glow(VIOLET, (560, 760), 380, 0.6))

# A band of film across the bottom, like the one on the site.
strip = Image.new("RGBA", (W + 200, 150), (12, 10, 13, 255))
sd = ImageDraw.Draw(strip)
for x in range(10, W + 200, 36):
    sd.rounded_rectangle([x, 12, x + 16, 22], 3, fill=(240, 201, 210, 90))
    sd.rounded_rectangle([x, 128, x + 16, 138], 3, fill=(240, 201, 210, 90))
for i, x in enumerate(range(8, W + 200, 168)):
    shade = 38 + (i % 3) * 10
    sd.rounded_rectangle([x, 34, x + 160, 116], 3, fill=(shade + 8, shade, shade + 10, 255))
strip = strip.rotate(2.4, resample=Image.BICUBIC, expand=True)
img.alpha_composite(strip, (-100, 452))

d = ImageDraw.Draw(img)
d.text((80, 92), site["name"], font=font(132, 800), fill=WHITE)
d.text((84, 258), site["role"], font=font(50, 600), fill=PALE)
d.text((84, 326), "Based in " + site["area"], font=font(40, 400), fill=PALE)

OUT.mkdir(parents=True, exist_ok=True)
img.convert("RGB").save(OUT / "og.png", optimize=True)
print("wrote", OUT / "og.png")
