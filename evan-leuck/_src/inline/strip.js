/* The film strip on the home page. Photos are dealt like a pack of cards: shuffled, each one used before any
   comes round again, and never two copies on the strip at once. Runs before the first paint, so nothing jumps. */
(function () {
  var strip = document.querySelector('[data-strip]'), data = document.getElementById('strip-photos');
  if (!strip || !data) return;
  var reel = strip.querySelector('.strip__reel'), pics = JSON.parse(data.textContent);
  var slots = [], deck = [], next = [];

  function shuffle(a) {
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  /* One card is one frame: a wide photo, or two upright photos side by side, paired up differently every time. */
  function newDeck() {
    var tall = [], cards = [];
    pics.forEach(function (p, i) { if (p.tall) tall.push(i); else cards.push([i]); });
    shuffle(tall);
    while (tall.length > 1) cards.push([tall.pop(), tall.pop()]);
    return shuffle(cards);
  }
  function deal() {
    var busy = next.slice();
    slots.forEach(function (s) { busy = busy.concat(s.card); });
    var isFree = function (card) { return card.every(function (i) { return busy.indexOf(i) < 0; }); };
    for (var tries = 0; tries < 3; tries++) {
      for (var k = 0; k < deck.length; k++) if (isFree(deck[k])) return deck.splice(k, 1)[0];
      deck = deck.concat(newDeck());
    }
    return deck.shift();                                   /* a screen wider than all the photos together */
  }
  function picture(p) {
    var img = new Image();
    img.decoding = 'async';
    if (p.set) { img.sizes = '316px'; img.srcset = p.set; }
    img.src = p.src;
    return img;
  }
  function put(slot, card) {
    slot.card = card;
    slot.li.textContent = '';
    card.forEach(function (i) {
      var p = pics[i], a = document.createElement('a'), img = picture(p), label = document.createElement('span');
      a.className = 'frame__pic'; a.href = p.href; a.tabIndex = -1;
      img.alt = p.alt; img.width = p.tall ? 154 : 316; img.height = 178; img.draggable = false;
      label.className = 'frame__label'; label.textContent = p.label;
      a.appendChild(img); a.appendChild(label); slot.li.appendChild(a);
    });
  }
  /* As many frames as the screen needs, plus two waiting off the right-hand edge. An even number, so the edge print alternates. */
  function setUp() {
    var pitch = parseFloat(getComputedStyle(strip).getPropertyValue('--pitch')) || 324;
    var need = Math.ceil(strip.offsetWidth / pitch) + 2;
    need += need % 2;
    if (need === slots.length) return;
    while (slots.length > need) reel.removeChild(slots.pop().li);
    while (slots.length < need) {
      var li = reel.children[slots.length] || reel.appendChild(document.createElement('li'));
      li.className = 'frame';
      var slot = { li: li, card: [] };
      slots.push(slot);
      put(slot, deal());
    }
    while (reel.children.length > need) reel.removeChild(reel.lastElementChild);
    strip.style.setProperty('--n', need);
    slots.forEach(function (s, k) { s.li.style.setProperty('--i', need - 1 - k); });
    reel.classList.add('is-setting'); void reel.offsetWidth; reel.classList.remove('is-setting');   /* all frames start together */
    if (!next.length) { next = deal(); next.forEach(function (i) { picture(pics[i]); }); }
  }
  /* A frame that has left on the left comes back on the right with the next photo, already loaded. */
  reel.addEventListener('animationiteration', function (e) {
    var slot = slots.filter(function (s) { return s.li === e.target; })[0];
    if (!slot) return;
    slot.card = [];
    put(slot, next);
    next = [];
    next = deal();
    next.forEach(function (i) { picture(pics[i]); });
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
