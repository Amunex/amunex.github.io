#!/usr/bin/env python3
"""Checks the built pages for the basics search engines and visitors rely on.

    python3 _src/check.py

Looks at every index.html: one h1, a title and description of sensible length, a canonical link,
valid structured data, images with alt text and sizes, and internal links that lead somewhere.
Also checks that the contact form sends to the address shown on the page."""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
problems = []
rows = []


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1 = 0
        self.title = ""
        self.desc = ""
        self.canonical = ""
        self.robots = ""
        self.links = []
        self.imgs = []
        self.ld = []
        self._in = None
        self._buf = ""
        self.headings = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.headings.append(int(tag[1]))
        if tag == "title":
            self._in, self._buf = "title", ""
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content", "")
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag in ("link", "script") and (a.get("href") or a.get("src")) and a.get("rel") not in ("canonical", "preconnect"):
            self.links.append(a.get("href") or a.get("src"))
        if tag == "img":
            self.imgs.append(a)
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in, self._buf = "ld", ""

    def handle_data(self, data):
        if self._in:
            self._buf += data

    def handle_endtag(self, tag):
        if tag == "title" and self._in == "title":
            self.title, self._in = self._buf.strip(), None
        if tag == "script" and self._in == "ld":
            self.ld.append(self._buf)
            self._in = None


for f in sorted(OUT.rglob("index.html")):
    if "_src" in f.parts:
        continue
    rel = f.relative_to(OUT).as_posix()
    p = Page()
    p.feed(f.read_text(encoding="utf-8"))

    def bad(msg):
        problems.append(f"{rel}: {msg}")

    if p.h1 != 1:
        bad(f"{p.h1} h1 elements")
    if not 25 <= len(p.title) <= 62:
        bad(f"title is {len(p.title)} characters: {p.title}")
    if not 70 <= len(p.desc) <= 165:
        bad(f"description is {len(p.desc)} characters")
    if not p.canonical:
        bad("no canonical link")
    for prev, cur in zip(p.headings, p.headings[1:]):
        if cur - prev > 1:
            bad(f"heading level jumps from h{prev} to h{cur}")
    for raw in p.ld:
        try:
            json.loads(raw)
        except ValueError as e:
            bad(f"structured data does not parse: {e}")
    for im in p.imgs:
        if "alt" not in im:
            bad(f"image without alt: {im.get('src')}")
        if not im.get("width") or not im.get("height"):
            bad(f"image without width/height: {im.get('src')}")
    for href in p.links:
        if re.match(r"^(https?:|mailto:|#|data:)", href):
            continue
        target = (f.parent / href.split("#")[0].split("?")[0]).resolve()
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            bad(f"broken internal link: {href}")
    rows.append((rel, len(p.title), len(p.desc), len(p.imgs), len(p.ld), p.robots))

print(f"{'page':58} title desc imgs ld  robots")
for r in rows:
    print(f"{r[0]:58} {r[1]:5} {r[2]:4} {r[3]:4} {r[4]:2}  {r[5]}")
# The contact form has to point at a real sending address, and that address has to be the one shown on the page.
contact = OUT / "contact" / "index.html"
if contact.exists():
    html = contact.read_text(encoding="utf-8")
    action = re.search(r"<form[^>]*\baction=\"([^\"]*)\"", html)
    shown = re.search(r"data-to=\"([^\"]*)\"", html)
    if not action or not action.group(1).startswith("https://"):
        problems.append("contact/index.html: the contact form has nowhere to send")
    elif "@" in action.group(1) and shown and not action.group(1).endswith(shown.group(1)):
        problems.append(f"contact/index.html: the form sends to {action.group(1)} but the page shows {shown.group(1)}")

print()
print("\n".join(problems) if problems else f"All {len(rows)} pages pass.")
sys.exit(1 if problems else 0)
