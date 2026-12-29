/* Quality Asphalt Paving site script. No libraries. */
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Mobile menu */
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) { nav.classList.remove('open'); toggle.setAttribute('aria-expanded', 'false'); }
    });
  }

  /* Winding road draws as you scroll */
  var road = document.querySelector('[data-road]');
  if (road) {
    var mask = road.querySelector('.road-draw-mask');
    var stops = road.querySelectorAll('.road-stop');
    if (reduce || !('IntersectionObserver' in window)) {
      road.classList.add('is-static');
    } else {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
      }, { threshold: 0.25 });
      stops.forEach(function (s) { io.observe(s); });
      var ticking = false;
      /* Map the road's height to its length, so the paved end sits level with the
         same spot on screen the whole way down and finishes in view. */
      var table = [];
      try {
        var total = mask.getTotalLength();
        for (var i = 0; i <= 200; i++) {
          var len = total * i / 200;
          table.push([mask.getPointAtLength(len).y / 1000, i / 200]);
        }
      } catch (e) { table = []; }
      var lengthAt = function (y) {
        if (!table.length) return y;
        for (var j = 1; j < table.length; j++) {
          if (table[j][0] >= y) {
            var a = table[j - 1], b = table[j];
            var t = b[0] === a[0] ? 0 : (y - a[0]) / (b[0] - a[0]);
            return a[1] + (b[1] - a[1]) * t;
          }
        }
        return 1;
      };
      var draw = function () {
        ticking = false;
        var r = road.getBoundingClientRect();
        var vh = window.innerHeight;
        var p = (vh * 0.6 - r.top) / r.height;
        p = Math.max(0, Math.min(1, p));
        mask.style.strokeDashoffset = String(1 - lengthAt(p));
      };
      window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(draw); } }, { passive: true });
      window.addEventListener('resize', draw);
      draw();
    }
  }

  /* Count up the years */
  var counter = document.querySelector('[data-count]');
  if (counter && !reduce && 'IntersectionObserver' in window) {
    var end = parseInt(counter.getAttribute('data-count'), 10);
    var cio = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      cio.disconnect();
      var t0 = null;
      var step = function (t) {
        if (!t0) t0 = t;
        var k = Math.min(1, (t - t0) / 1200);
        counter.textContent = Math.round(end * (1 - Math.pow(1 - k, 3)));
        if (k < 1) requestAnimationFrame(step);
      };
      counter.textContent = '0';
      requestAnimationFrame(step);
    }, { threshold: 0.6 });
    cio.observe(counter);
  }

  /* Project picker fills the form */
  var form = document.querySelector('.estimate-form');
  document.querySelectorAll('[data-pick]').forEach(function (b) {
    b.addEventListener('click', function () {
      var sel = document.getElementById('f-type');
      if (sel) sel.value = b.getAttribute('data-pick');
      var target = document.getElementById('estimate');
      if (target) target.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
      if (form) { form.classList.remove('flash'); void form.offsetWidth; form.classList.add('flash'); }
      setTimeout(function () { var n = document.getElementById('f-name'); if (n) n.focus({ preventScroll: true }); }, reduce ? 0 : 650);
    });
  });

  /* Square-foot helper */
  if (form) {
    var l = form.querySelector('[data-sq="l"]');
    var w = form.querySelector('[data-sq="w"]');
    var out = form.querySelector('[data-sq-out]');
    var calc = function () {
      var a = parseFloat(l.value), b = parseFloat(w.value);
      out.textContent = (a > 0 && b > 0) ? 'feet = about ' + Math.round(a * b).toLocaleString() + ' sq ft' : 'feet';
    };
    if (l && w && out) { l.addEventListener('input', calc); w.addEventListener('input', calc); }

    var status = form.querySelector('.form-status');
    var button = form.querySelector('button[type="submit"]');
    var sending = false;
    var say = function (t) { if (status) status.textContent = t; };
    var val = function (n) { var f = form.elements[n]; return f ? String(f.value).trim() : ''; };
    /* up to 5 requests an hour from one visitor */
    var recent = function () {
      try { return JSON.parse(localStorage.getItem('qapSent') || '[]').filter(function (t) { return t > Date.now() - 3600000; }); } catch (err) { return []; }
    };

    /* The result opens as a pop-up, so nobody misses whether the request went through.
       It stays until it's closed: the button, a tap outside or the Escape key. */
    var TEL = '<a href="tel:+13075877283">(307) 587-7283</a>';
    var RESULT = {
      sent: {
        title: 'Thanks, your request is on its way',
        text: "If you don't hear back within one business day, please call the office at " + TEL + '.',
        icon: '<path d="M14 25.5l7 7 14-15.5"/>',
        buttons: '<button class="btn btn-teal" type="button" data-close>Close</button>'
      },
      failed: {
        title: "Your request didn't go through",
        text: 'Please call the office and tell us about your project.',
        icon: '<path d="M24 13v14M24 34.5v.5"/>',
        buttons: '<a class="btn btn-teal pop-call" href="tel:+13075877283">Call (307) 587-7283</a>' +
          '<button class="pop-close" type="button" data-close>Close</button>'
      }
    };
    var showResult = function (kind, back, note) {
      var r = RESULT[kind];
      var box = document.createElement('dialog');
      if (!box.showModal) { say((r.title + '. ' + r.text).replace(/<[^>]+>/g, '')); return; } /* old browser: the line under the button */
      say('');
      var old = document.querySelector('.form-pop');
      if (old) old.remove(); /* a later answer takes the place of the first */
      box.className = 'form-pop is-' + kind;
      box.setAttribute('aria-labelledby', 'pop-title');
      box.setAttribute('aria-describedby', 'pop-text');
      box.innerHTML = '<div class="pop-card"><svg class="pop-icon" viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="24"/>' + r.icon + '</svg>' +
        '<h2 id="pop-title" tabindex="-1">' + r.title + '</h2><p id="pop-text">' + r.text + '</p>' +
        (note ? '<p class="pop-note">' + note + '</p>' : '') + '<div class="pop-buttons">' + r.buttons + '</div></div>';
      document.body.appendChild(box);
      /* someone still tapping the page while it sent shouldn't close this before seeing it */
      var opened = Date.now(), outside = false;
      box.addEventListener('pointerdown', function (e) { outside = e.target === box; });
      box.addEventListener('click', function (e) {
        if (e.target.closest('[data-close]') || (e.target === box && outside && Date.now() - opened > 700)) box.close();
      });
      box.addEventListener('close', function () {
        document.documentElement.classList.remove('pop-open');
        box.remove();
        if (back) back.focus({ preventScroll: true });
      });
      /* hold the page still, with room for the scrollbar so nothing shifts */
      if (!old) document.documentElement.style.setProperty('--pop-gap', window.innerWidth - document.documentElement.clientWidth + 'px');
      document.documentElement.classList.add('pop-open');
      box.showModal();
      box.querySelector('h2').focus({ preventScroll: true }); /* read out first, and a second press of Enter can't close it */
    };
    if (/[?&]sent=1/.test(location.search)) { /* back from FormSubmit's own page */
      if (window.history && history.replaceState) history.replaceState(null, '', location.pathname + location.hash);
      showResult('sent');
    }
    /* preview only: look at each pop-up without sending anything */
    form.querySelectorAll('[data-show-result]').forEach(function (b) {
      b.addEventListener('click', function () { showResult(b.getAttribute('data-show-result'), b); });
    });

    form.addEventListener('submit', function (e) {
      if (form.querySelector('[name="_honey"]').value) { e.preventDefault(); return; }
      if (form.getAttribute('data-preview') === 'true') {
        e.preventDefault();
        showResult('sent', button, 'This is the preview site, so nothing was sent.');
        return;
      }
      if (!window.fetch) return; /* old browser: the form posts by itself */
      e.preventDefault();
      if (sending) return;
      if (!/\d{3}.*\d{4}/.test(val('phone'))) { say('Please add a phone number with the area code.'); form.elements.phone.focus(); return; }
      var past = recent();
      if (past.length >= 5) { showResult('failed', button); return; }
      var pick = form.elements.project_type;
      var size = val('length_ft') && val('width_ft') ? val('length_ft') + ' x ' + val('width_ft') + ' ft' : '(not given)';
      var data = {
        _subject: 'Estimate request: ' + val('name'), _template: 'table', _captcha: 'false',
        Project: pick.options[pick.selectedIndex].text, Name: val('name'), Phone: val('phone'),
        Email: val('email') || '(none given)', Location: val('location'), Size: size, Notes: val('message') || '(nothing written)'
      };
      if (val('email')) data._replyto = val('email');
      sending = true; button.disabled = true; say('Sending...');
      var shown = '';
      var done = function (kind) {
        if (shown === kind) return;
        if (!shown) { sending = false; button.disabled = false; }
        if (kind === 'sent') { form.reset(); if (out) out.textContent = 'feet'; }
        shown = kind;
        showResult(kind, button);
      };
      /* FormSubmit can take up to two minutes to answer. Never cancel the request: say it's on its way after a
         short wait, and if FormSubmit does turn it down later, the pop-up changes to say so. */
      var timer = setTimeout(function () { done('sent'); }, 8000);
      try { localStorage.setItem('qapSent', JSON.stringify(past.concat(Date.now()))); } catch (err) {}
      fetch('https://formsubmit.co/ajax/' + form.action.split('/').pop(), {
        method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(data), keepalive: true
      }).then(function (r) {
        return r.json().then(function (j) { return r.ok && String(j.success) === 'true'; }, function () { return false; });
      }).then(function (ok) {
        clearTimeout(timer);
        done(ok ? 'sent' : 'failed');
      }).catch(function () {
        /* no answer at all: only a quick one means it never left */
        clearTimeout(timer);
        if (!shown) done('failed');
      });
    });
  }

  /* Work reel: arrows + drag to scroll */
  var reel = document.querySelector('[data-reel]');
  if (reel) {
    var by = function (dir) { reel.scrollBy({ left: dir * reel.clientWidth * 0.8, behavior: reduce ? 'auto' : 'smooth' }); };
    var p = document.querySelector('[data-reel-prev]');
    var n = document.querySelector('[data-reel-next]');
    if (p) p.addEventListener('click', function () { by(-1); });
    if (n) n.addEventListener('click', function () { by(1); });
    var down = false, sx = 0, sl = 0, moved = false;
    reel.addEventListener('pointerdown', function (e) {
      if (e.pointerType !== 'mouse') return;
      down = true; moved = false; sx = e.clientX; sl = reel.scrollLeft; reel.classList.add('dragging');
    });
    window.addEventListener('pointermove', function (e) {
      if (!down) return;
      var dx = e.clientX - sx;
      if (Math.abs(dx) > 4) moved = true;
      reel.scrollLeft = sl - dx;
    });
    window.addEventListener('pointerup', function () { if (down) { down = false; reel.classList.remove('dragging'); } });
    reel.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { by(1); e.preventDefault(); }
      if (e.key === 'ArrowLeft') { by(-1); e.preventDefault(); }
    });
  }

  /* Review carousel: swipe and arrows */
  document.querySelectorAll('[data-carousel]').forEach(function (c) {
    var track = c.querySelector('[data-track]');
    var slides = track.children.length;
    if (slides < 2) return;
    var i = 0;
    var go = function (k) { i = (k + slides) % slides; track.style.transform = 'translateX(' + (-100 * i) + '%)'; };
    c.querySelector('[data-prev]').addEventListener('click', function () { go(i - 1); });
    c.querySelector('[data-next]').addEventListener('click', function () { go(i + 1); });
    var x0 = null;
    track.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    track.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) go(i + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  });
})();

/* Paving rail: the crew drives down the left edge as the page scrolls,
   laying hot mix behind the paver and finished asphalt behind the roller. */
(function () {
  var rail = document.querySelector('.pave-rail');
  if (!rail) return;
  var crew = rail.querySelector('.pr-crew');
  var mat = rail.querySelector('.pr-mat');
  var done = rail.querySelector('.pr-done');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  /* points on the crew photo, as a share of its height: back of the paver's screed, middle of the roller */
  var SCREED = 0.39, ROLLER = 0.147;
  var ticking = false;

  function place() {
    ticking = false;
    var railH = rail.clientHeight;
    var crewH = crew.offsetHeight;
    if (!railH || !crewH) return;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var p = reduce ? 1 : (max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 1);
    var y = p * (railH - crewH);
    crew.style.transform = 'translate3d(0,' + y.toFixed(1) + 'px,0)';
    var matEnd = y + crewH * SCREED;
    var doneEnd = y + crewH * ROLLER;
    mat.style.clipPath = 'inset(0 0 ' + Math.max(0, railH - matEnd).toFixed(1) + 'px 0)';
    done.style.clipPath = 'inset(0 0 ' + Math.max(0, railH - doneEnd).toFixed(1) + 'px 0)';
    rail.classList.toggle('is-finished', p > 0.995);
  }
  function req() { if (!ticking) { ticking = true; window.requestAnimationFrame(place); } }
  place();
  if (!reduce) window.addEventListener('scroll', req, { passive: true });
  window.addEventListener('resize', req);
  window.addEventListener('load', req);
})();
