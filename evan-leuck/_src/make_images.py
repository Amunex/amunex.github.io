#!/usr/bin/env python3
"""Makes every web size of the photos and video stills from full-size originals.

    python3 _src/make_images.py <folder with the originals>

The folder holds one file per photo, named by its "id" in data.json (1ccb7ba5.jpg, bd2b1882.png ...), and a
"stills" folder inside it with one file per video, named by its YouTube id. When Evan sends better originals,
give each one the same name as the photo it replaces and run this again: names, sizes and pages all follow.

Writes
  assets/img/photos/<slug>.webp          the photo as shown on the pages and in the viewer (2000px at most)
  assets/img/photos/<slug>-frame.webp    a small crop for the film strip on the home page
  assets/img/video/<slug>.jpg            the still at full size, for search engines and link previews
  assets/img/video/<slug>-1280/-640/-360.webp   the still as shown on the pages
and puts the real width and height of each file into data.json.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

SRC = Path(__file__).resolve().parent
IMG = SRC.parent / "assets" / "img"
DATA = SRC / "data.json"
FRAME_WIDE = 16 / 9            # a full frame of the strip
FRAME_HALF = 154 / 178         # half a frame: two upright photos share one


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
        ratio = FRAME_WIDE if p["w"] / p["h"] >= 1.15 else FRAME_HALF
        total += webp(fit(crop_to(im, ratio, p["pos"]), 640 if ratio == FRAME_WIDE else 320), IMG / "photos" / f"{p['slug']}-frame.webp", 80)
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
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(data['photos'])} photos and {len(data['videos'])} stills written, {total // 1024} KB in all")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
