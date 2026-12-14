// The paper pages (About, The street): pixel-stepped motion over the white sheet.
// Everything here is decoration: without it, or under reduced motion, every word is simply there.
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const root = document.documentElement;

  // the title drops in letter by letter
  document.querySelectorAll('h1 .l1, h1 em').forEach((el, w) => {
    const text = el.textContent; el.textContent = ''; el.setAttribute('aria-label', text);
    [...text].forEach((c, i) => {
      const s = document.createElement('span'); s.className = 'ch'; s.setAttribute('aria-hidden', 'true');
      s.textContent = c; s.style.setProperty('--i', i + w * 6); el.appendChild(s);
    });
  });

  // sections step in once, the first time they come into view
  const parts = [...document.querySelectorAll('main section')];
  const seen = (el) => { el.classList.add('in'); el.dispatchEvent(new CustomEvent('in')); };
  if (still || !('IntersectionObserver' in window)) parts.forEach(seen);
  else {
    const io = new IntersectionObserver((es) => es.forEach(e => { if (e.isIntersecting) { seen(e.target); io.unobserve(e.target); } }), { rootMargin: '0px 0px -12% 0px' });
    parts.forEach(p => io.observe(p));
  }

  // the header cat: asleep; it wakes under the pointer and carries a letter when tapped
  const head = document.querySelector('header'), canvas = document.getElementById('cat');
  const cat = window.makeCat && canvas && makeCat(canvas);
  if (cat) {
    cat.set('sleep');
    let hold = 0;
    head.addEventListener('pointerenter', () => { if (!hold) cat.set('alert'); });
    head.addEventListener('pointerleave', () => { if (!hold) cat.set('sleep'); });
    canvas.style.cursor = 'pointer';
    canvas.addEventListener('click', () => { clearTimeout(hold); cat.set('letter'); hold = setTimeout(() => { hold = 0; cat.set('sleep'); }, 2600); });
  }

  // About: the cat carries an envelope from the phone to the screen, while the strip is on screen
  const relay = document.querySelector('.relay canvas');
  if (relay && window.makeCat) {
    const c = makeCat(relay); c.set('letter');
    const strip = relay.closest('.relay');
    const far = () => strip.style.setProperty('--far', Math.max(80, strip.clientWidth - 200) + 'px');   // from the phone to the screen
    far(); addEventListener('resize', far);
    if (!still) {
      const io = new IntersectionObserver(([e]) => strip.classList.toggle('run', e.isIntersecting));
      io.observe(strip);
    }
  }

  // The street: rain over the street band
  const band = document.querySelector('.band'), rain = band && band.querySelector('canvas');
  if (rain && !still) {
    const g = rain.getContext('2d'); let drops = [], on = false, w = 0, h = 0;
    const size = () => {
      w = rain.width = band.clientWidth; h = rain.height = band.clientHeight;
      drops = Array.from({ length: Math.round(w * h / 5200) }, () => ({ x: Math.random() * w, y: Math.random() * h, v: 7 + Math.random() * 7, l: 8 + Math.random() * 14 }));
    };
    const tick = () => {
      if (!on) return;
      g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(210,225,255,.38)'; g.lineWidth = 1; g.beginPath();
      for (const d of drops) {
        d.y += d.v; d.x -= d.v * .12;
        if (d.y > h) { d.y = -d.l; d.x = Math.random() * (w + 40); }
        g.moveTo(d.x, d.y); g.lineTo(d.x + d.l * .12, d.y - d.l);
      }
      g.stroke(); requestAnimationFrame(tick);
    };
    size(); addEventListener('resize', size);
    new IntersectionObserver(([e]) => { const was = on; on = e.isIntersecting && !document.hidden; if (on && !was) tick(); }).observe(band);
  }

  // The street: the night's message is typed onto the poster, held, and then forgotten
  const note = document.querySelector('.story .note');
  if (note) {
    const text = note.textContent.trim(), sec = note.closest('section');
    const quiet = 'Whisper to the cat.';
    const again = document.createElement('button'); again.type = 'button'; again.className = 'again'; again.textContent = 'read it again';
    note.after(again); again.hidden = true;
    note.setAttribute('aria-label', text);
    let timer = 0;
    const play = () => {
      clearTimeout(timer); again.hidden = true; note.classList.remove('gone'); note.classList.add('typing');
      let i = 0;
      const type = () => {
        note.textContent = text.slice(0, ++i);
        if (i < text.length) timer = setTimeout(type, 38 + (/[.,]/.test(text[i - 1]) ? 260 : 0));
        else { note.classList.remove('typing'); timer = setTimeout(forget, 7000); }   // seven seconds later, the poster forgets
      };
      note.textContent = ''; type();
    };
    const forget = () => { note.classList.add('gone'); timer = setTimeout(() => { note.textContent = quiet; note.classList.remove('gone'); note.classList.add('quiet'); again.hidden = false; }, 900); };
    again.addEventListener('click', () => { note.classList.remove('quiet'); play(); });
    if (!still) {
      note.textContent = ' ';
      const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); play(); } }, { threshold: .9 });
      io.observe(note);
    }
  }
})();
