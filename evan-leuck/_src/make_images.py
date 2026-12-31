#!/usr/bin/env python3
"""Makes every web size of the photos and video stills from full-size originals.

    python3 _src/make_images.py <folder with the originals>

The folder holds one file per photo, named by its "id" in data.json (1ccb7ba5.jpg, bd2b1882.png ...), and a
"stills" folder inside it with one file per video, named by its YouTube id. When Evan sends better originals,
give each one the same name as the photo it replaces and run this again: names, sizes and pages all follow.

Writes
  assets/img/photos/<slug>.webp          the photo as shown on the pages and in the viewer (2000px at most)
  assets/img/photos/<slug>-frame.webp    a 3:2 crop for the film strip on the home page (and -frame-360.webp, for phones)
  assets/img/video/<slug>.jpg            the still at full size, for search engines and link previews
  assets/img/video/<slug>-1280/-640/-360.webp   the still as shown on the pages
  assets/img/video/<slug>-frame.webp     the same 3:2 crop for the film strip
and puts the real width and height of each file into data.json.

Every frame of the strip is the same size, 3:2, as on 35mm film. "strip_pos" in data.json moves the crop of one picture;
"strip_fill": true keeps the whole picture instead and carries its background on above it (for stills with words at the edges).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

SRC = Path(__file__).resolve().parent
IMG = SRC.parent / "assets" / "img"
DATA = SRC / "data.json"
FRAME = 3 / 2                   # every frame of the strip, whatever the shape of the photo


def find(folder, name):
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".JPG", ".PNG"):
        if (folder / (name + ext)).exists():
            return ImageOps.exif_transpose(Image.open(folder / (name + ext))).convert("RGB")
    return None


def crop_to(im, ratio, pos):
    """Crops to a shape, keeping the point the photo is centred on (its "pos" in data.json) in view."""
    px, py = (float(p.strip("%")) / 100 for p in pos.split())
    w, h = im.size
    if w / h > ratio:
        cw = round(h * ratio); x = round((w - cw) * px); return im.crop((x, 0, x + cw, h))
    ch = round(w / ratio); y = round((h - ch) * py); return im.crop((0, y, w, y + ch))


def fill_to(im, ratio):
    """Makes a wide picture taller without cutting its sides: its own top edge, flipped and blurred, carries on above it."""
    w, h = im.size
    extra = round(w / ratio) - h
    if extra <= 0:
        return im
    top = ImageOps.flip(im.crop((0, 0, w, extra)))
    pad = 60
    soft = Image.new("RGB", (w, extra + pad))
    soft.paste(top, (0, 0)); soft.paste(im.crop((0, 0, w, pad)), (0, extra))
    soft = soft.filter(ImageFilter.GaussianBlur(w / 45)).crop((0, 0, w, extra)).point(lambda v: v * 82 // 100)
    out = Image.new("RGB", (w, h + extra))
    out.paste(soft, (0, 0)); out.paste(im, (0, extra))
    seam = out.crop((0, extra - 14, w, extra + 14)).filter(ImageFilter.GaussianBlur(5))
    mask = Image.new("L", (1, 28)); [mask.putpixel((0, y), round(255 * (1 - abs(y - 13.5) / 14))) for y in range(28)]
    out.paste(seam, (0, extra - 14), mask.resize((w, 28)))
    return out


def frame(im, item, path):
    """The strip version of a picture, in two sizes."""
    c = fill_to(im, FRAME) if item.get("strip_fill") else crop_to(im, FRAME, item.get("strip_pos", item.get("pos", "50% 50%")))
    w = 544 if c.width >= 500 else 408
    sharpen = ImageFilter.UnsharpMask(1.1, 55 if c.width < w else 30, 2)
    big = c.resize((w, round(w / FRAME)), Image.LANCZOS).filter(sharpen)
    return webp(big, path.with_name(path.name + "-frame.webp"), 78) + webp(big.resize((360, 240), Image.LANCZOS), path.with_name(path.name + "-frame-360.webp"), 76)


def fit(im, width):
    return im if im.width <= width else im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def webp(im, path, q):
    im.save(path, "WEBP", quality=q, method=6)
    return path.stat().st_size


def main(folder):
    folder = Path(folder)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    (IMG / "photos").mkdir(parents=True, exist_ok=True)
    (IMG / "video").mkdir(parents=True, exist_ok=True)
    total = 0
    for p in data["photos"]:
        im = find(folder, p["id"])
        if im is None:
            print("  missing:", p["id"], p["slug"]); continue
        full = fit(im, 2000)
        p["w"], p["h"] = full.size
        total += webp(full, IMG / "photos" / f"{p['slug']}.webp", 84)
        total += frame(im, p, IMG / "photos" / p["slug"])
    for v in data["videos"]:
        im = find(folder / "stills", v["yt"])
        if im is None:
            print("  missing still:", v["yt"], v["slug"]); continue
        im = crop_to(im, 16 / 9, "50% 50%")                      # YouTube's smaller stills carry black bars: cut them off
        v["still_w"], v["still_h"] = fit(im, 1280).size
        fit(im, 1280).save(IMG / "video" / f"{v['slug']}.jpg", quality=84, optimize=True, progressive=True)
        total += (IMG / "video" / f"{v['slug']}.jpg").stat().st_size
        v["still_sizes"] = [w for w in (360, 640, 1280) if w <= im.width] or [im.width]
        if im.width not in v["still_sizes"] and im.width < 1280:
            v["still_sizes"].append(im.width)
        for w in v["still_sizes"]:
            total += webp(fit(im, w), IMG / "video" / f"{v['slug']}-{w}.webp", 80)
        total += frame(im, v, IMG / "video" / v["slug"])
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(data['photos'])} photos and {len(data['videos'])} stills written, {total // 1024} KB in all")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
