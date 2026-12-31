/* The film strip on the home page. Photos are dealt like a pack of cards: shuffled, each one used before any
   comes round again, and never two copies on the strip at once. One photo to a frame, all the same size. Runs before the first paint, so nothing jumps. */
(function () {
  var strip = document.querySelector('[data-strip]'), data = document.getElementById('strip-photos');
  if (!strip || !data) return;
  var reel = strip.querySelector('.strip__reel'), pics = JSON.parse(data.textContent);
  var slots = [], deck = [], next = null;

  function shuffle(a) {
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  function deal() {
    var busy = slots.map(function (s) { return s.photo; });
    if (next !== null) busy.push(next);
    for (var tries = 0; tries < 2; tries++) {
      for (var k = 0; k < deck.length; k++) if (busy.indexOf(deck[k]) < 0) return deck.splice(k, 1)[0];
      deck = deck.concat(shuffle(pics.map(function (p, i) { return i; })));
    }
    return deck.shift();                                   /* a screen wider than all the photos together */
  }
  function picture(p) {
    var img = new Image();
    img.decoding = 'async';
    img.sizes = '(max-width: 760px) 168px, 272px';
    img.srcset = p.set;
    img.src = p.src;
    return img;
  }
  function put(slot, i) {
    var p = pics[i], a = document.createElement('a'), img = picture(p), label = document.createElement('span');
    slot.photo = i;
    a.className = 'frame__pic'; a.href = p.href; a.tabIndex = -1;
    img.alt = p.alt; img.width = 272; img.height = 181; img.draggable = false;
    label.className = 'frame__label'; label.textContent = p.label;
    a.appendChild(img); a.appendChild(label);
    slot.li.textContent = '';
    slot.li.appendChild(a);
  }
  /* As many frames as the screen needs, plus two waiting off the right-hand edge. An even number, so the edge print alternates. */
  function setUp() {
    var pitch = parseFloat(getComputedStyle(strip).getPropertyValue('--pitch')) || 288;
    var need = Math.ceil(strip.offsetWidth / pitch) + 2;
    need += need % 2;
    if (need === slots.length) return;
    while (slots.length > need) reel.removeChild(slots.pop().li);
    while (slots.length < need) {
      var li = reel.children[slots.length] || reel.appendChild(document.createElement('li'));
      li.className = 'frame';
      var slot = { li: li, photo: -1 };
      slots.push(slot);
      put(slot, deal());
    }
    while (reel.children.length > need) reel.removeChild(reel.lastElementChild);
    strip.style.setProperty('--n', need);
    slots.forEach(function (s, k) { s.li.style.setProperty('--i', need - 1 - k); });
    reel.classList.add('is-setting'); void reel.offsetWidth; reel.classList.remove('is-setting');   /* all frames start together */
    if (next === null) { next = deal(); picture(pics[next]); }
  }
  /* A frame that has left on the left comes back on the right with the next photo, already loaded. */
  reel.addEventListener('animationiteration', function (e) {
    var slot = slots.filter(function (s) { return s.li === e.target; })[0];
    if (!slot) return;
    var now = next;
    slot.photo = -1;
    next = null;
    put(slot, now);
    next = deal();
    picture(pics[next]);
  });
  setUp();

  var wait;
  window.addEventListener('resize', function () { cancelAnimationFrame(wait); wait = requestAnimationFrame(setUp); });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) { strip.classList.toggle('is-away', !en[0].isIntersecting); }, { rootMargin: '120px' }).observe(strip);
  }
  var btn = document.querySelector('[data-strip-pause]');
  if (btn) {
    btn.hidden = false;
    btn.addEventListener('click', function () {
      var off = strip.classList.toggle('is-paused');
      btn.setAttribute('aria-label', off ? 'Play the film strip' : 'Pause the film strip');
      btn.classList.toggle('is-off', off);
    });
  }
})();
