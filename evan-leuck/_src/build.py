#!/usr/bin/env python3
"""Builds Evan Leuck's site from data.json and the templates in this folder.

    python3 _src/build.py                      the site itself, written next to this folder
    python3 _src/build.py --download <folder>  a copy that opens by double-clicking index.html

Output is plain HTML (index.html, video/, photo/ ...). Nothing here runs on the server:
GitHub Pages serves the generated files as they are. The _src folder itself is not published
(GitHub Pages skips folders that start with "_").

The download copy differs in two small ways so it works straight from a folder on a computer:
links point at index.html files by name, and the fonts are packed inside the stylesheet.
"""
import base64
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

SRC = Path(__file__).resolve().parent
SITE = SRC.parent


def clock(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def iso_duration(seconds):
    m, s = divmod(int(seconds), 60)
    return f"PT{m}M{s}S"


def spoken_length(seconds):
    m, s = divmod(int(seconds), 60)
    if m == 0:
        return f"{s} seconds"
    if m < 3:
        return f"{m} min {s} sec"
    return f"{round(seconds / 60)} minutes"


def image_size(path):
    """Pixel size of an image file. For an SVG, the size given by its viewBox."""
    try:
        if path.suffix.lower() == ".svg":
            box = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', path.read_text(encoding="utf-8")[:2000])
            return (round(float(box.group(1))), round(float(box.group(2)))) if box else None
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def phone_shares(photos, width=350, gap=6, target=195):
    """How photos share a phone-width row. Returns one number per photo: its share of the row, in percent.

    On wide screens each set of photos sits in a single row. A phone has no room for that, so the set is cut
    into consecutive rows of one to three photos, chosen so every row fills the width and lands near the
    target height (no stray thumbnail left on its own, no photo taller than the screen is comfortable with).
    """
    ratios = [p["w"] / p["h"] for p in photos]
    n = len(ratios)

    def cost(i, j):                                   # photos i..j-1 as one row
        height = (width - gap * (j - i - 1)) / sum(ratios[i:j])
        c = (height - target) ** 2
        if height > 300:
            c += 8 * (height - 300) ** 2
        if height < 110:
            c += 8 * (110 - height) ** 2
        return c

    best = [0.0] + [float("inf")] * n                 # best[j]: lowest cost for the first j photos
    cut = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - 3), j):
            c = best[i] + cost(i, j)
            if c < best[j]:
                best[j], cut[j] = c, i
    shares = [0.0] * n
    j = n
    while j > 0:
        i = cut[j]
        total = sum(ratios[i:j])
        for k in range(i, j):
            shares[k] = round(100 * ratios[k] / total, 2)
        j = i
    return shares


def rich(text):
    """**Two stars** around words make them bold. Everything else is shown as typed."""
    parts = re.split(r"(\*\*[^*]+\*\*)", str(text))
    return Markup("".join(f"<strong>{escape(p[2:-2])}</strong>" if p.startswith("**") and p.endswith("**") else str(escape(p)) for p in parts))


def plain(text):
    """The same text with the bold markers taken out (for structured data and descriptions)."""
    return re.sub(r"\*\*([^*]+)\*\*", r"\1", str(text))


def area_map(site, area):
    """Works out where everything goes on the service area map: rings, dots, names and the outline of Indiana.

    The map is flat and to scale (straight-line miles from the middle of Indianapolis), drawn in an 800 by 800 box."""
    lat0, lon0 = site["geo"]["lat"], site["geo"]["lon"]
    scale = 318 / area["rings"][-1]["miles"]          # the outer ring sits just inside the glass (radius 340)

    def xy(lat, lon):
        return (400 + (lon - lon0) * 69.17 * math.cos(math.radians(lat0)) * scale, 400 - (lat - lat0) * 69.0 * scale)

    sides = {"left": (-13, 7, "end"), "right": (13, 7, "start"), "under": (0, 30, "middle"), "over-left": (-2, -15, "end")}
    dots = []
    for p in area["places"]:
        if p.get("map") is False:
            continue
        x, y = xy(p["lat"], p["lon"])
        dx, dy, anchor = sides[p["side"]]
        dots.append({"x": round(x, 1), "y": round(y, 1), "tx": round(x + dx, 1), "ty": round(y + dy, 1), "anchor": anchor, "label": p.get("label", p["name"]), "minor": p.get("minor", False)})
    outline = " ".join(f"{x:.1f} {y:.1f}" for x, y in (xy(lat, lon) for lon, lat in INDIANA))
    return {"dots": dots, "outline": "M" + outline.replace(" ", ",", 1) + "Z", "rings": [{"r": round(r["miles"] * scale, 1), "label": r["label"]} for r in area["rings"]]}


# The outline of Indiana, simplified (longitude, latitude), clockwise from the north-west corner.
INDIANA = [(-87.525, 41.708), (-87.42, 41.643), (-87.22, 41.622), (-87.02, 41.677), (-86.823, 41.761), (-84.806, 41.760), (-84.804, 40.98), (-84.811, 40.0), (-84.820, 39.106),
           (-84.888, 39.066), (-84.829, 38.969), (-84.880, 38.905), (-84.795, 38.858), (-84.838, 38.783), (-85.17, 38.691), (-85.43, 38.729), (-85.415, 38.546), (-85.607, 38.439),
           (-85.655, 38.327), (-85.830, 38.276), (-85.903, 38.175), (-85.922, 38.02), (-86.040, 37.958), (-86.26, 38.047), (-86.278, 38.137), (-86.33, 38.169), (-86.46, 38.047),
           (-86.51, 37.929), (-86.60, 37.862), (-86.66, 37.911), (-86.82, 37.977), (-87.04, 37.900), (-87.13, 37.790), (-87.40, 37.942), (-87.585, 37.972), (-87.68, 37.900),
           (-87.92, 37.905), (-87.95, 37.774), (-88.09, 37.905), (-88.01, 38.05), (-87.97, 38.235), (-87.84, 38.30), (-87.745, 38.415), (-87.62, 38.64), (-87.50, 38.735),
           (-87.515, 38.95), (-87.63, 39.10), (-87.532, 39.35)]


def load():
    data = json.loads((SRC / "data.json").read_text(encoding="utf-8"))
    site = data["site"]
    site["site_url"] = site["site_url"].rstrip("/")

    for v in data["videos"]:
        v["length"] = clock(v["seconds"])
        v["iso_duration"] = iso_duration(v["seconds"])
        v["spoken_length"] = spoken_length(v["seconds"])
        v["year"] = v["date"][:4]
        # stills live on the site itself (made by make_images.py): one JPG for search engines and link previews, WebP for the pages
        base = f"assets/img/video/{v['slug']}"
        v["still"] = f"{base}-{max(w for w in v['still_sizes'] if w <= 640)}.webp"
        v["still_set"] = [(w, f"{base}-{w}.webp") for w in v["still_sizes"]]
        v["still_jpg"] = f"{base}.jpg"
        v["url"] = f"video/{v['slug']}/"
    data["video_by_slug"] = {v["slug"]: v for v in data["videos"]}

    for p in data["photos"]:
        p["src"] = f"assets/img/photos/{p['slug']}.webp"
        p["frame"] = f"assets/img/photos/{p['slug']}-frame.webp"
        p["tall"] = p["w"] / p["h"] < 1.15
    data["photo_by_id"] = {p["id"]: p for p in data["photos"]}
    for g in data["photo_groups"]:
        g["photos"] = [p for p in data["photos"] if p["group"] == g["id"]]
    data["group_by_id"] = {g["id"]: g for g in data["photo_groups"]}

    for s in data["services"]:
        s["video_items"] = [data["video_by_slug"][x] for x in s["videos"]]
        s["related_items"] = [data["video_by_slug"][x] for x in s.get("related_videos", [])]
        s["group_items"] = [data["group_by_id"][x] for x in s["photo_groups"]]
        s["url"] = f"services/{s['slug']}/" if s.get("landing") else f"services/#{s['slug']}"
        # what follows the price, so "price + tail" reads as a sentence: "$250-$450 for most videos ..." or "Quoted per project. Send me ..."
        note = s["price_note"]
        s["price_tail"] = f" {note}." if note.startswith("for ") else (f", {note}." if s["min"] else f". {note[0].upper()}{note[1:]}.")
        # the name as it reads in the middle of a sentence ("More about wedding films", but "YouTube" keeps its capitals)
        s["name_inline"] = s["name"] if s["name"].startswith("YouTube") else s["name"][0].lower() + s["name"][1:]
    data["service_by_slug"] = {s["slug"]: s for s in data["services"]}

    for g in data["guides"]:
        g["url"] = f"guides/{g['slug']}/"
        g["svc"] = data["service_by_slug"][g["service"]]
        g["day"] = f"{datetime.date.fromisoformat(g['date']):%B} {datetime.date.fromisoformat(g['date']).day}, {g['date'][:4]}"
    for s in data["services"]:
        s["guides"] = [g for g in data["guides"] if g["service"] == s["slug"]]

    data["map"] = area_map(site, data["area"])
    for r, ring in enumerate(data["area"]["rings"], start=1):
        ring["places"] = [p for p in data["area"]["places"] if p["ring"] == r]

    # The CV shares its name, contact line and education with the resume.
    for key in ("name", "location", "tagline", "portfolio_url", "education"):
        data["cv"].setdefault(key, data["resume"][key])
    for w in data["cv"]["video_work"]:
        w["video"] = data["video_by_slug"][w["slug"]]

    # "Worked with" wall: a tile shows the real logo only when its file is in assets/img/logos/.
    # Every tile opens its write-up on the clients page.
    for w in data["credits"]["wall"]:
        w["href"] = f"clients/#{w['slug']}"
        w["video_items"] = [data["video_by_slug"][x] for x in w.get("videos", [])]
        w["photo_items"] = data["group_by_id"][w["photos"]]["photos"] if w.get("photos") else []
        w["logo_src"] = None
        if w.get("logo"):
            f = SITE / "assets" / "img" / "logos" / w["logo"]
            size = image_size(f) if f.exists() else None
            if size:
                w["logo_src"] = f"assets/img/logos/{w['logo']}"
                w["logo_w"], w["logo_h"] = size
            else:
                print(f"  note: logo file missing or unreadable for {w['name']}: {w['logo']} (showing the name instead)")

    for g in data["credits"]["wall_groups"]:
        g["clients"] = [w for w in data["credits"]["wall"] if w["group"] == g["id"]]

    # Where the contact form sends. Tests point it somewhere else with EVAN_FORM_ENDPOINT.
    site["form"]["endpoint"] = os.environ.get("EVAN_FORM_ENDPOINT") or site["form"]["endpoint"]
    if not site["form"]["endpoint"].startswith("https://") and "EVAN_FORM_ENDPOINT" not in os.environ:
        sys.exit("data.json: site > form > endpoint must be a full https:// address")

    # The film strip: every video still and photo is in the pool. Wide pictures fill a frame, upright ones share one.
    pool = []
    for v in data["videos"]:
        small = next((src for w, src in v["still_set"] if w == 360), None)
        big_w = max(w for w in v["still_sizes"] if w <= 640)
        pool.append({"key": v["slug"], "src": v["still"], "small": small, "src_w": big_w, "alt": v["still_alt"], "label": v["title"], "href": v["url"], "tall": False})
    for p in data["photos"]:
        pool.append({"key": p["id"], "src": p["frame"], "small": None, "src_w": 0, "alt": p["alt"], "label": data["group_by_id"][p["group"]]["name"], "href": f"photo/#{p['group']}", "tall": p["tall"]})
    data["strip_pool"] = pool
    # The order in the HTML itself, for the moment before the script runs and for browsers without JavaScript.
    wide, tall, cards = [f for f in pool if not f["tall"]], [f for f in pool if f["tall"]], []
    first = ["evantodd-salon-recruitment-video", "a7cc850a", "the-loft-lsg-association", "1ccb7ba5", "gumaelius-art-as-music", "5967635e"]
    wide.sort(key=lambda f: first.index(f["key"]) if f["key"] in first else 99)
    while wide or tall:
        cards += [[wide.pop(0)] for _ in range(3) if wide]
        if len(tall) > 1:
            cards.append([tall.pop(0), tall.pop(len(tall) // 2)])
    data["strip_cards"] = cards[:len(cards) - len(cards) % 2]
    return data


# ---------- structured data ----------

def person(site):
    u = site["site_url"]
    return {
        "@type": "Person",
        "@id": f"{u}/#evan",
        "name": site["name"],
        "jobTitle": site["role"],
        "description": f"Freelance photographer, videographer and video editor based in {site['area']}, working anywhere within about three hours' drive.",
        "url": f"{u}/about/",
        "image": f"{u}/assets/img/evan-leuck-portrait-square.jpg",
        "email": site["email"],
        "sameAs": [site["linkedin"], site["youtube_portfolio"], site["youtube"]],
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "Purdue University", "sameAs": "https://www.purdue.edu/"},
        "homeLocation": {"@type": "Place", "name": "Indianapolis area, Indiana"},
        "knowsAbout": ["Videography", "Video production", "Video editing", "Color correction", "Color grading", "Sound mixing", "Motion graphics",
                       "Corporate video", "Wedding videography", "Event photography", "Portrait photography", "Graduation photography",
                       "Artwork documentation", "YouTube video editing", "Memorial videos", "Production assistance"],
    }


def served_area(data):
    """The circle he will drive, plus the places inside it by name."""
    site = data["site"]
    circle = {"@type": "GeoCircle", "geoMidpoint": {"@type": "GeoCoordinates", "latitude": site["geo"]["lat"], "longitude": site["geo"]["lon"]},
              "geoRadius": round(site["radius_miles"] * 1609.34)}
    state = {"IN": "Indiana", "OH": "Ohio", "KY": "Kentucky", "IL": "Illinois"}
    towns = [{"@type": "City", "name": "Indianapolis", "containedInPlace": {"@type": "State", "name": "Indiana"}}]
    towns += [{"@type": "City", "name": p["name"], "containedInPlace": {"@type": "State", "name": state[p["state"]]}} for p in data["area"]["places"]]
    return [circle, {"@type": "State", "name": "Indiana"}, *towns]


def offer(site, s):
    o = {"@type": "Offer", "url": f"{site['site_url']}/{s['url']}", "availability": "https://schema.org/InStock",
         "itemOffered": {"@type": "Service", "name": s["name"], "description": s["summary"], "url": f"{site['site_url']}/{s['url']}"}}
    if s.get("min"):
        o["priceSpecification"] = {"@type": "PriceSpecification", "priceCurrency": "USD", "minPrice": s["min"], "maxPrice": s["max"]}
    return o


def business(data, full=False):
    """Evan's business. The home page carries the full record; other pages carry the short one with the same @id."""
    site = data["site"]
    u = site["site_url"]
    node = {
        "@type": "ProfessionalService",
        "@id": f"{u}/#business",
        "name": "Evan Leuck, Photographer and Videographer",
        "url": f"{u}/",
        "image": [f"{u}/assets/img/og.jpg", f"{u}/assets/img/evan-leuck-portrait-square.jpg"],
        "logo": f"{u}/assets/img/icon-512.png",
        "email": site["email"],
        "priceRange": "$150-$2500",
        "address": {"@type": "PostalAddress", "addressRegion": "IN", "addressCountry": "US"},
        "founder": {"@id": f"{u}/#evan"},
    }
    if full:
        node.update({
            "description": "Photography, videography and video editing within about three hours of Indianapolis: business videos, events, graduations, portraits, weddings, YouTube editing, color correction and memorial tributes.",
            "foundingDate": str(site["since"]),
            "currenciesAccepted": "USD",
            "sameAs": [site["linkedin"], site["youtube_portfolio"]],
            "areaServed": served_area(data),
            "contactPoint": {"@type": "ContactPoint", "contactType": "bookings and quotes", "email": site["email"], "url": f"{u}/contact/", "areaServed": "US", "availableLanguage": "en"},
            "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Photo and video services", "itemListElement": [offer(site, s) for s in data["services"]]},
        })
    return node


def crumbs(site, trail):
    u = site["site_url"]
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{u}/"}]
    for i, (name, path) in enumerate(trail, start=2):
        items.append({"@type": "ListItem", "position": i, "name": name, "item": f"{u}/{path}"})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def video_object(site, v, context=True):
    u = site["site_url"]
    node = {
        "@type": "VideoObject",
        "@id": f"{u}/{v['url']}#video",
        "name": v["title"],
        "description": " ".join(v["body"]),
        "thumbnailUrl": [f"{u}/{v['still_jpg']}"],
        "uploadDate": f"{v['date']}T12:00:00-05:00",
        "duration": v["iso_duration"],
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['yt']}",
        "url": f"{u}/{v['url']}",
        "inLanguage": "en-US",
        "creator": {"@id": f"{u}/#evan"},
    }
    return {"@context": "https://schema.org", **node} if context else node


def image_object(site, p):
    u = site["site_url"]
    return {
        "@type": "ImageObject", "contentUrl": f"{u}/{p['src']}", "url": f"{u}/{p['src']}", "width": p["w"], "height": p["h"], "caption": p["alt"], "description": p["alt"],
        "creator": {"@type": "Person", "name": site["name"], "url": f"{u}/about/"}, "creditText": site["name"], "copyrightNotice": f"\u00a9 {site['name']}",
        "acquireLicensePage": f"{u}/contact/",
    }


def faq_schema(items):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in items]}


def watch_title(v):
    long = f"{v['title']} | Video by Evan Leuck"
    return long if len(long) <= 60 else f"{v['title']} | Evan Leuck"


def graph(*nodes):
    return {"@context": "https://schema.org", "@graph": list(nodes)}


def make_url(root, local):
    """Internal links. On the web a folder address is enough; in the download copy the file is named."""
    def url(path=""):
        base, tail = path, ""
        for mark in ("?", "#"):
            if mark in base:
                i = base.index(mark)
                base, tail = base[:i], base[i:]
                break
        if local:
            return root + base + "index.html" + tail
        return (root + base + tail) or "./"
    return url


def prepare_download_folder(out):
    """Copies the assets and packs the fonts into the stylesheet so nothing depends on a web server."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "assets", out / "assets")
    css_file = out / "assets" / "css" / "site.css"
    css = css_file.read_text(encoding="utf-8")
    for font in (SITE / "assets" / "fonts").glob("*.woff2"):
        packed = "data:font/woff2;base64," + base64.b64encode(font.read_bytes()).decode("ascii")
        css = css.replace(f'url("../fonts/{font.name}")', f'url("{packed}")')
    css_file.write_text(css, encoding="utf-8")
    for font in (out / "assets" / "fonts").glob("*.woff2"):   # now inside the stylesheet; the licence texts stay
        font.unlink()
    (out / "READ-ME-FIRST.txt").write_text(
        "EVAN LEUCK - PORTFOLIO SITE, DOWNLOAD COPY\n"
        "==========================================\n\n"
        "To look at the site: double-click index.html. It opens in your browser. No install, no server.\n\n"
        "Good to know\n"
        "- All photos are in the folder, so the pages open without the internet. Videos and the contact form need it.\n"
        "- Opened from a folder like this, videos open on YouTube in a new tab. On a real web address they play inside the page.\n"
        "- The resume and CV are in assets/docs as PDFs.\n"
        "- This is a preview copy. It tells search engines not to list it. Do not upload it as the finished site:\n"
        "  the live version is built from the _src folder in the GitHub repo once Evan has his own web address.\n",
        encoding="utf-8")


def sitemap(site, listed):
    """Every page, with its photos and its video, in the form Google reads."""
    u, today = site["site_url"], datetime.date.today().isoformat()
    rows = []
    for page in listed:
        row = [f"    <loc>{u}/{page['path']}</loc>", f"    <lastmod>{today}</lastmod>"]
        row += [f"    <image:image><image:loc>{escape(src)}</image:loc></image:image>" for src in page.get("images", [])]
        v = page.get("video")
        if v:
            row += ["    <video:video>",
                    f"      <video:thumbnail_loc>{u}/{v['still_jpg']}</video:thumbnail_loc>",
                    f"      <video:title>{escape(v['title'])}</video:title>",
                    f"      <video:description>{escape(' '.join(v['body']))}</video:description>",
                    f"      <video:player_loc>https://www.youtube-nocookie.com/embed/{v['yt']}</video:player_loc>",
                    f"      <video:duration>{int(v['seconds'])}</video:duration>",
                    f"      <video:publication_date>{v['date']}</video:publication_date>",
                    "    </video:video>"]
        rows.append("  <url>\n" + "\n".join(row) + "\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" '
            'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + "\n".join(rows) + "\n</urlset>\n")


# ---------- pages ----------

def build(download_to=None):
    local = download_to is not None
    out = Path(download_to).resolve() if local else SITE
    if local:
        prepare_download_folder(out)

    data = load()
    site = data["site"]
    u = site["site_url"]
    env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.globals["phone_shares"] = phone_shares
    env.filters["rich"] = rich
    env.filters["plain"] = plain
    env.globals["inline"] = lambda name: Markup((SRC / "inline" / name).read_text(encoding="utf-8").strip())
    pages = []
    listed = []                                       # pages that belong in the sitemap

    # A short fingerprint on the stylesheet and script addresses, so browsers fetch a new copy whenever they change.
    def stamp(rel):
        return hashlib.md5((out / rel).read_bytes()).hexdigest()[:8]

    assets = {"css": stamp("assets/css/site.css"), "js": stamp("assets/js/site.js"), "css_file": "site.css"}

    def render(template, path, depth, **ctx):
        root = "../" * depth
        html = env.get_template(template).render(root=root, site=site, data=data, assets=assets, local=local, url=make_url(root, local), **ctx)
        target = out / path / "index.html" if path else out / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        pages.append(path)
        if not ctx["page"].get("noindex"):
            listed.append(ctx["page"])

    website = {"@type": "WebSite", "@id": f"{u}/#website", "url": f"{u}/", "name": site["name"], "alternateName": "Evan Leuck Photo and Video", "inLanguage": "en-US", "publisher": {"@id": f"{u}/#evan"}}
    me, shop = person(site), business(data)

    render("home.html", "", 0, page={
        "path": "", "current": "home", "hero_image": True,
        "title": "Indianapolis Videographer & Photographer | Evan Leuck",
        "desc": "Freelance videographer, photographer and video editor near Indianapolis. Business video, events, weddings and color correction, anywhere within three hours.",
        "schema": [graph(website, me, business(data, full=True))],
        "images": [f"{u}/assets/img/evan-leuck-portrait-square.jpg"],
    })

    render("video.html", "video/", 1, page={
        "path": "video/", "current": "video",
        "title": "Videography & Editing Portfolio | Evan Leuck",
        "desc": "Business videos, arts films, event promos and long-form YouTube edits: filmed, edited and color corrected by Evan Leuck, videographer near Indianapolis.",
        "schema": [crumbs(site, [("Video", "video/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Videography and editing", "url": f"{u}/video/",
                    "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{u}/{v['url']}", "name": v["title"]} for i, v in enumerate(data["videos"])]}}],
    })

    for i, v in enumerate(data["videos"]):
        svc = data["service_by_slug"][v["service"]]
        others = [x for x in data["videos"] if x is not v]
        render("watch.html", v["url"], 2, v=v, svc=svc, more=others[:3], page={
            "path": v["url"], "current": "video", "og_type": "video.other", "og_image": f"{u}/{v['still_jpg']}", "og_w": v["still_w"], "og_h": v["still_h"], "og_alt": v["still_alt"],
            "title": watch_title(v),
            "desc": v["blurb"] + (f" {v['kind']} by" if len(v["blurb"]) < 100 else " By") + " Evan Leuck, Indianapolis-area videographer.",
            "schema": [crumbs(site, [("Video", "video/"), (v["title"], v["url"])]), video_object(site, v)],
            "video": v,
        })

    render("photo.html", "photo/", 1, page={
        "path": "photo/", "current": "photo",
        "title": "Photography Portfolio | Evan Leuck, Indianapolis Area",
        "desc": "Portraits, graduation and event coverage, interiors and artwork photographed by Evan Leuck, a freelance photographer in the Indianapolis area.",
        "schema": [crumbs(site, [("Photo", "photo/")]),
                   {"@context": "https://schema.org", "@type": "ImageGallery", "name": "Photography by Evan Leuck", "url": f"{u}/photo/",
                    "image": [image_object(site, p) for p in data["photos"]]}],
        "images": [f"{u}/{p['src']}" for p in data["photos"]],
    })

    render("services.html", "services/", 1, page={
        "path": "services/", "current": "services",
        "title": "Photo & Video Services and Rates | Evan Leuck",
        "desc": "Per-project prices for business video, event photography, wedding films and YouTube editing near Indianapolis. Editing and color correction included.",
        "schema": [crumbs(site, [("Services", "services/")]),
                   {"@context": "https://schema.org", "@type": "ItemList", "name": "Photo and video services", "itemListElement": [
                       {"@type": "ListItem", "position": i + 1, "url": f"{u}/{s['url']}", "name": s["name"]} for i, s in enumerate(data["services"])]},
                   faq_schema(data["faq"])],
    })

    for s in data["services"]:
        area = {"@type": "Country", "name": "United States"} if s.get("remote") else served_area(data)
        svc_offer = {k: x for k, x in offer(site, s).items() if k != "itemOffered"}
        render("service.html", s["url"], 2, svc=s, page={
            "path": s["url"], "current": "services",
            "title": s["landing_title"], "desc": s["landing_desc"],
            "schema": [crumbs(site, [("Services", "services/"), (s["name"], s["url"])]),
                       graph({"@type": "Service", "@id": f"{u}/{s['url']}#service", "name": s["name"], "description": s["summary"], "serviceType": s["name"], "url": f"{u}/{s['url']}",
                              "provider": {"@id": f"{u}/#business"}, "areaServed": area, "offers": svc_offer}, shop, me),
                       faq_schema(s["faq"])],
        })

    render("area.html", "service-area/", 1, page={
        "path": "service-area/", "current": "area",
        "title": "Service Area: 3 Hours from Indianapolis | Evan Leuck",
        "desc": "Evan Leuck films and photographs anywhere within about three hours of Indianapolis: all of Indiana, plus Chicago, Louisville, Cincinnati and Columbus.",
        "schema": [crumbs(site, [("Where I work", "service-area/")]), graph({**business(data, full=True)}, me), faq_schema(data["area"]["faq"])],
    })

    laf = data["area"]["lafayette"]
    render("lafayette.html", "service-area/lafayette-west-lafayette/", 2, laf=laf, page={
        "path": "service-area/lafayette-west-lafayette/", "current": "area",
        "title": laf["title"], "desc": laf["desc"],
        "schema": [crumbs(site, [("Where I work", "service-area/"), ("Lafayette and West Lafayette", "service-area/lafayette-west-lafayette/")]),
                   graph({"@type": "Service", "name": "Photography and videography in Lafayette and West Lafayette, Indiana", "serviceType": "Videography and photography", "url": f"{u}/service-area/lafayette-west-lafayette/",
                          "provider": {"@id": f"{u}/#business"},
                          "areaServed": [{"@type": "City", "name": n, "containedInPlace": {"@type": "State", "name": "Indiana"}} for n in ("Lafayette", "West Lafayette")]}, shop, me),
                   faq_schema(laf["faq"])],
    })

    render("guides.html", "guides/", 1, page={
        "path": "guides/", "current": "guides",
        "title": "Video Guides: Cost, Color and Preparing | Evan Leuck",
        "desc": "Plain answers from a working videographer: what a video costs in Indianapolis, what color correction does, and how to get ready for a business shoot.",
        "schema": [crumbs(site, [("Guides", "guides/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Guides", "url": f"{u}/guides/",
                    "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{u}/{g['url']}", "name": g["h1"]} for i, g in enumerate(data["guides"])]}}],
    })
    for g in data["guides"]:
        images = [f"{u}/{x}" for x in g.get("images", [])]
        render(f"guides/{g['slug']}.html", g["url"], 2, g=g, page={
            "path": g["url"], "current": "guides", "og_type": "article", "title": g["title"], "desc": g["desc"],
            "schema": [crumbs(site, [("Guides", "guides/"), (g["name"], g["url"])]),
                       graph({"@type": "Article", "headline": g["h1"], "description": g["desc"], "datePublished": f"{g['date']}T12:00:00-05:00", "dateModified": f"{g['date']}T12:00:00-05:00", "inLanguage": "en-US",
                              "mainEntityOfPage": f"{u}/{g['url']}", "image": images or [f"{u}/assets/img/og.jpg"], "author": {"@id": f"{u}/#evan"}, "publisher": {"@id": f"{u}/#evan"}}, me)],
            "images": images,
        })

    render("clients.html", "clients/", 1, page={
        "path": "clients/", "current": "clients",
        "title": "Clients & Credits | Evan Leuck, Indianapolis Videographer",
        "desc": "Who Evan Leuck has worked with: Modern Marvels, Panic 911, GradImages, Long-Sharp Gallery, EvanTodd Salon & Spa and more, with the work he did for each.",
        "schema": [crumbs(site, [("Clients", "clients/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Clients and credits", "url": f"{u}/clients/",
                    "about": {"@id": f"{u}/#evan"},
                    "mainEntity": {"@type": "ItemList", "itemListElement": [
                        {"@type": "ListItem", "position": i + 1, "name": w["name"], "url": f"{u}/clients/#{w['slug']}", "description": w["about"][0]}
                        for i, w in enumerate(data["credits"]["wall"])]}}],
    })

    for key, word, doc, desc in (
            ("resume", "Resume", data["resume"], "The one-page resume of Evan Leuck: freelance photographer, videographer and editor since 2015, production assistant on three TV series. Read it or get the PDF."),
            ("cv", "Curriculum vitae", data["cv"], "The full CV of Evan Leuck, photographer, videographer and editor near Indianapolis: experience, television credits, video work and skills. PDF to download.")):
        jobs = [e["detail"] if e["title"] == "EvanTodd Salon & Spa" else e["title"] for e in doc["experience"] if e["title"] != "Bushiroad"]
        render(f"{key}.html", f"{key}/", 1, doc=doc, page={
            "path": f"{key}/", "current": "about", "og_type": "profile",
            "title": f"Evan Leuck {'Resume' if key == 'resume' else 'CV'} | Photographer, Videographer & Editor",
            "desc": desc,
            "schema": [crumbs(site, [("About", "about/"), (word, f"{key}/")]),
                       {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{u}/{key}/", "mainEntity": {
                           **me, "description": plain(doc["summary"]), "hasOccupation": [{"@type": "Occupation", "name": j} for j in jobs]}}],
        })

    render("contact_sent.html", "contact/sent/", 2, page={
        "path": "contact/sent/", "current": "contact", "noindex": True,
        "title": "Message sent | Evan Leuck Photo and Video",
        "desc": "Your message is on its way to Evan Leuck. He will reply by email with one price for the whole project. Thank you for getting in touch.",
        "schema": [],
    })

    render("about.html", "about/", 1, page={
        "path": "about/", "current": "about", "og_type": "profile", "og_image": f"{u}/assets/img/evan-leuck-portrait-square.jpg", "og_w": 1200, "og_h": 1200, "og_alt": "Portrait of Evan Leuck",
        "title": "About Evan Leuck | Photographer, Videographer & Editor",
        "desc": "Evan Leuck is a freelance photographer, videographer and editor near Indianapolis: Purdue film graduate, freelancing since 2015, with TV set experience.",
        "schema": [crumbs(site, [("About", "about/")]), {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{u}/about/", "mainEntity": me}],
        "images": [f"{u}/assets/img/evan-leuck-portrait-square.jpg"],
    })

    render("contact.html", "contact/", 1, page={
        "path": "contact/", "current": "contact",
        "title": "Contact Evan Leuck | Get a Photo or Video Quote",
        "desc": "Tell Evan Leuck what you need filmed, photographed or edited and get one price for the whole project. Within about three hours of Indianapolis.",
        "schema": [crumbs(site, [("Contact", "contact/")]), {"@context": "https://schema.org", "@type": "ContactPage", "url": f"{u}/contact/", "about": {"@id": f"{u}/#business"}, "mainEntity": shop}],
    })

    # The page for addresses that do not exist. A web host shows it from any depth, so every link in it is a full address.
    # (On the test copy GitHub Pages uses the 404 page of the site it sits in; this one takes over on Evan's own domain.)
    if not local:
        html = env.get_template("404.html").render(root=u + "/", site=site, data=data, assets=assets, local=False, url=lambda path="": f"{u}/{path}", page={
            "path": "404.html", "current": "", "noindex": True, "title": "Page not found | Evan Leuck Photo and Video",
            "desc": "That page is not here. Go to the home page, watch the video work, look at the photography, or write to Evan Leuck for a quote.", "schema": []})
        (out / "404.html").write_text(html, encoding="utf-8")

    # Search-engine files only make sense on the real domain.
    if not local:
        for name in ("sitemap.xml", "robots.txt"):
            f = out / name
            if f.exists():
                f.unlink()
        if not site["preview"]:
            (out / "sitemap.xml").write_text(sitemap(site, listed), encoding="utf-8")
            (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {u}/sitemap.xml\n", encoding="utf-8")

    kind = "download copy" if local else ("PREVIEW, noindex" if site["preview"] else "LIVE, indexable")
    print(f"Built {len(pages)} pages into {out} ({kind})")
    return pages


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--download":
        build(sys.argv[2])
    else:
        build()
