EVAN LEUCK - PORTFOLIO SITE (TEST COPY)
=======================================

What this is
------------
A rebuild of Evan Leuck's portfolio (was leuckafilm.carrd.co) as a plain HTML, CSS and
JavaScript site. It is published at /evan-leuck/ as a test copy and is marked "noindex",
so search engines ignore it until it moves to Evan's own domain (see "Going live").

The look: a photographer's light table. Pale blue field, silver panels, navy lettering,
and a strip of film across the home page with Evan behind it.

Pages
-----
  index.html                 Home
  video/                     Video portfolio, plus one page per video (video/<name>/)
  photo/                     Photo portfolio, grouped
  clients/                   Who he has worked with, one write-up per client. The logo tiles link here.
  services/                  Services and rates, plus one page for each of the seven services
  service-area/              Where he works: the map, drive times, places he has already worked
  service-area/lafayette-west-lafayette/   The one town page, because he has real work there
  guides/                    Three guides: what a video costs, color correction vs. grading,
                             how to prepare for a shoot
  about/                     Bio, experience, resume and CV buttons
  resume/  cv/               The resume (one page) and the curriculum vitae (two pages)
  contact/                   Form that sends itself to Evan's inbox (see "The contact form")
  contact/sent/              Thank-you page for visitors without JavaScript
  404.html                   Shown for addresses that do not exist, once the site has its own domain

How to change something
-----------------------
Do not edit the generated HTML by hand. Everything comes from this folder:

  _src/data.json             All content: videos, photos, services, prices, places, FAQ, resume, CV
  _src/templates/            Page layouts. The guides are written in _src/templates/guides/
  _src/inline/strip.js       The film strip
  assets/css/site.css        Styles
  assets/js/site.js          Everything else that moves

After a change, rebuild and check:

  python3 _src/build.py      (needs: pip install jinja2 pillow)
  python3 _src/check.py      (titles, descriptions, headings, links, images, structured data, PDFs only)

To add a video: copy one entry in "videos" in data.json, change the YouTube id ("yt"), title,
date, length in seconds and text, then add its still (see "Photos and stills"). Order in the
list is the order on the site. The first video is the featured one.

Three hours from Indianapolis
-----------------------------
How far he drives is in data.json: site > reach, site > radius_miles and "area". The map, the
drive times, the FAQs and the search data all read from there. The map is to scale: rings at
60, 112 and 170 miles in a straight line, which is about one, two and three hours of driving.

The film strip
--------------
Every picture on it is the same size (3:2, a 35mm film frame) with solid black film between them.
Only the square holes are cut out, so Evan shows through those and nothing else.
Photos are dealt like a pack of cards: shuffled on every visit, every photo is used before any
comes round again, and the same photo is never on the strip twice. All 16 photos and 6 video
stills take part; add a photo or a video and it joins in by itself. If a crop cuts something off,
"strip_pos" in data.json moves it (see make_images.py). The yellow edge print is on every other
frame, as on real film. It stops when the pointer is on it, when it is off the screen, and
with the pause button. People who turn motion off on their device see it standing still.

Photos and stills
-----------------
Every picture is hosted here, named in words, described (alt text) and saved as WebP:

  assets/img/photos/   the photos, and a "-frame" crop of each for the strip (two sizes)
  assets/img/video/    video stills in three sizes, plus a JPG for search engines and link previews
  assets/img/color/    the before and after pictures (see below)

They were copied from the old Carrd page and YouTube at full available size. The Carrd photos
are only 416 pixels tall, so ORIGINALS FROM EVAN WILL LOOK SHARPER. To swap them in: put PNG or
JPG files in one folder, named by photo id (the "id" in data.json, for example a7cc850a.png;
stills go in a "stills" subfolder, named by YouTube id), then

  python3 _src/make_images.py <that folder>
  python3 _src/build.py

The before and after pictures are one of his own salon photos. The blue cast on the "before"
was added to show what color correction does, and the pages say so. If Evan has a real
before and after from a job, it would be stronger: replace the files under the same names.

The photo of Evan
-----------------
assets/img/evan-leuck-hero-*.webp is the cut-out behind the film strip (transparent
background, taken from the photo supplied on December 31, 2026). Two things were cleaned up:
stray specks around the outline, and the lens that hangs past his face, which had an opaque
patch and is now clear so the page shows through it. His face was not touched.
evan-leuck-portrait-* is the same photo on a pale ground, for the About page and search engines.

After changing the photo, the name or the area, redraw the share image and icons:
  python3 _src/make_assets.py

Resume and CV
-------------
Two different documents. The site offers PDFs only; the Word files travel in the zip.

  Resume             one page, the short version         resume/   assets/docs/Evan-Leuck-Resume.pdf
  Curriculum vitae   two pages, every job and credit     cv/       assets/docs/Evan-Leuck-CV.pdf

Both use the layout of Matias's own CV. The web pages, the Word files and the PDFs read the
same words from "resume" and "cv" in data.json. To change one: edit it there, then

  python3 _src/build.py                               (updates the web pages)
  npm install docx
  node _src/cv/build_documents.js <output folder>     (writes both Word files)

export each Word file to PDF (Word: Save as PDF, or LibreOffice), and copy the two PDFs into
assets/docs/. His home address and phone number are left off on purpose: this is a public site.
The "Portfolio" link in both documents still goes to the Carrd page. Change portfolio_url
in data.json when the site has its own domain, and export them again.

Logos and client write-ups
--------------------------
Each "Worked with" tile shows the name until a logo file is listed for it, and every tile
opens that client's write-up. All logos sit in one box size. To add a logo:

  1. Put the file in assets/img/logos/. SVG is best: it stays sharp at any size.
  2. In data.json, under credits > wall, add "logo": "file-name.svg" to that entry.
  3. Rebuild.

Use only logos the owner has agreed to. the-loft-by-evan-todd.svg and modern-marvels.svg were
converted from the supplied picture files by tracing their outlines. panic-911.webp is a crop
of a title card that could not be converted cleanly; it stays a picture until a logo file turns up.

The contact form
----------------
The form sends itself: no email app opens. It posts to sendm8 (sendm8.com), a free, open-source
form-to-email service that needs no account and no key, which emails each message to Evan.

  * ONE CLICK, ONCE. The first time an address is used, sendm8 emails it "Confirm form
    submissions". Evan opens it, clicks "Confirm and deliver", then "Yes, deliver them".
    From then on every message arrives, including any sent before he clicked. The link works
    for 24 hours; the next message sent after that brings a new one. If he chooses "Not me",
    the form is stopped for good.
  * Until he has clicked, the page tells whoever sends a message that it is saved and waiting.
  * Evan answers with Reply: it goes to the visitor. The subject names the service and person.
  * A hidden box catches simple spam bots, and sendm8 filters spam on its side.
  * If the service is down or slow, the visitor is told the message did not send, keeps what
    they typed, and is given Evan's address. The form gives up after 25 seconds.
  * The address messages go to is in data.json > site > form > endpoint. Change it there.
  * To move to another service, change that same line. The form uses the common Formspree
    field names (_subject, _replyto, _next, _gotcha), so any Formspree-style address works.

The download copy
-----------------
  python3 _src/build.py --download <folder>

writes a copy that opens by double-clicking index.html: links name the files, and the
fonts are packed into the stylesheet. Opened from a folder, videos open on YouTube
(YouTube will not play inside a page that is not on a web address).
It is still a test copy (noindex). Do not upload it as the finished site.

Going live on Evan's domain
---------------------------
  1. In data.json set "site_url" to the domain (no trailing slash) and "preview" to false.
  2. Run build.py. It turns indexing on and writes sitemap.xml (with every photo and video)
     and robots.txt.
  3. Upload the contents of this folder, without _src, to the root of the new site.
  4. Add the domain to Google Search Console and submit sitemap.xml.
  5. Evan makes a Google Business Profile as a service-area business (no address shown), with
     the same name, the same services and the site's address. Only he can do this: Google
     verifies him. For "videographer near me" searches this matters as much as the site.
  6. Put the new address on his LinkedIn, YouTube and the old Carrd page.

Still needed from Evan
----------------------
  * His one click on the "Confirm form submissions" email (see "The contact form").
  * Original photo files (see "Photos and stills").
  * A read of the new words: the seven service pages, the three guides and the service area
    page. Facts and prices come from his old site, his resume and public pages, but the
    sentences are new and speak in his voice.
  * A check of the "Included" lists (color grading, sound mix, titles, captions, social-size
    exports). They are standard for this work but were not on his old site.
  * A check of client details added from public pages: The Loft by EvanTodd is in Zionsville and
    works with Long-Sharp Gallery; The Sage's Shoppe is spelled this way on its own listings.
  * Logo files for the other tiles, and a real one for Panic 911.
  * Numbers only he has: graduates and events photographed, videos delivered, turnaround time.
  * Client quotes, and a wedding sample. There are none on the site.
  * Memorial videos are left off on purpose: they are made from families' own photos.
    Add them only with the families' agreement.

What was built in for search and ads
------------------------------------
  * Its own title, description, address and share image for every page.
  * A page per service with its own text, price, questions and one clear next step, so ads
    can point at them. Contact links carry the service (contact/?service=business-video).
  * The three-hour area as a page, a map, and as data for search engines (a circle around
    Indianapolis plus 24 towns by name).
  * Structured data: the business and its services with price ranges, Evan as a person with his
    profiles, videos, photos with credit and copyright, guides, breadcrumbs and questions.
  * One page per video with the player in the page (what Google asks for before it lists a video).
  * Clicks on email links, video plays, PDF downloads and sent messages are pushed to
    "dataLayer", so Google Tag Manager, GA4 or Google Ads can count them once a tag is added.
  * Speed: on a phone the home page is about 420 KB, and nothing loads from another site until
    someone presses play. Lighthouse, December 31, 2026, live-mode build: 99 to 100 for speed
    and 100 for accessibility and SEO on the pages tested.
