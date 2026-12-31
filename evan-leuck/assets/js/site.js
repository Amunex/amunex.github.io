/* Evan Leuck site scripts. No dependencies. Everything here is an enhancement:
   with JavaScript off, videos open on YouTube, photos open as files, and the contact form posts the ordinary way. */
(function () {
  'use strict';

  var doc = document;

  /* Marketing hooks: events land in dataLayer, so Google Tag Manager, GA4 or Google Ads
     conversion tracking can pick them up the day a tag is installed. Nothing is sent anywhere until then. */
  function track(name, data) {
    var layer = (window.dataLayer = window.dataLayer || []);
    var payload = { event: name };
    for (var k in data) { if (Object.prototype.hasOwnProperty.call(data, k)) payload[k] = data[k]; }
    layer.push(payload);
  }

  /* Header: condenses once the page has moved. */
  var header = doc.querySelector('[data-header]');
  if (header) {
    var setStuck = function () { header.classList.toggle('is-stuck', window.scrollY > 8); };
    setStuck();
    window.addEventListener('scroll', setStuck, { passive: true });
  }

  /* Mobile menu. */
  var menuBtn = doc.querySelector('[data-menu-btn]');
  var nav = doc.getElementById('nav');
  if (menuBtn && nav) {
    var closeMenu = function () { nav.classList.remove('is-open'); menuBtn.setAttribute('aria-expanded', 'false'); };
    menuBtn.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMenu(); });
    doc.addEventListener('click', function (e) {
      if (!nav.contains(e.target) && !menuBtn.contains(e.target)) closeMenu();
    });
  }

  /* Before and after pictures: the line follows the finger, the mouse or the arrow keys. */
  Array.prototype.forEach.call(doc.querySelectorAll('[data-compare]'), function (box) {
    var range = box.querySelector('input[type="range"]');
    var move = function () { box.style.setProperty('--at', range.value + '%'); };
    range.addEventListener('input', move);
    move();
  });

  /* Opened straight from a folder on a computer (not from a web address), YouTube will not play inside the page.
     There, every video opens on YouTube in a new tab instead. */
  var fromFolder = window.location.protocol === 'file:';
  if (fromFolder) {
    Array.prototype.forEach.call(doc.querySelectorAll('a.player[data-yt]'), function (a) { a.target = '_blank'; a.rel = 'noopener'; });
    Array.prototype.forEach.call(doc.querySelectorAll('[data-watch]'), function (holder) {
      var a = doc.createElement('a');
      a.className = holder.className;
      a.href = 'https://www.youtube.com/watch?v=' + encodeURIComponent(holder.getAttribute('data-yt'));
      a.target = '_blank';
      a.rel = 'noopener';
      a.setAttribute('aria-label', 'Play on YouTube: ' + (holder.getAttribute('data-title') || 'video'));
      a.innerHTML = '<img alt="" width="1280" height="720"><span class="player__play"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg></span>';
      a.querySelector('img').src = holder.getAttribute('data-thumb');
      holder.replaceWith(a);
    });
  }

  /* Video: the thumbnail is a link to YouTube. A click swaps in the player, so no YouTube code loads until someone presses play. */
  doc.addEventListener('click', function (e) {
    var link = e.target.closest ? e.target.closest('a.player[data-yt]') : null;
    if (!link || fromFolder || e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return;
    e.preventDefault();
    var id = link.getAttribute('data-yt');
    var title = link.getAttribute('data-title') || 'Video';
    var holder = doc.createElement('div');
    holder.className = link.className;
    var frame = doc.createElement('iframe');
    frame.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0';
    frame.title = title;
    frame.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture';
    frame.allowFullscreen = true;
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    holder.appendChild(frame);
    link.replaceWith(holder);
    frame.focus();
    track('video_play', { video: title });
  });

  /* Photos: lightbox built on <dialog>. */
  var shots = Array.prototype.slice.call(doc.querySelectorAll('a[data-lb]'));
  if (shots.length && typeof HTMLDialogElement === 'function') {
    var box = doc.createElement('dialog');
    box.className = 'lightbox';
    box.setAttribute('aria-label', 'Photo viewer');
    var icon = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + d + '"/></svg>'; };
    box.innerHTML =
      '<button class="lb-btn lb-btn--close" type="button" aria-label="Close photo viewer">' + icon('M6 6l12 12M18 6L6 18') + '</button>' +
      '<button class="lb-btn lb-btn--prev" type="button" aria-label="Previous photo">' + icon('M15 5l-7 7 7 7') + '</button>' +
      '<figure><img alt=""><figcaption><span aria-hidden="true"></span> <span class="lb-count"></span></figcaption></figure>' +
      '<button class="lb-btn lb-btn--next" type="button" aria-label="Next photo">' + icon('M9 5l7 7-7 7') + '</button>';
    doc.body.appendChild(box);
    var img = box.querySelector('img');
    var cap = box.querySelector('figcaption span');
    var count = box.querySelector('.lb-count');
    var at = 0;
    var show = function (i) {
      at = (i + shots.length) % shots.length;
      var a = shots[at];
      var w = parseInt(a.getAttribute('data-w'), 10) || 0;
      img.style.width = w ? 'min(100%, ' + Math.round(w * 1.5) + 'px)' : '';
      img.src = a.href;
      img.alt = a.getAttribute('data-alt') || '';
      cap.textContent = img.alt;
      count.textContent = (at + 1) + ' of ' + shots.length;
    };
    shots.forEach(function (a, i) {
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return;
        e.preventDefault();
        show(i);
        box.showModal();
        track('photo_open', { photo: a.getAttribute('data-alt') || '' });
      });
    });
    box.querySelector('.lb-btn--close').addEventListener('click', function () { box.close(); });
    box.querySelector('.lb-btn--prev').addEventListener('click', function () { show(at - 1); });
    box.querySelector('.lb-btn--next').addEventListener('click', function () { show(at + 1); });
    box.addEventListener('click', function (e) { if (e.target === box) box.close(); });
    box.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') show(at - 1);
      if (e.key === 'ArrowRight') show(at + 1);
    });
    var fromX = null;                                    // phones: swipe left or right for the next photo
    box.addEventListener('touchstart', function (e) { fromX = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
    box.addEventListener('touchend', function (e) {
      if (fromX === null) return;
      var dx = e.changedTouches[0].clientX - fromX;
      fromX = null;
      if (Math.abs(dx) > 45) show(at + (dx < 0 ? 1 : -1));
    });
    box.addEventListener('close', function () { if (shots[at]) shots[at].focus(); });
  }

  /* Services page: mark the service in view in the sticky index. */
  var indexLinks = Array.prototype.slice.call(doc.querySelectorAll('[data-service-index] a'));
  if (indexLinks.length && 'IntersectionObserver' in window) {
    var byId = {};
    indexLinks.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        indexLinks.forEach(function (a) { a.classList.remove('is-current'); });
        if (byId[en.target.id]) byId[en.target.id].classList.add('is-current');
      });
    }, { rootMargin: '-35% 0px -55% 0px' });
    Object.keys(byId).forEach(function (id) { var el = doc.getElementById(id); if (el) seen.observe(el); });
  }

  /* Contact form: sends by itself through a form-to-email service and lands in Evan's inbox. No email app opens.
     Without JavaScript the same form posts normally and the visitor lands on contact/sent/. */
  var form = doc.querySelector('form[data-inquiry]');
  if (form) {
    var want = new URLSearchParams(window.location.search).get('service');
    if (want) {
      Array.prototype.forEach.call(form.querySelectorAll('select[name="Service"] option'), function (o) {
        if (o.getAttribute('data-slug') === want) o.selected = true;
      });
    }
    var status = form.querySelector('[data-status]');
    var sendBtn = form.querySelector('[data-send]');
    var done = doc.querySelector('[data-done]');
    var to = form.getAttribute('data-to');
    var say = function (text, withAddress) {
      status.textContent = text;
      if (!withAddress) return;
      var a = doc.createElement('a');
      a.href = 'mailto:' + to;
      a.textContent = to;
      status.appendChild(doc.createTextNode(' '));
      status.appendChild(a);
      status.appendChild(doc.createTextNode('.'));
    };
    form.addEventListener('submit', function (e) {
      if (!window.fetch || !window.FormData) return;     // very old browser: let the plain form post go ahead
      e.preventDefault();
      if (form.getAttribute('aria-busy') === 'true') return;
      var f = new FormData(form);
      var get = function (k) { return String(f.get(k) || '').trim(); };
      if (get('_gotcha')) return;                        // the hidden box was filled in: a bot, not a person
      var service = get('Service');
      var message = new FormData();
      message.append('Name', get('Name'));
      message.append('email', get('email'));
      message.append('Service', service);
      ['Date or deadline', 'Where'].forEach(function (k) { if (get(k)) message.append(k, get(k)); });
      message.append('Project', get('Project'));
      message.append('_subject', service + ' inquiry from ' + get('Name'));
      message.append('_replyto', get('email'));
      sendBtn.disabled = true;
      form.setAttribute('aria-busy', 'true');
      say('Sending your message…');
      // Give up after 25 seconds instead of leaving the visitor waiting on a service that has stopped answering.
      var ctl = window.AbortController ? new AbortController() : null;
      var timer = ctl ? window.setTimeout(function () { ctl.abort(); }, 25000) : 0;
      fetch(form.action, {
        method: 'POST',
        headers: { Accept: 'application/json' },
        body: message,
        signal: ctl ? ctl.signal : undefined
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (body) { return { ok: r.ok, body: body || {} }; });
      }).then(function (res) {
        window.clearTimeout(timer);
        if (!res.ok || res.body.ok !== true) throw new Error((res.body.error && (res.body.error.code || res.body.error)) || 'not sent');
        form.hidden = true;
        if (done) {
          var first = get('Name').split(' ')[0];
          done.querySelector('[data-done-name]').textContent = first ? ', ' + first : '';
          done.querySelector('[data-done-email]').textContent = ' to ' + get('email');
          var waiting = res.body.pending === 'confirmation';
          done.querySelector('[data-done-text]').hidden = waiting;
          done.querySelector('[data-done-waiting]').hidden = !waiting;
          done.hidden = false;
          done.focus({ preventScroll: true });
          done.scrollIntoView({ block: 'center' });
        }
        track('inquiry_submit', { service: service });
      }).catch(function (err) {
        window.clearTimeout(timer);
        sendBtn.disabled = false;
        form.removeAttribute('aria-busy');
        say('That did not send. Nothing you wrote is lost: try again in a moment, or email Evan at', true);
        track('inquiry_error', { reason: String((err && err.message) || err).slice(0, 80) });
      });
    });
  }

  doc.addEventListener('click', function (e) {
    var mail = e.target.closest ? e.target.closest('a[href^="mailto:"]') : null;
    if (mail) track('email_click', { location: window.location.pathname });
    var file = e.target.closest ? e.target.closest('a[download]') : null;
    if (file) track('file_download', { file: (file.getAttribute('href') || '').split('/').pop() });
  });
})();
