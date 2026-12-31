EVAN LEUCK - PORTFOLIO SITE (PREVIEW BUILD)
===========================================

What this is
------------
A rebuild of Evan Leuck's portfolio (was leuckafilm.carrd.co) as a plain HTML, CSS and
JavaScript site. It is published here as a preview at /evan-leuck/ and is marked
"noindex", so search engines ignore it until it moves to Evan's own domain.

The look: a photographer's light table. Pale blue field, silver panels, navy lettering,
a strip of film across the top of the home page with Evan looking over it.

Pages
-----
  index.html                 Home
  video/                     Video portfolio, plus one page per video (video/<name>/)
  photo/                     Photo portfolio, grouped
  clients/                   Who he has worked with: one write-up per client, with the video or
                             photos where they can be shown. The logo tiles link here.
  services/                  Services and rates, plus one landing page each for
                             business video, event photography and YouTube editing
  about/                     Bio, experience, CV buttons
  cv/                        The CV as a web page (same words as the Word and PDF files)
  contact/                   Form that sends itself to Evan's inbox (see "The contact form")
  contact/sent/              Thank-you page for visitors without JavaScript

How to change something
-----------------------
Do not edit the generated HTML by hand. Everything comes from this folder:

  _src/data.json             All content: videos, photos, services, prices, credits, FAQ
  _src/templates/            Page layouts
  assets/css/site.css        Styles
  assets/js/site.js          Scripts

After a change, rebuild and check:

  python3 _src/build.py      (needs: pip install jinja2 pillow)
  python3 _src/check.py      (titles, descriptions, headings, links, image sizes, structured data)

To add a video: copy one entry in "videos" in data.json, change the YouTube id ("yt"),
title, date, length in seconds and text. Order in the list is the order on the site.
The first video is the featured one.

Logos and client write-ups
--------------------------
Each "Worked with" tile shows the name until a logo file is listed for it, and every tile
opens that client's write-up on the clients page. All logos sit in one box size, so no
logo is bigger than another. To add a logo:

  1. Put the file in assets/img/logos/. SVG is best: it stays sharp at any size and on any phone.
  2. In data.json, under credits > wall, add "logo": "file-name.svg" to that entry.
  3. Rebuild.

Use only logos the owner has agreed to. The write-up ("about"), the videos and the photos
shown for a client are in the same entry; the comment at the top of the wall list explains
each setting.

Where the three current logos came from:
  * the-loft-by-evan-todd.svg and modern-marvels.svg were converted from the supplied
    picture files by tracing their outlines. Nothing was redrawn by hand.
  * panic-911.webp is a crop of a video title card. It could not be converted cleanly
    (the frame is glitched video), so it stays a picture until a real logo file turns up.

Photos stay photos (WebP and JPG). Turning a photograph into an SVG makes it bigger and
worse, not sharper. The share image (og.png) also stays a PNG because social sites do
not accept SVG.

The photo of Evan
-----------------
assets/img/evan-leuck-hero-*.webp is the cut-out behind the film strip (transparent
background). Three things were retouched on it: the collar at the back of his neck, the
shoulder the original photo crops off (finished with his own jacket cloth, no fade), and
the lens that hangs past his face (made clear, so the page shows through it).

The CV
------
  assets/docs/Evan-Leuck-CV.docx and .pdf     one page, US Letter, in the layout of Matias's CV
  cv/                                          the same CV as a web page
  _src/cv/build_cv.js                          the script that writes the Word file

All three read their words from "cv" in data.json, so they cannot drift apart.
To change the CV: edit "cv" in data.json, then

  python3 _src/build.py            (updates the web page)
  npm install docx
  node _src/cv/build_cv.js         (updates the Word file)

and export the Word file to PDF (Word: Save as PDF, or LibreOffice).
His home address and phone number are left off on purpose. This is a public website.

The contact form
----------------
The form sends itself: no email app opens. It posts to FormSubmit (formsubmit.co), a free
form-to-email service, which emails the message to the address in data.json > site > form > to.

  * FIRST USE: the first message ever sent makes FormSubmit email that inbox an
    "Activate form" link. Evan clicks it once. From then on every message arrives.
    Until he does, visitors see "That did not send" with his address to write to.
  * After activation FormSubmit gives him a random code. Put it in "to" in place of the
    address and rebuild: the address is then no longer in the page.
  * A hidden box catches most spam bots. Replies go to the visitor (reply-to is set).
  * To use a different service, change "ajax", "post" and "to" in data.json. The form
    posts plain fields, so most form services accept it.

The download copy
-----------------
  python3 _src/build.py --download <folder>

writes a copy that opens by double-clicking index.html: links name the files, and the
fonts are packed into the stylesheet. Opened from a folder, videos open on YouTube
(YouTube will not play inside a page that is not on a web address).
It is still a preview copy (noindex). Do not upload it as the finished site.

The film strip
--------------
Four sets of the nine frames run across the home page. The yellow edge print sits under
every other frame, as on real film, and the loop moves exactly two sets so it never jumps.

Phones
------
  * Every page is checked at 320, 360, 390 and 430 pixels wide: nothing scrolls sideways,
    and every link and button is at least 40 pixels tall.
  * Photos: on wide screens each set is one row. On phones build.py cuts each set into
    full-width rows of one to three photos (see phone_shares in build.py).
  * The home headline is three set lines on wide screens ("headline_lines" in data.json)
    and re-wraps on phones.

Going live on Evan's domain
---------------------------
  1. In data.json set "site_url" to the domain (no trailing slash) and "preview" to false.
  2. Run build.py. It turns indexing on and writes sitemap.xml and robots.txt.
  3. Run make_assets.py if the name, role or area changed (it redraws the share image).
  4. Move the contents of this folder to the root of the new site.
  5. Add the domain to Google Search Console and submit sitemap.xml.

Still needed before launch
--------------------------
  * Original photo files. The photos still load from the old Carrd site, where they are
    only 416 pixels tall. Put originals in assets/img/photos/ and set "image_base".
    Until then, do not delete the Carrd site.
  * Evan's one click on FormSubmit's "Activate form" email (see "The contact form").
  * Logo files for the other tiles, and a real logo file for Panic 911.
  * Numbers for the CV that only Evan has (see the note in build_cv.js): events and
    graduates photographed, videos delivered, turnaround time, repeat clients.
  * A check of the "Included" lists on the services pages (color correction, color
    grading, sound mix, titles, captions, social-size exports). They are standard for
    this work but were not on his old site. Delete any he does not offer.
  * Evan's sign-off on the wording. All facts come from his old site and resume, but the
    sentences are new. Per-video roles (filmed, edited or both) were not stated anywhere.
  * His service area. "the Indianapolis area" is taken from his resume.
  * Memorial videos are left off on purpose. They are unlisted on YouTube and made from
    families' own photos. Add them back only with the families' agreement.
  * No wedding sample yet. Wedding films have a price but nothing to show.
  * Client quotes. There are no testimonials on the site.

What was built in for search and ads
------------------------------------
  * One page per video with the player in the page and VideoObject data (what Google asks
    for before it will list a video).
  * Structured data for the person, the business, services with price ranges, breadcrumbs,
    the photo gallery (creator credit) and the FAQ.
  * Unique title, description, canonical link and share image on every page.
  * Landing pages per service, with the price, examples and one clear next step.
  * Contact links carry the service (contact/?service=business-video) and pre-select it.
  * Service pages and the FAQ name what people search for: video editing, color correction,
    color grading, sound mix, motion graphics, captions.
  * A clients page with a write-up per client (names people search alongside his).
  * Clicks on email links, video plays, CV downloads and sent messages are pushed to
    "dataLayer", so Google Tag Manager, GA4 or Google Ads conversion tracking work as soon
    as a tag is added.
  * Speed: one small stylesheet and script, two small self-hosted font files, lazy-loaded
    images with set sizes, and YouTube only loads when someone presses play.
