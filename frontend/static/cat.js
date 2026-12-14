// The cat: a procedural pixel sprite (48×48), original art for QRSLB, shared by the phone page.
// (The desktop page keeps its own copy inline, wired to the poster's sticker.)
// makeCat(canvas).set('idle' | 'alert' | 'listen' | 'letter' | 'sleep')
(function () {
const PAL = {
  o: '#3A1030',  // outline, plum
  w: '#FFFFFF',  // fur
  l: '#E4D8F0',  // fur in shadow
  p: '#FFC2DA',  // pink: inner ears, beans, blush
  m: '#F0287A',  // magenta: collar, nose, tail tip
  e: '#2A0B26',  // eyes
  h: '#FFFFFF',  // eye shine
  a: '#FFB000',  // amber: bell, sparkle, seal
  q: '#C9B6DA',  // soft inner line
  c: '#00B8E6',  // cyan: the whisper
};
const G = 48;

const ell = (x, y, cx, cy, rx, ry) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1;
function cap(x, y, ax, ay, bx, by, r) {
  const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)));
  return (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 <= r * r;
}
function tri(x, y, a, b, c) {
  const s = (p, q, r) => (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1]);
  const d1 = s([x, y], a, b), d2 = s([x, y], b, c), d3 = s([x, y], c, a);
  return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
}
const shrink = (t, k) => { const cx = (t[0][0] + t[1][0] + t[2][0]) / 3, cy = (t[0][1] + t[1][1] + t[2][1]) / 3; return t.map(([x, y]) => [cx + (x - cx) * k, cy + (y - cy) * k]); };
const ease = (u) => u < 0 ? 0 : u > 1 ? 1 : u * u * (3 - 2 * u);

// pose for a mode at time t (seconds)
function pose(mode, t) {
  const P = { hx: 0, hy: 0, earL: [0, 0], earR: [0, 0], paw: 0, tail: t * 1.8, tailAmp: 2, blink: (t % 4.3) < .14,
              sleep: false, letter: false, sparkle: false, whisper: false, tap: false };
  if (mode === 'idle') {
    const u = t % 5.2;                       // bat the poster every few seconds
    if (u < 1.5) {
      P.paw = u < .45 ? ease(u / .45) : u < .95 ? 1 - .12 * Math.abs(Math.sin((u - .45) * 12)) : 1 - ease((u - .95) / .5);
      P.hx = Math.round(P.paw); P.hy = -Math.round(P.paw);
      P.tap = u >= .45 && u < .55;
    }
  } else if (mode === 'alert') {
    P.hy = -1; P.earL = [0, -1]; P.earR = [0, -1]; P.sparkle = (t % .8) < .5; P.tailAmp = 3.5; P.tail = t * 4;
  } else if (mode === 'listen') {
    P.hx = 2; P.hy = (t % 3) < 1.5 ? 0 : 1; P.earR = [2, 2]; P.whisper = true;
    if ((t % 2.6) < .15) P.earR = [3, 3];
  } else if (mode === 'letter') {
    P.hy = -1; P.letter = true; P.sparkle = (t % 1) < .6; P.tail = t * 3.5; P.tailAmp = 3;
  } else if (mode === 'sleep') {
    P.hy = 3; P.hx = -1; P.sleep = true; P.tailAmp = .4; P.tail = t * .5;
  }
  return P;
}

function renderCat(catCtx, P, t) {
  const part = new Array(G * G).fill(0), col = new Array(G * G).fill('');
  const Z = { tail: 1, body: 2, far: 3, head: 4, near: 5 };
  const hc = [21 + P.hx, 17 + P.hy];
  const earL = [[hc[0] - 9.5, hc[1] - 3], [hc[0] - 7.5 + P.earL[0], hc[1] - 12.5 + P.earL[1]], [hc[0] - 2.5, hc[1] - 7.5]];
  const earR = [[hc[0] + 2.5, hc[1] - 7.5], [hc[0] + 7.5 + P.earR[0], hc[1] - 12.5 + P.earR[1]], [hc[0] + 9.5, hc[1] - 3]];
  const inL = shrink(earL, .5), inR = shrink(earR, .5);
  const sh = [P.paw > .05 ? 27 : 25.5, P.paw > .05 ? 31 : 38], pawEnd = [25.5 + 18.5 * P.paw, 45 - 23 * P.paw];
  const tailPts = [];
  for (let s = 0; s <= 1.0001; s += .04) {
    const w = Math.sin(P.tail + s * 2.6) * P.tailAmp * s;
    tailPts.push([36 + 12 * s - 5 * s * s * s + w * .5, 45 - 2 * s - 11 * s * s + w * .3, s]);
  }

  for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
    const px = x + .5, py = y + .5, i = y * G + x;
    let z = 0, c = '';
    for (const [tx, ty, s] of tailPts) if (ell(px, py, tx, ty, 2.4 - s * .4, 2.4 - s * .4)) { z = Z.tail; c = s > .8 ? 'm' : ((px - tx) + (py - ty) > 1.2 ? 'l' : 'w'); break; }
    const inHaunch = ell(px, py, 26, 38.5, 13.5, 8.8), inChest = ell(px, py, 22, 31, 9.6, 9.2), inBack = ell(px, py, 35, 45.8, 5.5, 2);
    if (inHaunch || inChest || inBack) {
      z = Z.body; c = 'w';
      if (inHaunch && !inChest && ((px - 26) / 13.5) * .8 + ((py - 38.5) / 8.8) * .6 > .6) c = 'l';
      if (!inHaunch && inChest && ((px - 22) / 9.6) * .8 + ((py - 31) / 9.2) * .6 > .7) c = 'l';
    }
    if (cap(px, py, 17.5, 38, 17.5, 44.3, 2.8) || ell(px, py, 17, 45.4, 3.6, 2)) { z = Z.far; c = 'w'; }
    if (ell(px, py, hc[0], hc[1], 10, 8.2) || ell(px, py, hc[0], hc[1] + 3, 11, 5.6) || tri(px, py, ...earL) || tri(px, py, ...earR)) {
      z = Z.head; c = 'w';
      if (tri(px, py, ...inL) || tri(px, py, ...inR)) c = 'p';
      else if (((px - hc[0]) / 11) * .7 + ((py - hc[1]) / 8) * .7 > .82) c = 'l';
    }
    if (cap(px, py, sh[0], sh[1], pawEnd[0], pawEnd[1], 2.7) || ell(px, py, pawEnd[0], pawEnd[1] + .4, 3.3, 2.6)) {
      z = Z.near; c = 'w';
      if (P.paw > .6 && ell(px, py, pawEnd[0], pawEnd[1], 1.3, 1.3)) c = 'p';
    }
    if (z && y >= 25 && y <= 26 && (z === Z.body || z === Z.head) && Math.abs(px - (22 + P.hx * .5)) < 9) c = 'm';  // collar
    part[i] = z; col[i] = c;
  }

  // outline: around the silhouette, and where a nearer part overlaps a farther one
  const out = col.slice();
  for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
    const i = y * G + x, n = [[1, 0], [-1, 0], [0, 1], [0, -1]]
      .map(([dx, dy]) => (x + dx < 0 || x + dx >= G || y + dy < 0 || y + dy >= G) ? 0 : part[(y + dy) * G + x + dx]);
    if (!part[i] && n.some(v => v)) out[i] = 'o';
    else if (part[i] && n.some(v => v > part[i] && v >= Z.far)) {
      const hard = n.some(v => v > part[i] && (v === Z.head || (v === Z.near && P.paw > .3)));
      out[i] = hard ? 'o' : 'q';
    }
  }
  const put = (x, y, c) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && y >= 0 && x < G && y < G) out[y * G + x] = c; };
  const [hx, hy] = hc.map(Math.round);

  // face
  if (P.sleep || P.blink) {
    for (const ex of [hx - 5, hx + 3]) { put(ex, hy + 1, 'o'); put(ex + 1, hy + 2, 'o'); put(ex + 2, hy + 1, 'o'); }
  } else {
    for (const ex of [hx - 5, hx + 3]) for (let dy = 0; dy < 3; dy++) for (let dx = 0; dx < 2; dx++) put(ex + dx, hy + dy, dx === 0 && dy === 0 ? 'h' : 'e');
  }
  put(hx - 1, hy + 4, 'm'); put(hx, hy + 4, 'm');
  if (!P.letter) { put(hx - 1, hy + 5, 'o'); put(hx, hy + 5, 'o'); put(hx - 2, hy + 6, 'o'); put(hx + 1, hy + 6, 'o'); }
  put(hx - 8, hy + 4, 'p'); put(hx - 7, hy + 4, 'p'); put(hx + 6, hy + 4, 'p'); put(hx + 7, hy + 4, 'p');
  // bell
  const bx = Math.round(22 + P.hx * .5);
  put(bx - 1, 27, 'o'); put(bx, 27, 'a'); put(bx + 1, 27, 'o'); put(bx, 28, 'o');

  if (P.letter) {                               // envelope in the mouth
    for (let y = hy + 4; y <= hy + 11; y++) for (let x = hx - 6; x <= hx + 6; x++) {
      const edge = y === hy + 4 || y === hy + 11 || x === hx - 6 || x === hx + 6;
      const flap = y - (hy + 4) === Math.abs(x - hx) * .5 | 0;
      put(x, y, edge || (flap && y < hy + 8) ? 'o' : 'w');
    }
    put(hx, hy + 8, 'a'); put(hx - 1, hy + 8, 'a'); put(hx, hy + 9, 'a'); put(hx - 1, hy + 9, 'a');
  }
  if (P.sparkle) { const sx = hx + 12, sy = hy - 11; put(sx, sy - 1, 'a'); put(sx - 1, sy, 'a'); put(sx, sy, 'a'); put(sx + 1, sy, 'a'); put(sx, sy + 1, 'a'); }
  if (P.sleep) {                                 // little z's drifting up
    const k = Math.floor(t * 1.5) % 3;
    for (let j = 0; j <= k; j++) {
      const zx = hx + 9 + j * 3, zy = hy - 9 - j * 4;
      put(zx, zy, 'l'); put(zx + 1, zy, 'l'); put(zx + 1, zy + 1, 'l'); put(zx, zy + 2, 'l'); put(zx + 1, zy + 2, 'l');
    }
  }
  if (P.whisper) {                               // the poster whispering into its ear
    const k = Math.floor(t * 3) % 3;
    for (let j = 0; j < 3; j++) {
      if (j > k) continue;
      const ax = hx + 13 + j * 3, ay = hy - 6 - j;
      put(ax, ay - 1, 'c'); put(ax - 1, ay, 'c'); put(ax - 1, ay + 1, 'c'); put(ax, ay + 2, 'c');
    }
  }

  catCtx.clearRect(0, 0, G, G);
  for (let i = 0; i < G * G; i++) if (out[i] && PAL[out[i]]) { catCtx.fillStyle = PAL[out[i]]; catCtx.fillRect(i % G, (i / G) | 0, 1, 1); }
  return P;
}

window.makeCat = function (canvas) {
  const ctx = canvas.getContext('2d');
  let mode = 'idle', t0 = performance.now();
  const frame = () => renderCat(ctx, pose(mode, Math.round((performance.now() - t0) / 100) / 10), Math.round((performance.now() - t0) / 100) / 10);
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) setInterval(frame, 100);
  frame();
  return { set(m) { if (m !== mode) { mode = m; t0 = performance.now(); } frame(); }, get mode() { return mode; } };
};
})();
