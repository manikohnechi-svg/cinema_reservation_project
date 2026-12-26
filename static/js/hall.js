// Velvet Hall: small behaviours shared by every page
(function () {
  'use strict';

  // menu on small screens
  var menu = document.querySelector('.menu'), nav = document.getElementById('nav');
  if (menu && nav) menu.addEventListener('click', function () {
    var open = nav.classList.toggle('is-open');
    menu.setAttribute('aria-expanded', open);
    menu.textContent = open ? 'Close' : 'Menu';
  });

  // dismiss notices
  document.querySelectorAll('.notice button').forEach(function (b) {
    b.addEventListener('click', function () { b.parentElement.remove(); });
  });

  // slideshow
  document.querySelectorAll('[data-slideshow]').forEach(function (show) {
    var slides = show.querySelectorAll('.slide'), lights = show.querySelectorAll('.spill__light'),
        films = show.querySelectorAll('.reel__film'), toggle = show.querySelector('[data-toggle]'),
        calm = window.matchMedia('(prefers-reduced-motion: reduce)'), at = 0, timer = null, playing = !calm.matches;
    if (slides.length < 2) return;

    function go(i) {
      at = (i + slides.length) % slides.length;
      [slides, lights].forEach(function (set) {
        set.forEach(function (el, k) { el.classList.toggle('is-on', k === at); });
      });
      films.forEach(function (el, k) { el.setAttribute('aria-current', k === at); });
    }
    function run() {
      clearInterval(timer);
      if (playing) timer = setInterval(function () { go(at + 1); }, 6500);
      toggle.textContent = playing ? 'Pause' : 'Play';
    }
    films.forEach(function (el, k) { el.addEventListener('click', function () { go(k); playing = false; run(); }); });
    toggle.addEventListener('click', function () { playing = !playing; run(); });
    calm.addEventListener('change', function () { if (calm.matches) { playing = false; run(); } });
    // hold still while someone is reading or tabbing through a slide
    var frame = show.querySelector('.screen__frame');
    ['mouseenter', 'focusin'].forEach(function (e) { frame.addEventListener(e, function () { clearInterval(timer); }); });
    ['mouseleave', 'focusout'].forEach(function (e) { frame.addEventListener(e, run); });
    run();
  });

  // seat picker: the number input stays the source of truth
  var map = document.querySelector('[data-seats]');
  if (map) {
    var input = document.getElementById('id_seat_count'), seats = map.querySelectorAll('.seat'),
        price = Number(map.dataset.price), wallet = Number(map.dataset.wallet),
        max = Math.min(10, Number(map.dataset.left)), fmt = new Intl.NumberFormat('en-US');
    var paint = function (typed) {
      var n = parseInt(input.value, 10);
      if (isNaN(n)) { if (typed) return; n = 1; }
      n = Math.max(1, Math.min(max, n));
      if (!typed || n !== parseInt(input.value, 10)) input.value = n;
      seats.forEach(function (s, k) { s.classList.toggle('is-on', k < n); s.setAttribute('aria-pressed', k + 1 === n); });
      document.getElementById('sumSeats').textContent = n;
      document.getElementById('sumTotal').textContent = fmt.format(n * price) + ' Toman';
      document.getElementById('sumShort').hidden = n * price <= wallet;
    };
    seats.forEach(function (s, k) {
      s.disabled = k >= max;
      s.addEventListener('click', function () { input.value = k + 1; paint(); });
    });
    map.querySelectorAll('[data-step]').forEach(function (b) {
      b.addEventListener('click', function () { input.value = (parseInt(input.value, 10) || 1) + Number(b.dataset.step); paint(); });
    });
    input.addEventListener('input', function () { paint(true); });
    input.addEventListener('change', function () { paint(); });
    paint();
  }

  // quick top-up amounts
  document.querySelectorAll('[data-amount]').forEach(function (b) {
    b.addEventListener('click', function () {
      var a = document.getElementById('id_amount'); a.value = b.dataset.amount; a.focus();
    });
  });

  // ask before sending a form marked data-confirm
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (form.dataset.sure || !window.HTMLDialogElement) return;
      e.preventDefault();
      var d = document.createElement('dialog'), h = document.createElement('h2'), p = document.createElement('p'),
          row = document.createElement('div'), yes = document.createElement('button'), no = document.createElement('button');
      h.textContent = form.dataset.confirm; p.textContent = form.dataset.confirmText || '';
      yes.className = 'btn btn--danger'; yes.textContent = form.dataset.confirmYes; yes.type = 'button';
      no.className = 'btn btn--quiet'; no.textContent = form.dataset.confirmNo; no.type = 'button'; no.autofocus = true;
      row.className = 'actions'; row.append(yes, no); d.append(h, p, row); document.body.append(d);
      yes.addEventListener('click', function () { form.dataset.sure = '1'; d.close(); form.submit(); });
      no.addEventListener('click', function () { d.close(); });
      d.addEventListener('close', function () { d.remove(); });
      d.showModal();
    });
  });
})();
