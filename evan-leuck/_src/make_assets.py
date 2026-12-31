#!/usr/bin/env python3
"""Draws the share image (assets/img/og.jpg) shown when a page is posted or texted, and the site icons.
Run again if the name, role, area or the photo of Evan changes:  python3 _src/make_assets.py

The share image is a JPG on purpose: Facebook, LinkedIn, iMessage and the rest do not accept SVG or WebP.
Needs Pillow. The fonts and photos come from this site's own assets folder.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = Path(__file__).resolve().parent
ASSETS = SRC.parent / "assets"
IMG = ASSETS / "img"
site = json.loads((SRC / "data.json").read_text(encoding="utf-8"))["site"]

W, H = 1200, 630
SKY_TOP, SKY, SKY_DEEP = (219, 230, 244), (211, 223, 240), (180, 198, 223)
NAVY, INK_SOFT, FILM, AMBER, BLUE = (18, 29, 49), (59, 74, 99), (11, 17, 28), (233, 181, 75), (143, 176, 227)


def display(size):
    return ImageFont.truetype(str(ASSETS / "fonts" / "league-gothic-latin-400-normal.woff2"), size)


def text(size, weight):
    f = ImageFont.truetype(str(ASSETS / "fonts" / "source-sans-3-latin-wght-normal.woff2"), size)
    f.set_variation_by_axes([weight])
    return f


def soft(size, shape, color, alpha, blur):
    """One soft shape in one color. Only its transparency is blurred, so no grey ring appears around it."""
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).ellipse(shape, fill=alpha) if len(shape) == 4 else ImageDraw.Draw(mask).rectangle(shape[:4], fill=alpha)
    layer = Image.new("RGBA", size, color + (0,))
    layer.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)))
    return layer


def share_image():
    # The light table: a pale blue field, a little deeper toward the bottom.
    img = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        a, b, u = (SKY_TOP, SKY, t / 0.38) if t < 0.38 else (SKY, SKY_DEEP, (t - 0.38) / 0.62)
        img.putpixel((0, y), tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    img = img.resize((W, H)).convert("RGBA")

    # Evan on the right, with a soft light behind him.
    person = Image.open(IMG / "evan-leuck-hero-1100.webp").convert("RGBA")
    ph = 640
    person = person.resize((round(person.width * ph / person.height), ph), Image.LANCZOS)
    x0, y0 = W - person.width + 92, 46              # his far shoulder runs off the right edge
    img.alpha_composite(soft((W, H), [x0 - 110, y0 - 30, x0 + round(person.width * .86), y0 + ph - 40], (255, 255, 255), 175, 70))
    layer = Image.new("RGBA", (W, H + 80), (0, 0, 0, 0))
    layer.alpha_composite(person, (x0, y0))
    img.alpha_composite(layer.crop((0, 0, W, H)))

    # The film strip crosses in front of him. Its holes and gaps are cut out, so he shows through, as on the site.
    k = 3                                           # drawn three times larger, then reduced: smooth edges
    pitch, rail_t, rail_b, pic_h = 324, 32, 40, 143
    sw, sh = W + 260, rail_t + pic_h + rail_b
    strip = Image.new("RGBA", (sw * k, sh * k), FILM + (255,))
    cut = Image.new("L", strip.size, 255)
    c = ImageDraw.Draw(cut)
    c.rectangle([0, rail_t * k, sw * k, (rail_t + pic_h) * k], fill=0)
    for x in range(11, sw, 36):
        for y in (8, rail_t + pic_h + 6):
            c.rounded_rectangle([x * k, y * k, (x + 16) * k, (y + 17) * k], 4 * k, fill=0)
    strip.putalpha(cut)
    frames = ["photos/musician-acoustic-guitar-white-cowboy-hat-frame", "video/evantodd-salon-recruitment-video-640", "photos/two-graduates-diplomas-on-stage-frame",
              "photos/salon-interior-lit-mirrors-styling-chairs-frame", "photos/empire-state-building-at-night-moonlit-clouds-frame"]
    for i, name in enumerate(frames):
        pic = Image.open(IMG / f"{name}.webp").convert("RGB")
        w, h = (pitch - 8) * k, pic_h * k
        z = max(w / pic.width, h / pic.height)
        pic = pic.resize((round(pic.width * z), round(pic.height * z)), Image.LANCZOS)
        left, top = (pic.width - w) // 2, round((pic.height - h) * .4)
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], 3 * k, fill=255)
        strip.paste(pic.crop((left, top, left + w, top + h)), ((i * pitch - 40) * k, rail_t * k), mask)
    d = ImageDraw.Draw(strip)
    edge = text(9 * k, 700)
    for x in range(470, sw, 648):
        y = (sh - 13) * k
        d.text((x * k, y), "EVAN LEUCK", font=edge, fill=AMBER)
        d.polygon([((x + 66) * k, y + 5), ((x + 73) * k, y + 5 + 10), ((x + 66) * k, y + 5 + 20)], fill=AMBER)
        d.text(((x + 82) * k, y), "PHOTO AND VIDEO", font=edge, fill=AMBER)
    strip = strip.rotate(2.4, resample=Image.BICUBIC, expand=True)
    strip = strip.resize((round(strip.width / k), round(strip.height / k)), Image.LANCZOS)
    shadow = Image.new("RGBA", strip.size, NAVY + (0,))
    shadow.putalpha(strip.getchannel("A").point(lambda v: v * 110 // 255))
    shade = Image.new("RGBA", (strip.width + 120, strip.height + 120), NAVY + (0,))
    shade.paste(shadow, (60, 60))
    shade.putalpha(shade.getchannel("A").filter(ImageFilter.GaussianBlur(18)))
    full = Image.new("RGBA", (W + 400, H + 400), (0, 0, 0, 0))
    at = (-128 + 200, 398 + 200)
    full.alpha_composite(shade, (at[0] - 60, at[1] - 60 + 16))
    full.alpha_composite(strip, at)
    img.alpha_composite(full.crop((200, 200, 200 + W, 200 + H)))

    # Name, role and reach.
    d = ImageDraw.Draw(img)
    d.text((70, 52), site["name"].upper(), font=display(178), fill=NAVY)
    d.text((74, 238), site["role"], font=text(37, 600), fill=NAVY)
    d.text((74, 288), "Anywhere within three hours of Indianapolis", font=text(31, 400), fill=INK_SOFT)
    img.convert("RGB").save(IMG / "og.jpg", quality=86, optimize=True, progressive=True)
    print("wrote og.jpg", (IMG / "og.jpg").stat().st_size // 1024, "KB")


def icon(size, square=False):
    """The film frame from favicon.svg, drawn as a picture for phones and older browsers."""
    k = 8
    n = size * k / 64
    im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def box(x, y, w, h, r, fill):
        d.rounded_rectangle([x * n, y * n, (x + w) * n - 1, (y + h) * n - 1], r * n, fill=fill)

    if square:
        d.rectangle([0, 0, *im.size], fill=NAVY)     # phones round the corners themselves
    else:
        box(0, 0, 64, 64, 14, NAVY)
    box(7, 13, 50, 38, 5, SKY)
    for x in (12, 23, 35, 46):
        box(x, 17, 6, 4, 1.2, NAVY)
        box(x, 43, 6, 4, 1.2, NAVY)
    box(12, 24, 40, 16, 2, NAVY)
    d.ellipse([17 * n, 27 * n, 27 * n, 37 * n], fill=BLUE)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    share_image()
    icon(96).save(IMG / "icon-96.png", optimize=True)
    icon(180, square=True).convert("RGB").save(IMG / "apple-touch-icon.png", optimize=True)
    icon(192, square=True).convert("RGB").save(IMG / "icon-192.png", optimize=True)
    icon(512, square=True).convert("RGB").save(IMG / "icon-512.png", optimize=True)
    (ASSETS / "site.webmanifest").write_text(json.dumps({
        "name": "Evan Leuck, Photographer and Videographer", "short_name": "Evan Leuck", "start_url": "../", "scope": "../", "display": "browser",
        "background_color": "#d3dff0", "theme_color": "#d3dff0",
        "icons": [{"src": "img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=2) + "\n", encoding="utf-8")
    print("wrote icons and site.webmanifest")
