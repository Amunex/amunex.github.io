#!/usr/bin/env python3
"""Checks the built pages for the basics search engines and visitors rely on.

    python3 _src/check.py

Looks at every page: one h1, headings in order, a title and description of sensible length that no other page shares,
a canonical link, valid structured data, images hosted on this site with alt text and sizes, and internal links
(including #anchors and downloads) that lead somewhere. Also checks that the contact form sends to the address shown
on the page, that documents are offered as PDF only, and that no private details slipped in."""
import json
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
problems, rows = [], []
titles, descs = defaultdict(list), defaultdict(list)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1, self.title, self.desc, self.canonical, self.robots, self.og = 0, "", "", "", "", ""
        self.links, self.imgs, self.ld, self.headings, self.ids, self.words = [], [], [], [], set(), []
        self._in, self._buf, self._svg, self._mute = None, "", 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            if a["id"] in self.ids:
                problems.append(f"{self.rel}: the id '{a['id']}' is used twice")
            self.ids.add(a["id"])
        if tag == "svg":
            self._svg += 1
        if tag in ("script", "style"):
            self._mute += 1
        if tag == "h1":
            self.h1 += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.headings.append(int(tag[1]))
        if tag == "title" and not self._svg:
            self._in, self._buf = "title", ""
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content", "")
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        if tag == "meta" and a.get("property") == "og:image":
            self.og = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag in ("link", "script") and (a.get("href") or a.get("src")) and a.get("rel") != "canonical":
            self.links.append(a.get("href") or a.get("src"))
        if tag in ("img", "source"):
            for part in (a.get("srcset") or "").split(","):
                if part.strip():
                    self.links.append(part.strip().split()[0])
        if tag == "img":
            self.imgs.append(a)
            self.links.append(a.get("src", ""))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in, self._buf = "ld", ""

    def handle_data(self, data):
        if self._in:
            self._buf += data
        elif not self._mute:
            self.words.append(data)

    def handle_endtag(self, tag):
        if tag == "svg":
            self._svg -= 1
        if tag in ("script", "style"):
            self._mute -= 1
        if tag == "title" and self._in == "title":
            self.title, self._in = self._buf.strip(), None
        if tag == "script" and self._in == "ld":
            self.ld.append(self._buf)
            self._in = None


pages = {}
for f in sorted(OUT.rglob("*.html")):
    if "_src" in f.parts:
        continue
    p = Page()
    p.rel = f.relative_to(OUT).as_posix()
    p.feed(f.read_text(encoding="utf-8"))
    pages[f.resolve()] = p

base = re.sub(r"(contact/)?$", "", next(p.canonical for p in pages.values() if p.rel == "index.html"))

for f, p in pages.items():
    def bad(msg):
        problems.append(f"{p.rel}: {msg}")

    if p.h1 != 1:
        bad(f"{p.h1} h1 elements")
    if not 25 <= len(p.title) <= 62:
        bad(f"title is {len(p.title)} characters: {p.title}")
    if not 70 <= len(p.desc) <= 165:
        bad(f"description is {len(p.desc)} characters")
    titles[p.title].append(p.rel)
    descs[p.desc].append(p.rel)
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
        if re.match(r"^https?:", im.get("src", "")) and not im["src"].startswith(base):
            bad(f"image loads from another site: {im.get('src')}")
    if p.og.startswith(base) and not (OUT / p.og[len(base):]).exists():
        bad(f"share image missing: {p.og}")
    text = " ".join(p.words)
    if "\u2014" in text:
        bad("an em dash in the text")
    if re.search(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", text):
        bad("something that looks like a phone number")
    for href in p.links:
        if href.startswith(base):                     # the 404 page uses full addresses
            href = str(OUT / href[len(base):])
        if re.match(r"^(https?:|mailto:|data:)", href) or not href:
            continue
        path, _, anchor = href.partition("#")
        target = f if not path else (f.parent / path.split("?")[0]).resolve()
        if target.is_dir():
            target = target / "index.html"
        if not target.exists():
            bad(f"broken internal link: {href}")
        elif anchor and target.resolve() in pages and anchor not in pages[target.resolve()].ids:
            bad(f"link to a place that is not on the page: {href}")
        if re.search(r"\.docx?($|\?)", path):
            bad(f"offers a Word file: {href}")
    rows.append((p.rel, len(p.title), len(p.desc), len(p.imgs), len(p.ld), p.robots))

for kind, seen in (("title", titles), ("description", descs)):
    for value, where in seen.items():
        if len(where) > 1:
            problems.append(f"the same {kind} on {', '.join(where)}")

print(f"{'page':58} title desc imgs ld  robots")
for r in rows:
    print(f"{r[0]:58} {r[1]:5} {r[2]:4} {r[3]:4} {r[4]:2}  {r[5]}")

# Images: named in words, and small enough for a phone.
for f in sorted((OUT / "assets" / "img").rglob("*")):
    if f.is_file() and f.stat().st_size > 320 * 1024:
        problems.append(f"{f.relative_to(OUT)}: {f.stat().st_size // 1024} KB is heavy for a phone")
for f in (OUT / "assets").rglob("*.doc*"):
    problems.append(f"{f.relative_to(OUT)}: Word files stay off the site")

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
print("\n".join(dict.fromkeys(problems)) if problems else f"All {len(rows)} pages pass.")
sys.exit(1 if problems else 0)
