EVAN LEUCK - PORTFOLIO SITE (PREVIEW BUILD)
===========================================

What this is
------------
A rebuild of Evan Leuck's portfolio (was leuckafilm.carrd.co) as a plain HTML, CSS and
JavaScript site. It is published here as a preview at /evan-leuck/ and is marked
"noindex", so search engines ignore it until it moves to Evan's own domain.

Pages
-----
  index.html                 Home
  video/                     Video portfolio, plus one page per video (video/<name>/)
  photo/                     Photo portfolio, grouped
  services/                  Services and rates, plus one landing page each for
                             business video, event photography and YouTube editing
  about/                     Bio and experience (replaces the resume screenshot)
  contact/                   Form that opens an email addressed to Evan

How to change something
-----------------------
Do not edit the generated HTML by hand. Everything comes from this folder:

  _src/data.json             All content: videos, photos, services, prices, credits, FAQ
  _src/templates/            Page layouts
  assets/css/site.css        Styles
  assets/js/site.js          Scripts

After a change, rebuild and check:

  python3 _src/build.py      (needs: pip install jinja2)
  python3 _src/check.py      (titles, descriptions, headings, links, image sizes, structured data)

To add a video: copy one entry in "videos" in data.json, change the YouTube id ("yt"),
title, date, length in seconds and text. Order in the list is the order on the site.
The first video is the featured one.

Going live on Evan's domain
---------------------------
  1. In data.json set "site_url" to the domain (no trailing slash) and "preview" to false.
  2. Run build.py. It turns indexing on and writes sitemap.xml and robots.txt.
  3. Move the contents of this folder to the root of the new site.
  4. Add the domain to Google Search Console and submit sitemap.xml.

Still needed before launch
--------------------------
  * Original photo files. The photos still load from the old Carrd site, where they are
    only 416 pixels tall. Put originals in assets/img/photos/ and set "image_base".
  * A proper portrait of Evan.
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
  * Clicks on email links, video plays and form submits are pushed to "dataLayer", so
    Google Tag Manager, GA4 or Google Ads conversion tracking work as soon as a tag is added.
  * Speed: one small stylesheet and script, one self-hosted font file, lazy-loaded images
    with set sizes, and YouTube only loads when someone presses play.
