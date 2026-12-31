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
import os
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

SRC = Path(__file__).resolve().parent
SITE = SRC.parent
THUMB_W = {"maxresdefault.jpg": 1280, "sddefault.jpg": 640, "hqdefault.jpg": 480, "mqdefault.jpg": 320}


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


def load():
    data = json.loads((SRC / "data.json").read_text(encoding="utf-8"))
    site = data["site"]
    site["site_url"] = site["site_url"].rstrip("/")

    for v in data["videos"]:
        v["length"] = clock(v["seconds"])
        v["iso_duration"] = iso_duration(v["seconds"])
        v["spoken_length"] = spoken_length(v["seconds"])
        v["year"] = v["date"][:4]
        base = f"https://i.ytimg.com/vi/{v['yt']}/"
        v["img_lg"] = base + v["thumb_lg"]
        v["img_md"] = base + v["thumb_md"]
        v["img_sm"] = base + "mqdefault.jpg"
        v["img_lg_w"] = THUMB_W[v["thumb_lg"]]
        v["img_md_w"] = THUMB_W[v["thumb_md"]]
        v["url"] = f"video/{v['slug']}/"
    data["video_by_slug"] = {v["slug"]: v for v in data["videos"]}

    for p in data["photos"]:
        p["src"] = site["image_base"] + p["file"]
    data["photo_by_file"] = {p["file"]: p for p in data["photos"]}
    for g in data["photo_groups"]:
        g["photos"] = [p for p in data["photos"] if p["group"] == g["id"]]
    data["group_by_id"] = {g["id"]: g for g in data["photo_groups"]}

    for s in data["services"]:
        s["video_items"] = [data["video_by_slug"][x] for x in s["videos"]]
        s["group_items"] = [data["group_by_id"][x] for x in s["photo_groups"]]
        s["url"] = f"services/{s['slug']}/" if s.get("landing") else f"services/#{s['slug']}"
        # the name as it reads in the middle of a sentence ("More about wedding films", but "YouTube" keeps its capitals)
        s["name_inline"] = s["name"] if s["name"].startswith("YouTube") else s["name"][0].lower() + s["name"][1:]
    data["service_by_slug"] = {s["slug"]: s for s in data["services"]}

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

    # The contact form needs a Web3Forms access key. Without one it is switched off and the page says so.
    form = site["form"]
    form["access_key"] = (os.environ.get("EVAN_FORM_KEY") or form.get("access_key") or "").strip()
    site["form_ready"] = bool(form["access_key"])
    if not site["form_ready"]:
        print("  NOTE: the contact form is switched OFF. Put the Web3Forms access key in data.json (site > form > access_key) and rebuild.")
    elif not re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", form["access_key"]):
        print("  note: the form access key does not look like a Web3Forms key (8-4-4-4-12 letters and digits). Check it was pasted whole.")

    frames = []
    for f in data["strip"]:
        if "video" in f:
            v = data["video_by_slug"][f["video"]]
            frames.append({"href": v["url"], "label": v["title"], "src": v["img_sm"], "srcset": f"{v['img_sm']} 320w, {v['img_md']} {v['img_md_w']}w",
                           "pos": "50% 50%", "remote_photo": False})
        else:
            p = data["photo_by_file"][f["photo"]]
            frames.append({"href": f"photo/#{p['group']}", "label": data["group_by_id"][p["group"]]["name"], "src": p["src"], "srcset": "",
                           "pos": p["pos"], "remote_photo": site["image_base_is_remote"]})
    data["frames"] = frames
    return data


# ---------- structured data ----------

def person(site):
    u = site["site_url"]
    return {
        "@type": "Person",
        "@id": f"{u}/#evan",
        "name": site["name"],
        "jobTitle": site["role"],
        "url": f"{u}/",
        "image": f"{u}/assets/img/evan-leuck-portrait-880.jpg",
        "email": f"mailto:{site['email']}",
        "sameAs": [site["linkedin"]],
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "Purdue University"},
        "knowsAbout": ["Videography", "Video production", "Video editing", "Color correction", "Color grading", "Sound mixing", "Motion graphics",
                       "Corporate video", "Wedding videography", "Event photography", "Portrait photography", "Graduation photography",
                       "Artwork documentation", "YouTube video editing"],
    }


def business(site, services):
    u = site["site_url"]
    offers = []
    for s in services:
        offer = {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "description": s["summary"]}}
        if s.get("min"):
            offer["priceSpecification"] = {"@type": "PriceSpecification", "priceCurrency": "USD", "minPrice": s["min"], "maxPrice": s["max"]}
        offers.append(offer)
    return {
        "@type": "ProfessionalService",
        "@id": f"{u}/#business",
        "name": "Evan Leuck, photographer and videographer",
        "url": f"{u}/",
        "image": f"{u}/assets/img/og.png",
        "email": site["email"],
        "founder": {"@id": f"{u}/#evan"},
        "priceRange": "$150-$2500",
        "address": {"@type": "PostalAddress", "addressRegion": "IN", "addressCountry": "US"},
        "areaServed": [{"@type": "City", "name": "Indianapolis"}, {"@type": "State", "name": "Indiana"}],
        "makesOffer": offers,
    }


def crumbs(site, trail):
    u = site["site_url"]
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{u}/"}]
    for i, (name, path) in enumerate(trail, start=2):
        items.append({"@type": "ListItem", "position": i, "name": name, "item": f"{u}/{path}"})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def video_object(site, v):
    u = site["site_url"]
    return {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "@id": f"{u}/{v['url']}#video",
        "name": v["title"],
        "description": v["body"][0],
        "thumbnailUrl": [v["img_lg"]],
        "uploadDate": v["date"],
        "duration": v["iso_duration"],
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['yt']}",
        "url": f"{u}/{v['url']}",
    }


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
        "- You need to be online: the photos and video thumbnails load from the web.\n"
        "- Opened from a folder like this, videos open on YouTube in a new tab. On a real web address they play inside the page.\n"
        "- The CV is in assets/docs (Word and PDF).\n"
        "- This is a preview copy. It tells search engines not to list it. Do not upload it as the finished site:\n"
        "  the live version is built from the _src folder in the GitHub repo once Evan has his own web address.\n",
        encoding="utf-8")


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
        if not ctx.get("page", {}).get("noindex"):
            listed.append(path)

    website = {"@type": "WebSite", "@id": f"{u}/#website", "url": f"{u}/", "name": site["name"], "inLanguage": "en-US", "publisher": {"@id": f"{u}/#evan"}}

    render("home.html", "", 0, page={
        "path": "", "current": "home", "hero_image": True,
        "title": "Evan Leuck | Photographer & Videographer near Indianapolis",
        "desc": "Freelance photographer, videographer and video editor in the Indianapolis area: business video, event photography, weddings, YouTube editing and color correction.",
        "schema": [graph(website, person(site), business(site, data["services"]))],
        "remote_photos": True,
    })

    render("video.html", "video/", 1, page={
        "path": "video/", "current": "video",
        "title": "Videography & Editing Portfolio | Evan Leuck",
        "desc": "Business videos, arts films, event promos and long-form YouTube edits: filmed, edited and color corrected by Evan Leuck, videographer near Indianapolis.",
        "schema": [crumbs(site, [("Video", "video/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Videography and editing", "url": f"{u}/video/",
                    "hasPart": [{"@type": "VideoObject", "name": v["title"], "url": f"{u}/{v['url']}", "thumbnailUrl": v["img_lg"], "uploadDate": v["date"], "description": v["blurb"]} for v in data["videos"]]}],
    })

    for i, v in enumerate(data["videos"]):
        svc = data["service_by_slug"][v["service"]]
        others = [x for x in data["videos"] if x is not v]
        render("watch.html", v["url"], 2, v=v, svc=svc, more=others[:3], page={
            "path": v["url"], "current": "video", "og_type": "video.other", "og_image": v["img_lg"],
            "title": watch_title(v),
            "desc": v["blurb"] + f" {v['kind']} by Evan Leuck, Indianapolis-area videographer.",
            "schema": [crumbs(site, [("Video", "video/"), (v["title"], v["url"])]), video_object(site, v)],
        })

    render("photo.html", "photo/", 1, page={
        "path": "photo/", "current": "photo",
        "title": "Photography Portfolio | Evan Leuck, Indianapolis Area",
        "desc": "Portraits, graduation and event coverage, interiors and artwork photographed by Evan Leuck, a freelance photographer in the Indianapolis area.",
        "remote_photos": True,
        "schema": [crumbs(site, [("Photo", "photo/")]),
                   {"@context": "https://schema.org", "@type": "ImageGallery", "name": "Photography by Evan Leuck", "url": f"{u}/photo/",
                    "image": [{"@type": "ImageObject", "contentUrl": p["src"], "caption": p["alt"], "creditText": "Evan Leuck",
                               "creator": {"@type": "Person", "name": "Evan Leuck"}} for p in data["photos"]]}],
    })

    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage",
                  "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in data["faq"]]}

    render("services.html", "services/", 1, page={
        "path": "services/", "current": "services",
        "title": "Services & Rates | Evan Leuck Photo and Video",
        "desc": "Per-project prices for business video, event photography, wedding films and YouTube editing near Indianapolis. Editing and color correction included.",
        "remote_photos": True,
        "schema": [crumbs(site, [("Services", "services/")]), graph(business(site, data["services"])), faq_schema],
    })

    for s in data["services"]:
        if not s.get("landing"):
            continue
        offer = {"@type": "Offer", "url": f"{u}/services/{s['slug']}/"}
        if s.get("min"):
            offer["priceSpecification"] = {"@type": "PriceSpecification", "priceCurrency": "USD", "minPrice": s["min"], "maxPrice": s["max"]}
        render("service.html", f"services/{s['slug']}/", 2, svc=s, page={
            "path": f"services/{s['slug']}/", "current": "services",
            "title": s["landing_title"], "desc": s["landing_desc"],
            "remote_photos": bool(s["group_items"]),
            "schema": [crumbs(site, [("Services", "services/"), (s["name"], f"services/{s['slug']}/")]),
                       {"@context": "https://schema.org", "@type": "Service", "name": s["name"], "description": s["summary"], "serviceType": s["name"],
                        "provider": {"@id": f"{u}/#business"}, "areaServed": {"@type": "State", "name": "Indiana"}, "offers": offer},
                       faq_schema],
        })

    render("clients.html", "clients/", 1, page={
        "path": "clients/", "current": "clients",
        "title": "Clients & Credits | Evan Leuck, Indianapolis Videographer",
        "desc": "Who Evan Leuck has worked with: Modern Marvels, Panic 911, GradImages, Long-Sharp Gallery, EvanTodd Salon & Spa and more, with the work he did for each.",
        "remote_photos": True,
        "schema": [crumbs(site, [("Clients", "clients/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Clients and credits", "url": f"{u}/clients/",
                    "about": {"@id": f"{u}/#evan"},
                    "mainEntity": {"@type": "ItemList", "itemListElement": [
                        {"@type": "ListItem", "position": i + 1, "name": w["name"], "url": f"{u}/clients/#{w['slug']}", "description": w["about"][0]}
                        for i, w in enumerate(data["credits"]["wall"])]}}],
    })

    cv = data["cv"]
    render("cv.html", "cv/", 1, page={
        "path": "cv/", "current": "about", "og_type": "profile",
        "title": "Evan Leuck CV | Photographer, Videographer & Editor",
        "desc": "CV of Evan Leuck: freelance photographer, videographer and editor since 2015, production assistant on three TV series. View it here or download PDF or Word.",
        "schema": [crumbs(site, [("About", "about/"), ("CV", "cv/")]),
                   {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{u}/cv/", "mainEntity": {
                       **person(site), "description": plain(cv["summary"]),
                       "hasOccupation": [{"@type": "Occupation", "name": e["title"] if e["title"].startswith("Freelance") else e["detail"]} for e in cv["experience"]]}}],
    })

    render("contact_sent.html", "contact/sent/", 2, page={
        "path": "contact/sent/", "current": "contact", "noindex": True,
        "title": "Message sent | Evan Leuck Photo and Video",
        "desc": "Your message is on its way to Evan Leuck. He will reply by email with one price for the whole project. Thank you for getting in touch.",
        "schema": [],
    })

    render("about.html", "about/", 1, page={
        "path": "about/", "current": "about", "og_type": "profile",
        "title": "About Evan Leuck | Photographer, Videographer & Editor",
        "desc": "Evan Leuck is a freelance photographer, videographer and editor near Indianapolis: Purdue film graduate, freelancing since 2015, with TV set experience.",
        "schema": [crumbs(site, [("About", "about/")]), {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{u}/about/", "mainEntity": person(site)}],
    })

    render("contact.html", "contact/", 1, page={
        "path": "contact/", "current": "contact",
        "title": "Contact Evan Leuck | Get a Photo or Video Quote",
        "desc": "Tell Evan Leuck what you need filmed, photographed or edited and get one price for the whole project. Based near Indianapolis, available to travel.",
        "schema": [crumbs(site, [("Contact", "contact/")]), {"@context": "https://schema.org", "@type": "ContactPage", "url": f"{u}/contact/", "about": {"@id": f"{u}/#business"}}],
    })

    # Search-engine files only make sense on the real domain.
    if not local:
        for name in ("sitemap.xml", "robots.txt"):
            f = out / name
            if f.exists():
                f.unlink()
        if not site["preview"]:
            today = datetime.date.today().isoformat()
            urls = "\n".join(f"  <url><loc>{u}/{p}</loc><lastmod>{today}</lastmod></url>" for p in listed)
            (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n', encoding="utf-8")
            (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {u}/sitemap.xml\n", encoding="utf-8")

    kind = "download copy" if local else ("PREVIEW, noindex" if site["preview"] else "LIVE, indexable")
    print(f"Built {len(pages)} pages into {out} ({kind})")
    return pages


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--download":
        build(sys.argv[2])
    else:
        build()
