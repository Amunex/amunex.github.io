#!/usr/bin/env python3
"""Builds Evan Leuck's site from data.json and the templates in this folder.

    python3 _src/build.py

Output is plain HTML written next to this folder (index.html, video/, photo/ ...).
Nothing here runs on the server: GitHub Pages serves the generated files as they are.
The _src folder itself is not published (GitHub Pages skips folders that start with "_").
"""
import json
import hashlib
import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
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
    data["service_by_slug"] = {s["slug"]: s for s in data["services"]}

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
        "email": f"mailto:{site['email']}",
        "sameAs": [site["linkedin"]],
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "Purdue University"},
        "knowsAbout": ["Videography", "Video editing", "Event photography", "Portrait photography", "YouTube video editing"],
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


# ---------- pages ----------

def build():
    data = load()
    site = data["site"]
    u = site["site_url"]
    env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    pages = []

    # A short fingerprint on the stylesheet and script addresses, so browsers fetch a new copy whenever they change.
    def stamp(rel):
        return hashlib.md5((OUT / rel).read_bytes()).hexdigest()[:8]

    assets = {"css": stamp("assets/css/site.css"), "js": stamp("assets/js/site.js")}

    def render(template, path, depth, **ctx):
        root = "../" * depth
        html = env.get_template(template).render(root=root, site=site, data=data, assets=assets, **ctx)
        target = OUT / path / "index.html" if path else OUT / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        pages.append(path)

    website = {"@type": "WebSite", "@id": f"{u}/#website", "url": f"{u}/", "name": site["name"], "inLanguage": "en-US", "publisher": {"@id": f"{u}/#evan"}}

    render("home.html", "", 0, page={
        "path": "", "current": "home",
        "title": "Evan Leuck | Photographer & Videographer near Indianapolis",
        "desc": "Freelance photographer, videographer and editor in the Indianapolis area. Business videos, events, weddings and YouTube edits. Most short videos run $250 to $450.",
        "schema": [graph(website, person(site), business(site, data["services"]))],
        "remote_photos": True,
    })

    render("video.html", "video/", 1, page={
        "path": "video/", "current": "video",
        "title": "Videography & Editing Portfolio | Evan Leuck",
        "desc": "Business videos, arts films, event promos and long-form YouTube edits filmed and cut by Evan Leuck, a freelance videographer in the Indianapolis area.",
        "schema": [crumbs(site, [("Video", "video/")]),
                   {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Videography and editing", "url": f"{u}/video/",
                    "hasPart": [{"@type": "VideoObject", "name": v["title"], "url": f"{u}/{v['url']}", "thumbnailUrl": v["img_lg"], "uploadDate": v["date"], "description": v["blurb"]} for v in data["videos"]]}],
    })

    for i, v in enumerate(data["videos"]):
        svc = data["service_by_slug"][v["service"]]
        others = [x for x in data["videos"] if x is not v]
        prev_v = data["videos"][i - 1] if i > 0 else None
        next_v = data["videos"][i + 1] if i + 1 < len(data["videos"]) else None
        render("watch.html", v["url"], 2, v=v, svc=svc, prev_v=prev_v, next_v=next_v, more=others[:3], page={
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
        "desc": "Per-project pricing for business video, event photography, wedding films, YouTube editing and memorial videos in the Indianapolis area. Short videos from $250.",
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

    render("about.html", "about/", 1, page={
        "path": "about/", "current": "about", "og_type": "profile",
        "title": "About Evan Leuck | Photographer, Videographer & Editor",
        "desc": "Evan Leuck is a freelance photographer, videographer and editor near Indianapolis: Purdue film graduate, freelancing since 2015, with TV set experience.",
        "remote_photos": True,
        "schema": [crumbs(site, [("About", "about/")]), {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{u}/about/", "mainEntity": person(site)}],
    })

    render("contact.html", "contact/", 1, page={
        "path": "contact/", "current": "contact",
        "title": "Contact Evan Leuck | Get a Photo or Video Quote",
        "desc": "Tell Evan Leuck what you need filmed, photographed or edited and get one price for the whole project. Based near Indianapolis, available to travel.",
        "schema": [crumbs(site, [("Contact", "contact/")]), {"@context": "https://schema.org", "@type": "ContactPage", "url": f"{u}/contact/", "about": {"@id": f"{u}/#business"}}],
    })

    # Search-engine files only make sense on the real domain.
    for name in ("sitemap.xml", "robots.txt"):
        f = OUT / name
        if f.exists():
            f.unlink()
    if not site["preview"]:
        today = datetime.date.today().isoformat()
        urls = "\n".join(f"  <url><loc>{u}/{p}</loc><lastmod>{today}</lastmod></url>" for p in pages)
        (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n', encoding="utf-8")
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {u}/sitemap.xml\n", encoding="utf-8")

    print(f"Built {len(pages)} pages into {OUT} ({'PREVIEW, noindex' if site['preview'] else 'LIVE, indexable'})")
    return pages


if __name__ == "__main__":
    build()
