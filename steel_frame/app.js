{
const SF = window.SF;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const KEY = 'steelframe-v1';
const DEF = {
  wall: { L: 6000, H: 2700, s: 400, stud: 'C 90×40×12×1,2', track: 'U 92×35×1,2', rows: 1, corner: true },
  ops: [{ t: 'P', x: 600, w: 900, h: 2100, sill: 0 }, { t: 'V', x: 2500, w: 1500, h: 1200, sill: 900 }, { t: 'V', x: 4700, w: 700, h: 1000, sill: 1100 }],
  mat: { steel: 'S280GD', gM0: 1.05, gM1: 1.05, rt: 2 },
  ld: { G: 4.0, Q: 3.0, S: 0.6, gw: 0.5, qb: 0.45, ce: 2.0, cp: 1.0, lim: 300 },
  head: { p: 'C 150×40×12×1,5', n: 2, lim: 300, stiff: false },
  joist: { p: 'C 200×40×12×1,5', L: 4000, s: 400, G: 2.0, Q: 2.0, n: 1, br: true, Lb: 1200, lim: 300, ss: 90, stiff: false },
  bld: {
    n: 2, H: 2700, s: 400, rows: 1, stud: 'C 100×40×12×1,2', track: 'U 102×35×1,2', head: 'C 150×40×12×2,5', jp: 'C 200×40×12×1,5', jdir: 'y', js: 400,
    Gf: 2.0, Qf: 2.0, Gr: 1.5, Qr: 1.0, Sr: 0.6, sel: 0, view: 'mat', show: 'all', osb: true, gap: false,
    walls: [
      { x1: 0, y1: 0, x2: 10000, y2: 0, ops: [{ t: 'P', x: 1000, w: 1000, h: 2100, sill: 0 }, { t: 'V', x: 3800, w: 1500, h: 1200, sill: 900 }, { t: 'V', x: 7200, w: 1500, h: 1200, sill: 900 }] },
      { x1: 10000, y1: 0, x2: 10000, y2: 8000, ops: [{ t: 'V', x: 2500, w: 1200, h: 1200, sill: 900 }, { t: 'V', x: 5500, w: 1000, h: 1000, sill: 1100 }] },
      { x1: 10000, y1: 8000, x2: 0, y2: 8000, ops: [{ t: 'V', x: 1500, w: 1800, h: 1200, sill: 900 }, { t: 'V', x: 5000, w: 1000, h: 1000, sill: 1100 }, { t: 'V', x: 7500, w: 900, h: 1200, sill: 900 }] },
      { x1: 0, y1: 8000, x2: 0, y2: 0, ops: [{ t: 'V', x: 3000, w: 1200, h: 1200, sill: 900 }] },
      { x1: 0, y1: 4000, x2: 10000, y2: 4000, ops: [{ t: 'P', x: 2000, w: 900, h: 2100, sill: 0 }, { t: 'P', x: 6500, w: 900, h: 2100, sill: 0 }] },
      { x1: 5000, y1: 0, x2: 5000, y2: 4000, ops: [{ t: 'P', x: 1500, w: 800, h: 2100, sill: 0 }] }
    ]
  },
  custom: [], sel: 'C 90×40×12×1,2', secMode: 'comp', catType: 'C'
};
const clone = o => JSON.parse(JSON.stringify(o));
let S = clone(DEF);
try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && s.wall) for (const k in DEF) S[k] = Array.isArray(DEF[k]) ? (s[k] || DEF[k]) : (typeof DEF[k] === 'object' ? Object.assign({}, DEF[k], s[k]) : (s[k] ?? DEF[k])); } catch (e) { }
S = clone(S);
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { } };

const nf = (v, d = 0) => Number(v).toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: Math.abs(v) >= 10000 });
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const get = (o, p) => p.split('.').reduce((a, k) => a[k], o);
const set = (o, p, v) => { const k = p.split('.'); const l = k.pop(); k.reduce((a, x) => a[x], o)[l] = v; };

/* ---------- perfiles ---------- */
let PROF = [], BY = {};
function loadProfiles() {
  PROF = SF.catalog().concat(S.custom.map(p => Object.assign({}, p, { id: SF.name(p) })));
  BY = {}; for (const p of PROF) { BY[p.id] = p; p.kgm = SF.gross(p).kgm; }
  for (const sel of $$('select.pC,select.pU')) {
    const t = sel.classList.contains('pC') ? 'C' : 'U';
    sel.innerHTML = PROF.filter(p => p.type === t).map(p => `<option value="${esc(p.id)}">${esc(p.id)} · ${nf(p.kgm, 2)} kg/m</option>`).join('');
  }
}
const P = id => BY[id] || PROF.find(p => p.type === 'C');
const fyOf = () => SF.STEELS[S.mat.steel];
function matchTrack(st) {
  const U = PROF.filter(p => p.type === 'U' && p.H >= st.H + 1).sort((a, b) => a.H - b.H || Math.abs(a.t - st.t) - Math.abs(b.t - st.t));
  return U.length ? U.find(u => u.H === U[0].H && u.t >= st.t) || U[0] : null;
}

/* ---------- modulación ---------- */
const panelCfg = () => ({ L: S.wall.L, H: S.wall.H, s: S.wall.s, stud: S.wall.stud, track: S.wall.track, head: S.head.p, hn: S.head.n, rows: S.wall.rows, corner: S.wall.corner, ops: S.ops });
function layout(w = panelCfg()) {
  const L = +w.L, H = +w.H, s = +w.s, st = P(w.stud), tr = P(w.track), hd = P(w.head);
  const B = st.B, tt = tr.t, th = tr.B, hdH = hd.H, warn = [], M = [];
  const studLen = H - 2 * tt;
  let vi = 0, pi = 0;
  const ops = w.ops.map(o => Object.assign({}, o, { name: o.t === 'P' ? 'P' + (++pi) : 'V' + (++vi), sill: o.t === 'P' ? 0 : +o.sill, x: +o.x, w: +o.w, h: +o.h }))
    .map(o => Object.assign(o, { z0: o.x - 2 * B, z1: o.x + o.w + 2 * B, top: o.sill + o.h }));
  const sorted = [...ops].sort((a, b) => a.x - b.x);
  const endZone = w.corner ? 2 * B : B;
  sorted.forEach((o, i) => {
    if (o.z0 < endZone || o.z1 > L - endZone) warn.push(`${o.name}: no caben las jambas entre el hueco y el extremo del panel.`);
    if (i && o.z0 < sorted[i - 1].z1) warn.push(`${sorted[i - 1].name} y ${o.name} se solapan: separa los huecos al menos ${4 * B} mm.`);
    if (o.top + hdH > H - th) warn.push(`${o.name}: el dintel (${hdH} mm) no cabe bajo el canal superior.`);
    if (o.t === 'V' && o.sill < 2 * th + 50) warn.push(`${o.name}: antepecho demasiado bajo para montantes cortos.`);
  });
  const add = (role, prof, x0, x1, y0, y1, len, op) => M.push({ role, prof, x0, x1, y0, y1, len: Math.round(len), op });
  const inZone = (a, b) => ops.some(o => b > o.z0 && a < o.z1);
  // montantes de modulación
  const pos = [];
  for (let k = 1; k * s < L - 1.5 * B; k++) pos.push(k * s);
  add('Montante', st.id, 0, B, 0, H, studLen);
  if (w.corner) add('Montante de esquina', st.id, B, 2 * B, 0, H, studLen);
  for (const c of pos) {
    if (w.corner && (c - B / 2 < 2 * B || c + B / 2 > L - 2 * B)) continue;
    if (!inZone(c - B / 2, c + B / 2)) add('Montante', st.id, c - B / 2, c + B / 2, 0, H, studLen);
  }
  if (w.corner) add('Montante de esquina', st.id, L - 2 * B, L - B, 0, H, studLen);
  add('Montante', st.id, L - B, L, 0, H, studLen);
  // huecos
  for (const o of ops) {
    add('Jamba', st.id, o.x - 2 * B, o.x - B, 0, H, studLen, o.name);
    add('Jamba', st.id, o.x + o.w + B, o.x + o.w + 2 * B, 0, H, studLen, o.name);
    add('Jamba de apoyo', st.id, o.x - B, o.x, 0, o.top, o.top - tt, o.name);
    add('Jamba de apoyo', st.id, o.x + o.w, o.x + o.w + B, 0, o.top, o.top - tt, o.name);
    for (let i = 0; i < w.hn; i++) add('Dintel', hd.id, o.x - B, o.x + o.w + B, o.top, o.top + hdH, o.w + 2 * B, o.name);
    if (o.t === 'V') add('Canal de antepecho', tr.id, o.x, o.x + o.w, o.sill - th, o.sill, o.w, o.name);
    for (const c of pos) {
      if (c - B / 2 < o.x || c + B / 2 > o.x + o.w) continue;
      if (H - tt - (o.top + hdH) > 60) add('Montante corto sobre dintel', st.id, c - B / 2, c + B / 2, o.top + hdH, H, H - tt - (o.top + hdH), o.name);
      if (o.t === 'V' && o.sill - 2 * tt > 60) add('Montante corto bajo antepecho', st.id, c - B / 2, c + B / 2, 0, o.sill - th, o.sill - 2 * tt, o.name);
    }
  }
  add('Solera inferior', tr.id, 0, L, 0, th, L);
  add('Canal superior', tr.id, 0, L, H - th, H, L);
  // bloqueos
  for (let r = 1; r <= w.rows; r++) {
    const y = H * r / (w.rows + 1);
    const v = M.filter(m => m.x1 - m.x0 <= 2 * B + 1 && m.y0 < y && m.y1 > y && m.role !== 'Dintel').sort((a, b) => a.x0 - b.x0);
    for (let i = 0; i < v.length - 1; i++) {
      const a = v[i].x1, b = v[i + 1].x0, mid = (a + b) / 2;
      if (b - a < 5) continue;
      if (ops.some(o => mid > o.x && mid < o.x + o.w && y > o.sill - th && y < o.top + hdH)) continue;
      add('Bloqueo', tr.id, a, b, y - th / 2, y + th / 2, b - a);
    }
  }
  // despiece
  const g = {};
  for (const m of M) { const k = m.role + '|' + m.prof + '|' + m.len; (g[k] = g[k] || { role: m.role, prof: m.prof, len: m.len, n: 0 }).n++; }
  const order = ['Solera inferior', 'Canal superior', 'Montante', 'Montante de esquina', 'Jamba', 'Jamba de apoyo', 'Dintel', 'Montante corto sobre dintel', 'Montante corto bajo antepecho', 'Canal de antepecho', 'Bloqueo'];
  const bom = Object.values(g).sort((a, b) => order.indexOf(a.role) - order.indexOf(b.role) || b.len - a.len);
  const tot = {};
  for (const r of bom) { const t = tot[r.prof] = tot[r.prof] || { prof: r.prof, m: 0, n: 0 }; t.m += r.n * r.len / 1000; t.n += r.n; }
  for (const t of Object.values(tot)) t.kg = t.m * P(t.prof).kgm;
  const kg = Object.values(tot).reduce((a, t) => a + t.kg, 0), m = Object.values(tot).reduce((a, t) => a + t.m, 0);
  const area = L * H / 1e6, net = area - ops.reduce((a, o) => a + o.w * o.h / 1e6, 0);
  const vert = M.filter(x => x.y1 - x.y0 > x.x1 - x.x0 && !/Solera|Canal/.test(x.role)).length;
  const screws = vert * 4 + M.filter(x => x.role === 'Dintel').length * 6 + M.filter(x => x.role === 'Bloqueo').length * 4 + ops.length * 2 * Math.ceil(H / 300) * 2;
  return { L, H, s, st, tr, hd, B, th, hdH, ops, M, bom, tot: Object.values(tot), kg, m, area, net, screws, warn, studs: M.filter(x => /Montante|Jamba/.test(x.role)).length };
}

/* ---------- cálculo ---------- */
const COMB = [
  { n: '1,35G + 1,5Q + 0,9W + 0,75S', g: 1.35, q: 1.5, s: 0.75, w: 0.9 },
  { n: '1,35G + 1,5W + 1,05Q + 0,75S', g: 1.35, q: 1.05, s: 0.75, w: 1.5 },
  { n: '1,35G + 1,5S + 1,05Q + 0,9W', g: 1.35, q: 1.05, s: 1.5, w: 0.9 },
  { n: '0,8G + 1,5W', g: 0.8, q: 0, s: 0, w: 1.5 }
];
/* o: cargas lineales en coronación {G,Q,S} (kN/m), qe (kN/m²) y filas de bloqueo; por defecto, las de la pestaña Cálculo */
const qeOf = () => S.ld.qb * S.ld.ce * S.ld.cp;
function wallMember(p, trib, n, lay, o = {}) {
  const ld = Object.assign({ G: S.ld.G, Q: S.ld.Q, S: S.ld.S }, o), H = lay.H, fy = fyOf(), qe = o.qe ?? qeOf();
  const Lz = H / ((o.rows ?? S.wall.rows) + 1), Gl = ld.G + S.ld.gw * H / 2000;
  let best = null;
  for (const c of COMB) {
    const N = (c.g * Gl + c.q * ld.Q + c.s * ld.S) * trib / n, My = c.w * qe * 1e-3 * trib * H * H / 8 / n;
    const r = SF.stud({ p, fy, gM0: S.mat.gM0, gM1: S.mat.gM1, Ly: H, Lz, LT: Lz, N, My });
    r.N = N; r.My = My; r.c = c;
    if (!best || r.u > best.u) best = r;
  }
  const S0 = SF.analyze(p, fy), dW = 5 * qe * 1e-3 * trib / n * H ** 4 / (384 * SF.E * S0.bend.Iy), dl = H / S.ld.lim;
  return Object.assign(best, { trib, n, Lz, qe, dW, dl, uD: dW / dl, uT: Math.max(best.u, dW / dl), p });
}
function jambs(p, lay, ov) {
  let w = null;
  for (const o of lay.ops) { const r = wallMember(p, o.w / 2 + lay.s / 2, 2, lay, ov); r.op = o; if (!w || r.uT > w.uT) w = r; }
  return w;
}
function header(p, n, lay, ov) {
  const o = lay.ops.reduce((a, b) => (!a || b.w > a.w ? b : a), null);
  if (!o) return null;
  const ld = Object.assign({ G: S.ld.G, Q: S.ld.Q, S: S.ld.S, gw: S.ld.gw }, ov), Gh = ld.G + ld.gw * (lay.H - o.top) / 1000, L = o.w + lay.B;
  const qd = Math.max(1.35 * Gh + 1.5 * ld.Q + 0.75 * ld.S, 1.35 * Gh + 1.05 * ld.Q + 1.5 * ld.S);
  const r = SF.beam({ p, n, fy: fyOf(), gM0: S.mat.gM0, gM1: S.mat.gM1, L, qd, qk: Gh + ld.Q + ld.S, qQk: ld.Q + ld.S, lim: S.head.lim, Lb: 0, ss: lay.B, rt: S.mat.rt, stiff: !!S.head.stiff });
  return Object.assign(r, { op: o, L, qd, p });
}
function joist(p) {
  const j = S.joist, s = j.s / 1000;
  const r = SF.beam({ p, n: +j.n, fy: fyOf(), gM0: S.mat.gM0, gM1: S.mat.gM1, L: +j.L, qd: (1.35 * j.G + 1.5 * j.Q) * s, qk: (j.G + j.Q) * s, qQk: j.Q * s, qm: (j.G + 0.3 * j.Q) * s, lim: j.lim, Lb: j.br ? 0 : +j.Lb, ss: +j.ss, rt: S.mat.rt, stiff: !!j.stiff });
  return Object.assign(r, { p, qd: (1.35 * j.G + 1.5 * j.Q) * s });
}
function calcAll(lay) {
  const st = lay.st;
  return { stud: wallMember(st, lay.s, 1, lay), jamb: lay.ops.length ? jambs(st, lay) : null, head: header(P(S.head.p), S.head.n, lay), joist: joist(P(S.joist.p)) };
}
function optimise() {
  const lay = layout(), Cs = PROF.filter(p => p.type === 'C').sort((a, b) => a.kgm - b.kgm);
  const st = Cs.find(p => wallMember(p, lay.s, 1, lay).uT <= 1 && (!lay.ops.length || jambs(p, lay).uT <= 1));
  if (st) { S.wall.stud = st.id; const u = matchTrack(st); if (u) S.wall.track = u.id; }
  const lay2 = layout();
  const hd = Cs.find(p => { const r = header(p, S.head.n, lay2); return !r || r.u <= 1; });
  if (hd) S.head.p = hd.id;
  const jo = Cs.find(p => joist(p).u <= 1);
  if (jo) S.joist.p = jo.id;
  return { st, hd, jo };
}

/* ---------- dibujo: alzado ---------- */
let LAY = null, CALC = null;
const elev = $('#elevSvg');
function drawElev() {
  const s = elev, W = s.clientWidth, Hh = s.clientHeight, lay = LAY; if (!W || !lay) return;
  const sm = W < 520, ml = sm ? 30 : 58, mr = 14, mt = sm ? 26 : 40, mb = sm ? 36 : 48;
  const k = Math.min((W - ml - mr) / lay.L, (Hh - mt - mb) / lay.H);
  const ox = ml + (W - ml - mr - lay.L * k) / 2, oy = mt + (Hh - mt - mb - lay.H * k) / 2 + lay.H * k;
  const X = x => ox + x * k, Y = y => oy - y * k;
  let o = `<rect x="${X(0)}" y="${Y(lay.H)}" width="${lay.L * k}" height="${lay.H * k}" fill="var(--bg)"/>`;
  for (const p of lay.ops) {
    const x0 = X(p.x), x1 = X(p.x + p.w), y0 = Y(p.top), y1 = Y(p.sill);
    o += `<rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" fill="var(--soft)" stroke="var(--rule)"/>`;
    o += p.t === 'V' ? `<path d="M${x0} ${y0}L${x1} ${y1}M${x1} ${y0}L${x0} ${y1}" stroke="var(--rule)" stroke-dasharray="4 4"/>` : `<path d="M${x0} ${y0}L${x1} ${(y0 + y1) / 2}L${x0} ${y1}" stroke="var(--rule)" stroke-dasharray="4 4" fill="none"/>`;
  }
  const fill = { 'Dintel': 'var(--hd)', 'Jamba': 'var(--steel2)', 'Jamba de apoyo': 'var(--steel2)' };
  const ord = m => (/Solera|Canal superior/.test(m.role) ? 2 : m.role === 'Bloqueo' || m.role === 'Canal de antepecho' ? 1 : 0);
  for (const m of [...lay.M].sort((a, b) => ord(a) - ord(b))) {
    if (m.role === 'Dintel' && lay.M.indexOf(m) !== lay.M.findIndex(q => q.role === 'Dintel' && q.op === m.op)) continue;
    o += `<rect x="${X(m.x0)}" y="${Y(m.y1)}" width="${Math.max(1, (m.x1 - m.x0) * k)}" height="${Math.max(1, (m.y1 - m.y0) * k)}" fill="${fill[m.role] || 'var(--steel)'}" stroke="var(--ink)" stroke-width=".6"/>`;
  }
  for (const p of lay.ops) {
    const lbl = sm ? p.name : `${p.name} · ${p.w}×${p.h}`, cx = X(p.x + p.w / 2), cy = (Y(p.top) + Y(p.sill)) / 2;
    if (p.w * k > (sm ? 22 : 80)) o += `<text x="${cx}" y="${cy + 4}" text-anchor="middle" style="stroke:var(--soft)">${lbl}</text>`;
  }
  // cotas
  const dim = (x0, x1, y, t) => `<path d="M${x0} ${y}H${x1}M${x0} ${y - 5}v10M${x1} ${y - 5}v10" stroke="var(--ink)" stroke-width=".8"/><text x="${(x0 + x1) / 2}" y="${y - 6}" text-anchor="middle">${t}</text>`;
  o += dim(X(0), X(lay.L), oy + (sm ? 26 : 34), nf(lay.L) + ' mm');
  o += `<path d="M${X(0) - (sm ? 14 : 22)} ${Y(0)}V${Y(lay.H)}" stroke="var(--ink)" stroke-width=".8"/><text transform="translate(${X(0) - (sm ? 18 : 28)} ${(Y(0) + Y(lay.H)) / 2}) rotate(-90)" text-anchor="middle">${nf(lay.H)} mm</text>`;
  const ticks = []; for (let c = 0; c <= lay.L; c += lay.s) ticks.push(c);
  const step = Math.ceil(46 / (lay.s * k));
  o += ticks.map((c, i) => `<path d="M${X(c)} ${Y(lay.H) - 4}v-8" stroke="var(--ink)" stroke-width=".8"/>` + (i % step === 0 && !sm ? `<text x="${X(c)}" y="${Y(lay.H) - 15}" text-anchor="middle">${nf(c)}</text>` : '')).join('');
  s.innerHTML = o;
}
const roE = new ResizeObserver(drawElev); roE.observe(elev);

/* ---------- dibujo: sección ---------- */
const secSvg = $('#secSvg');
function drawSec() {
  const s = secSvg, W = s.clientWidth, Hh = s.clientHeight, p = P(S.sel); if (!W || !p) return;
  const A = SF.analyze(p, fyOf()), g = A.gr.g, eff = S.secMode === 'comp' ? A.comp : A.bend;
  const k = Math.min((W - 120) / (g.b + 10), (Hh - 60) / (g.h + 10));
  const ox = W / 2 - g.b * k / 2, oy = Hh / 2;
  const X = y => ox + y * k, Z = z => oy - z * k, sw = t => Math.max(1.5, t * k * 1.6);
  let o = A.gr.segs.map(q => `<line x1="${X(q.a[0])}" y1="${Z(q.a[1])}" x2="${X(q.b[0])}" y2="${Z(q.b[1])}" stroke="var(--steel)" stroke-width="${sw(g.t)}" stroke-dasharray="6 5"/>`).join('');
  o += eff.segs.map(q => `<line x1="${X(q.a[0])}" y1="${Z(q.a[1])}" x2="${X(q.b[0])}" y2="${Z(q.b[1])}" stroke="var(--ink)" stroke-width="${sw(q.t) * (q.t < g.t - 1e-9 ? 0.55 : 1)}" stroke-linecap="square"/>`).join('');
  const mk = (y, z, t) => `<circle cx="${X(y)}" cy="${Z(z)}" r="4" fill="var(--bg)" stroke="var(--ink)" stroke-width="1.5"/><text x="${X(y) + 8}" y="${Z(z) - 6}">${t}</text>`;
  o += mk(A.gr.yc, 0, 'G') + mk(A.gr.ysc, 0, 'C');
  if (S.secMode === 'comp' && Math.abs(A.comp.eN) > 0.05) o += `<circle cx="${X(A.comp.yc)}" cy="${Z(0)}" r="3" fill="var(--ink)"/><text x="${X(A.comp.yc) + 8}" y="${Z(0) + 18}">Geff</text>`;
  if (S.secMode === 'bend') o += `<path d="M${X(-8)} ${Z(A.bend.zc)}H${X(g.b + 8)}" stroke="var(--ink)" stroke-dasharray="2 3"/><text x="${X(g.b + 10)}" y="${Z(A.bend.zc) + 4}">e.n.</text>`;
  o += `<text x="${X(-4)}" y="${Z(g.h / 2) - 12}" text-anchor="end">${p.H}</text><text x="${X(g.b / 2)}" y="${Z(-g.h / 2) + 22}" text-anchor="middle">${p.B}</text>`;
  s.innerHTML = o;
}
const roS = new ResizeObserver(drawSec); roS.observe(secSvg);

/* ---------- render ---------- */
function renderOps() {
  $('#ops').innerHTML = `<thead><tr><th>Hueco</th><th class="n">x</th><th class="n">Ancho</th><th class="n">Alto</th><th class="n">Antepecho</th><th></th></tr></thead><tbody>` +
    S.ops.map((o, i) => `<tr><td><select data-op="${i}" data-f="t" aria-label="Tipo"><option value="V"${o.t === 'V' ? ' selected' : ''}>Ventana</option><option value="P"${o.t === 'P' ? ' selected' : ''}>Puerta</option></select></td>` +
      ['x', 'w', 'h', 'sill'].map(f => `<td><input type="number" step="10" min="0" data-op="${i}" data-f="${f}" value="${o[f]}"${f === 'sill' && o.t === 'P' ? ' disabled' : ''} aria-label="${f}"></td>`).join('') +
      `<td><button type="button" data-del="${i}" aria-label="Quitar hueco" title="Quitar hueco">×</button></td></tr>`).join('') + '</tbody>';
  if (!S.ops.length) $('#ops').innerHTML += '<tbody><tr><td colspan="6" class="note">Panel ciego: añade una ventana o una puerta.</td></tr></tbody>';
}
function renderMod(l) {
  $('#mSum').innerHTML = [[nf(l.kg, 1) + ' kg', 'acero del panel'], [nf(l.kg / l.area, 1), 'kg/m² de muro'], [nf(l.m, 1) + ' m', 'de perfiles'], [l.studs, 'montantes y jambas'], [nf(l.net, 2) + ' m²', 'de cerramiento neto']]
    .map(([b, s]) => `<div><b>${b}</b><span>${s}</span></div>`).join('');
  $('#mWarn').innerHTML = l.warn.map(esc).join('<br>');
  $('#bom').innerHTML = '<thead><tr><th>Pieza</th><th>Perfil</th><th class="n">Ud.</th><th class="n">Corte mm</th><th class="n">Total m</th></tr></thead><tbody>' +
    l.bom.map(r => `<tr><td>${r.role}</td><td class="p">${esc(r.prof)}</td><td class="n">${r.n}</td><td class="n">${nf(r.len)}</td><td class="n">${nf(r.n * r.len / 1000, 2)}</td></tr>`).join('') + '</tbody>';
  $('#bomTot').innerHTML = '<thead><tr><th>Perfil</th><th class="n">Piezas</th><th class="n">m</th><th class="n">kg/m</th><th class="n">kg</th></tr></thead><tbody>' +
    l.tot.map(t => `<tr><td class="p">${esc(t.prof)}</td><td class="n">${t.n}</td><td class="n">${nf(t.m, 2)}</td><td class="n">${nf(P(t.prof).kgm, 2)}</td><td class="n">${nf(t.kg, 1)}</td></tr>`).join('') +
    `<tr><td><b>Total</b></td><td class="n"><b>${l.tot.reduce((a, t) => a + t.n, 0)}</b></td><td class="n"><b>${nf(l.m, 2)}</b></td><td></td><td class="n"><b>${nf(l.kg, 1)}</b></td></tr></tbody>`;
  $('#bomMisc').innerHTML = '<thead><tr><th>Material</th><th class="n">Cantidad</th><th>Criterio</th></tr></thead><tbody>' +
    `<tr><td>OSB 1220×2440 (exterior)</td><td class="n">${Math.ceil(l.net * 1.1 / 2.977)}</td><td>superficie neta +10 %</td></tr>` +
    `<tr><td>Placa de yeso 1200×2600 (interior)</td><td class="n">${Math.ceil(l.net * 1.1 / 3.12)}</td><td>superficie neta +10 %</td></tr>` +
    `<tr><td>Tornillos perfil-perfil</td><td class="n">${l.screws}</td><td>estimación: 4 por pieza, cosido de jambas cada 300</td></tr>` +
    `<tr><td>Tornillos placa-perfil</td><td class="n">${Math.ceil(l.net * 2 * 16)}</td><td>≈ 16/m² por cara</td></tr></tbody>`;
}
const bar = (lbl, u) => `<div class="bar"><span>${lbl}</span><span class="tr"><i class="${u > 1 ? 'k' : ''}" style="width:${Math.min(100, u / 1.25 * 100)}%"></i></span><b>${nf(u, 2)}</b></div>`;
const kv = rows => `<table class="kv"><tbody>${rows.map(([a, b]) => `<tr><td>${a}</td><td class="n">${b}</td></tr>`).join('')}</tbody></table>`;
const verdict = u => u <= 1 ? '<span class="ok">Cumple</span>' : '<span class="no">No cumple</span>';
function wallCard(t, r, sub) {
  const A = r.S;
  return `<article class="card"><h3>${t} ${verdict(r.uT)}</h3><p class="sub">${sub}</p>` +
    bar('Resistencia secc.', r.uSec) + bar('Pandeo + flexión', r.uBuck) + bar('Flecha viento', r.uD) +
    `<details><summary>Ver cálculo</summary>${kv([
      ['Combinación pésima', r.c.n], ['N<sub>Ed</sub> por perfil', nf(r.N / 1000, 2) + ' kN'], ['M<sub>y,Ed</sub> por perfil', nf(r.My / 1e6, 3) + ' kNm'],
      ['A / A<sub>eff</sub>', nf(A.gr.A, 0) + ' / ' + nf(A.comp.A, 0) + ' mm²'], ['W<sub>eff,y</sub>', nf(A.bend.W / 1000, 2) + ' cm³'],
      ['Desplazamiento e<sub>N</sub>', nf(A.comp.eN, 2) + ' mm'], ['ΔM<sub>z</sub> = N·e<sub>N</sub>', nf(r.dMz / 1e6, 3) + ' kNm'],
      ['Long. pandeo y / z, T', nf(LAY.H) + ' / ' + nf(r.Lz) + ' mm'],
      ...r.modes.map(m => [m.n, `N<sub>cr</sub> ${nf(m.Ncr / 1000, 1)} kN · λ̄ ${nf(m.l, 2)} · χ ${nf(m.chi, 3)}`]),
      ['N<sub>b,Rd</sub> (' + r.gov.n.toLowerCase() + ')', nf(r.NbRd / 1000, 2) + ' kN'], ['M<sub>c,Rd</sub>', nf(r.McRd / 1e6, 3) + ' kNm'],
      ['q<sub>e</sub> viento', nf(r.qe, 2) + ' kN/m²'], ['Flecha / límite', nf(r.dW, 1) + ' / ' + nf(r.dl, 1) + ' mm']])}</details></article>`;
}
function beamCard(t, r, sub, extra) {
  const A = r.S;
  return `<article class="card"><h3>${t} ${verdict(r.u)}</h3><p class="sub">${sub}</p>` +
    bar('Flexión', r.uM) + bar('Cortante', r.uV) + bar('Flecha', r.uD) + (r.wc ? (r.wc.valid ? bar('Abolladura alma', r.uW) : `<p class="warn">Abolladura del alma: fuera del ámbito de la ec. ${r.wc.eq} (h<sub>w</sub>/t = ${nf(r.wc.ht, 0)} &gt; 200 o r/t &gt; 6). Dispón rigidizador en apoyos.</p>`) : '<p class="note">Abolladura del alma: rigidizador en apoyos, no se comprueba.</p>') + (extra || '') +
    `<details><summary>Ver cálculo</summary>${kv([
      ['q<sub>Ed</sub>', nf(r.qd, 2) + ' kN/m'], ['M<sub>Ed</sub> / V<sub>Ed</sub>', nf(r.M / 1e6, 2) + ' kNm / ' + nf(r.V / 1000, 2) + ' kN'],
      ['W<sub>eff,y</sub> × n', nf(A.bend.W / 1000, 2) + ' cm³ × ' + r.n], ['ρ alma (ψ = ' + nf(A.bend.psi, 2) + ')', nf(A.bend.rho, 3)],
      ['χ<sub>d</sub> ala comprimida', A.bend.fl.d ? nf(A.bend.fl.d.chi, 3) : '—'],
      ['M<sub>c,Rd</sub>', nf(r.McRd / 1e6, 2) + ' kNm'],
      ...(r.lt ? [['M<sub>cr</sub> vuelco', nf(r.lt.Mcr / 1e6, 2) + ' kNm · χ<sub>LT</sub> ' + nf(r.lt.chi, 3)], ['M<sub>b,Rd</sub>', nf(r.MbRd / 1e6, 2) + ' kNm']] : []),
      ['λ̄<sub>w</sub> · f<sub>bv</sub>', nf(A.sh.lw, 2) + ' · ' + nf(A.sh.fbv, 0) + ' MPa'], ['V<sub>b,Rd</sub>', nf(r.VRd / 1000, 2) + ' kN'],
      ...(r.wc ? [['Abolladura alma, ec. ' + r.wc.eq, `h<sub>w</sub>/t ${nf(r.wc.ht, 1)} · s<sub>s</sub>/t ${nf(r.wc.st, 1)}`], ['k<sub>1</sub> · k<sub>2</sub> · k<sub>3</sub>', nf(r.wc.k1, 3) + ' · ' + nf(r.wc.k2, 3) + ' · ' + nf(r.wc.k3, 2)], ['R<sub>w,Rd</sub> × n / R<sub>Ed</sub>', nf(r.wc.Rd / 1000, 2) + ' / ' + nf(r.V / 1000, 2) + ' kN']] : []),
      ['I<sub>eff</sub> × n', nf(r.I / 1e4, 1) + ' cm⁴'], ['Flecha total / límite', nf(r.dTot, 1) + ' / ' + nf(r.lim, 1) + ' mm'], ['Flecha sobrecarga', nf(r.dQ, 1) + ' mm'],
      ...(r.f1 ? [['Frecuencia propia', nf(r.f1, 1) + ' Hz (recomendable ≥ 8)']] : [])])}</details></article>`;
}
function renderCalc(c) {
  const items = [['Montante', c.stud.uT], c.jamb && ['Jambas', c.jamb.uT], c.head && ['Dintel', c.head.u], ['Vigueta', c.joist.u]].filter(Boolean);
  const gov = items.reduce((a, b) => b[1] > a[1] ? b : a);
  const bad = items.filter(i => i[1] > 1);
  $('#cTitle').textContent = bad.length ? `No cumple: ${bad.map(b => b[0].toLowerCase()).join(', ')} (máx. ${nf(gov[1] * 100)} %)` : `Todo cumple. El elemento más exigido es ${gov[0] === 'Jambas' ? 'la pareja de jambas' : gov[0] === 'Vigueta' ? 'la vigueta' : 'el ' + gov[0].toLowerCase()}, al ${nf(gov[1] * 100)} %`;
  $('#cRatios').innerHTML = items.map(i => `<div class="${i === gov ? 'gov' : ''} ${i[1] > 1 ? 'ko' : ''}"><b>${nf(i[1], 2)}</b><span>${i[0]}</span></div>`).join('');
  $('#cNote').textContent = `Índices de aprovechamiento (≤ 1,00 cumple). Acero ${S.mat.steel}, fyb = ${fyOf()} MPa, γM0 = ${nf(S.mat.gM0, 2)}, γM1 = ${nf(S.mat.gM1, 2)}. Viento qe = ${nf(c.stud.qe, 2)} kN/m².`;
  let h = wallCard('Montante', c.stud, `${esc(LAY.st.id)} cada ${LAY.s} mm, altura ${nf(LAY.H)} mm, bloqueo cada ${nf(c.stud.Lz)} mm`);
  if (c.jamb) h += wallCard('Jambas', c.jamb, `Jamba + jamba de apoyo en ${c.jamb.op.name}: ancho tributario ${nf(c.jamb.trib)} mm`);
  if (c.head) h += beamCard('Dintel', c.head, `${c.head.n} × ${esc(c.head.p.id)} sobre ${c.head.op.name}, luz ${nf(c.head.L)} mm`);
  h += beamCard('Vigueta', c.joist, `${S.joist.n} × ${esc(c.joist.p.id)} cada ${S.joist.s} mm, luz ${nf(S.joist.L)} mm, ${S.joist.br ? 'arriostrada' : 'arriostramiento cada ' + nf(S.joist.Lb) + ' mm'}`,
    c.joist.f1 && c.joist.f1 < 8 ? `<p class="note">Frecuencia propia ${nf(c.joist.f1, 1)} Hz &lt; 8 Hz: forjado sensible a vibraciones.</p>` : '');
  $('#cRes').innerHTML = h;
  $('#rep').textContent = report(c);
}
function report(c) {
  const l = LAY, L = [];
  const f2 = v => nf(v, 2);
  L.push('MEMORIA RESUMIDA — PANEL STEEL FRAME', '');
  L.push(`Panel ${nf(l.L)} × ${nf(l.H)} mm, modulación ${l.s} mm. Montantes ${l.st.id}; soleras ${l.tr.id}; dinteles ${S.head.n} × ${l.hd.id}.`);
  L.push(`Huecos: ${l.ops.map(o => `${o.name} ${o.w}×${o.h} en x=${o.x}${o.t === 'V' ? ', antepecho ' + o.sill : ''}`).join('; ') || 'ninguno'}.`, '');
  L.push('DESPIECE');
  for (const r of l.bom) L.push(`  ${String(r.n).padStart(3)} × ${r.role.padEnd(30)} ${r.prof.padEnd(20)} ${String(r.len).padStart(5)} mm`);
  L.push(`  Total: ${f2(l.m)} m de perfil, ${nf(l.kg, 1)} kg (${nf(l.kg / l.area, 1)} kg/m²).`, '');
  L.push(`MATERIAL Y ACCIONES: ${S.mat.steel} (fyb ${fyOf()} MPa), γM0 ${f2(S.mat.gM0)}, γM1 ${f2(S.mat.gM1)}.`);
  L.push(`  Coronación: G ${f2(S.ld.G)}, Q ${f2(S.ld.Q)}, S ${f2(S.ld.S)} kN/m; peso propio muro ${f2(S.ld.gw)} kN/m²; viento qe = ${f2(S.ld.qb)}·${f2(S.ld.ce)}·${f2(S.ld.cp)} = ${f2(c.stud.qe)} kN/m².`, '');
  L.push('COMPROBACIONES (aprovechamiento)');
  const w = (n, r) => L.push(`  ${n.padEnd(10)} ${f2(r.uT)}  ${r.uT <= 1 ? 'CUMPLE' : 'NO CUMPLE'}  NEd ${f2(r.N / 1000)} kN, MEd ${nf(r.My / 1e6, 3)} kNm (${r.c.n}); Nb,Rd ${f2(r.NbRd / 1000)} kN [${r.gov.n.toLowerCase()}], Mc,Rd ${nf(r.McRd / 1e6, 3)} kNm; flecha ${nf(r.dW, 1)}/${nf(r.dl, 1)} mm`);
  w('Montante', c.stud); if (c.jamb) w('Jambas', c.jamb);
  const b = (n, r) => L.push(`  ${n.padEnd(10)} ${f2(r.u)}  ${r.u <= 1 ? 'CUMPLE' : 'NO CUMPLE'}  ${r.n}×${r.p.id}, L ${nf(r.S && (n === 'Dintel' ? c.head.L : S.joist.L))} mm; MEd ${f2(r.M / 1e6)} / Mb,Rd ${f2(r.MbRd / 1e6)} kNm; VEd ${f2(r.V / 1000)} / Vb,Rd ${f2(r.VRd / 1000)} kN; flecha ${nf(r.dTot, 1)}/${nf(r.lim, 1)} mm; ${r.wc ? (r.wc.valid ? `apoyo Rw,Rd ${f2(r.wc.Rd / 1000)} kN (ec. ${r.wc.eq}, ss ${nf(r.wc.st * r.p.t)} mm)` : 'abolladura del alma fuera de ámbito') : 'rigidizador de alma en apoyos'}${r.f1 ? '; f1 ' + nf(r.f1, 1) + ' Hz' : ''}`);
  if (c.head) b('Dintel', c.head); b('Vigueta', c.joist);
  L.push('', 'Bases: EN 1993-1-3, EN 1993-1-5, CTE DB-SE y DB-SE-AE. Predimensionado: debe revisarlo un técnico competente.');
  return L.join('\n');
}
function renderProf() {
  const fy = fyOf(), list = PROF.filter(p => p.type === S.catType);
  $('#fC').setAttribute('aria-pressed', S.catType === 'C'); $('#fU').setAttribute('aria-pressed', S.catType === 'U');
  $('#cat').innerHTML = '<thead><tr><th>Perfil</th><th class="n">kg/m</th><th class="n">A mm²</th><th class="n">A<sub>eff</sub></th><th class="n">I<sub>y</sub> cm⁴</th><th class="n">W<sub>eff</sub> cm³</th><th class="n">M<sub>c,Rd</sub> kNm</th><th class="n">V<sub>b,Rd</sub> kN</th></tr></thead><tbody>' +
    list.map(p => { const A = SF.analyze(p, fy); return `<tr data-id="${esc(p.id)}" class="${p.id === S.sel ? 'sel' : ''}" tabindex="0"><td>${esc(p.id)}</td><td class="n">${nf(p.kgm, 2)}</td><td class="n">${nf(A.gr.A, 0)}</td><td class="n">${nf(A.comp.A, 0)}</td><td class="n">${nf(A.gr.Iy / 1e4, 1)}</td><td class="n">${nf(A.bend.W / 1000, 2)}</td><td class="n">${nf(A.bend.W * fy / S.mat.gM0 / 1e6, 2)}</td><td class="n">${nf(A.sh.V / S.mat.gM0 / 1000, 1)}</td></tr>`; }).join('') + '</tbody>';
  const p = P(S.sel), A = SF.analyze(p, fy), g = A.gr, d = A.comp.fl.d, db = A.bend.fl.d;
  $('#secName').textContent = p.id;
  $('#mComp').setAttribute('aria-pressed', S.secMode === 'comp'); $('#mBend').setAttribute('aria-pressed', S.secMode === 'bend');
  const rows = [['Peso', nf(p.kgm, 2) + ' kg/m'], ['A', nf(g.A, 1) + ' mm²'], ['I<sub>y</sub> / I<sub>z</sub>', nf(g.Iy / 1e4, 2) + ' / ' + nf(g.Iz / 1e4, 2) + ' cm⁴'],
    ['W<sub>el,y</sub>', nf(g.Wy / 1000, 2) + ' cm³'], ['i<sub>y</sub> / i<sub>z</sub>', nf(Math.sqrt(g.Iy / g.A), 1) + ' / ' + nf(Math.sqrt(g.Iz / g.A), 1) + ' mm'],
    ['I<sub>t</sub>', nf(g.It, 1) + ' mm⁴'], ['I<sub>w</sub>', nf(g.Iw / 1e6, 1) + ' cm⁶'], ['G desde el alma', nf(g.yc, 2) + ' mm'], ['C desde el alma', nf(g.ysc, 2) + ' mm'],
    ['ρ alma (compresión)', nf(A.comp.rw, 3)], ['ρ ala', nf(A.comp.fl.rf, 3)], ...(d ? [['ρ labio', nf(A.comp.fl.rc, 3)], ['σ<sub>cr,s</sub> compr. / flex.', nf(d.scr, 0) + ' / ' + nf(db.scr, 0) + ' MPa'], ['χ<sub>d</sub> compr. / flex.', nf(d.chi, 3) + ' / ' + nf(db.chi, 3)]] : []),
    ['A<sub>eff</sub> · e<sub>N</sub>', nf(A.comp.A, 1) + ' mm² · ' + nf(A.comp.eN, 2) + ' mm'], ['W<sub>eff,y</sub>', nf(A.bend.W / 1000, 2) + ' cm³'], ['I<sub>eff,y</sub>', nf(A.bend.Iy / 1e4, 2) + ' cm⁴']];
  $('#secProps').innerHTML = rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('');
  drawSec();
}
function render() {
  LAY = layout(); CALC = calcAll(LAY);
  renderMod(LAY); drawElev(); renderCalc(CALC); renderProf(); for (const f of HOOKS) f(); save();
}
function syncInputs() {
  for (const f of SYNC) f();
  for (const el of $$('[data-k]')) { const v = get(S, el.dataset.k); if (el.type === 'checkbox') el.checked = !!v; else el.value = v; }
  $('#j-Lb').disabled = !!S.joist.br; $('#j-ss').disabled = !!S.joist.stiff;
}

/* ---------- eventos ---------- */
document.addEventListener('input', e => {
  const el = e.target;
  if (el.dataset.k) {
    let v = el.type === 'checkbox' ? el.checked : el.value;
    if (el.type === 'number' || el.hasAttribute('data-num')) { v = parseFloat(v); if (!isFinite(v)) return; }
    set(S, el.dataset.k, v);
    if (el.dataset.k === 'wall.stud') { const u = matchTrack(P(v)); if (u) { S.wall.track = u.id; $('#w-track').value = u.id; } }
    if (el.dataset.k === 'joist.br') $('#j-Lb').disabled = !!v;
    if (el.dataset.k === 'joist.stiff') $('#j-ss').disabled = !!v;
    render();
  } else if (el.dataset.op) {
    const o = S.ops[+el.dataset.op], f = el.dataset.f;
    if (f === 't') { o.t = el.value; renderOps(); } else { const v = parseFloat(el.value); if (!isFinite(v)) return; o[f] = v; }
    render();
  }
});
document.addEventListener('click', e => {
  const d = e.target.closest('[data-del]');
  if (d) { S.ops.splice(+d.dataset.del, 1); renderOps(); render(); }
  const tr = e.target.closest('#cat tr[data-id]');
  if (tr) { S.sel = tr.dataset.id; renderProf(); save(); }
});
$('#cat').addEventListener('keydown', e => { const tr = e.target.closest('tr[data-id]'); if (tr && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); S.sel = tr.dataset.id; renderProf(); $(`#cat tr[data-id="${CSS.escape(S.sel)}"]`)?.focus(); } });
function addOp(t) {
  const lay = LAY, B = lay.B, last = lay.ops.reduce((a, o) => Math.max(a, o.z1), lay.B * 2);
  const w = t === 'P' ? 900 : 1200, x = Math.round((last + 2 * B + 100) / 10) * 10;
  S.ops.push({ t, x: x + w + 2 * B < lay.L ? x : Math.max(2 * B + 100, Math.round((lay.L - w) / 20) * 10), w, h: t === 'P' ? 2100 : 1200, sill: t === 'P' ? 0 : 900 });
  renderOps(); render();
}
$('#addV').onclick = () => addOp('V');
$('#addP').onclick = () => addOp('P');
$('#fromFloor').onclick = () => { const j = S.joist, k = j.L / 2000; S.ld.G = +(j.G * k).toFixed(2); S.ld.Q = +(j.Q * k).toFixed(2); syncInputs(); render(); };
$('#optAll').onclick = () => { optimise(); syncInputs(); render(); };
$('#reset').onclick = () => { const c = S.custom; S = clone(DEF); S.custom = c; syncInputs(); renderOps(); render(); };
$('#mComp').onclick = () => { S.secMode = 'comp'; renderProf(); save(); };
$('#mBend').onclick = () => { S.secMode = 'bend'; renderProf(); save(); };
$('#fC').onclick = () => { S.catType = 'C'; renderProf(); save(); };
$('#fU').onclick = () => { S.catType = 'U'; renderProf(); save(); };
$('#custom').addEventListener('submit', e => {
  e.preventDefault();
  const p = { type: $('#c-type').value, H: +$('#c-H').value, B: +$('#c-B').value, C: $('#c-type').value === 'C' ? +$('#c-C').value : 0, t: +$('#c-t').value };
  if (!(p.H > 20 && p.B > 10 && p.t > 0.3 && p.t < p.B / 3) || (p.type === 'C' && !(p.C > 3 * p.t))) return;
  if (!S.custom.some(q => SF.name(q) === SF.name(p))) S.custom.push(p);
  loadProfiles(); syncInputs(); S.sel = SF.name(p); S.catType = p.type; render();
});
$('#copy').onclick = async () => {
  const msg = $('#copyMsg');
  try { await navigator.clipboard.writeText($('#rep').textContent); msg.textContent = 'Informe copiado.'; }
  catch (e) { const r = document.createRange(); r.selectNodeContents($('#rep')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); msg.textContent = 'Texto seleccionado: pulsa Ctrl+C.'; }
};
function route() {
  const v = ['modulacion', 'calculo', 'edificio', 'perfiles'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'modulacion';
  for (const s of $$('.view')) s.classList.toggle('on', s.id === 'v-' + v);
  for (const a of $$('.tabs a')) a.toggleAttribute('aria-current', a.getAttribute('href') === '#' + v);
  drawElev(); drawSec();
}
window.addEventListener('hashchange', route);

const HOOKS = [], SYNC = [];
window.SFAPP = { get S() { return S; }, set S(v) { S = v; }, DEF, P, profiles: () => PROF, layout, wallMember, jambs, header, fyOf, qeOf, matchTrack, nf, esc, render, save, sync: () => syncInputs(), HOOKS, SYNC, $, $$ };
loadProfiles(); syncInputs(); renderOps(); render(); 
document.dispatchEvent(new Event('sfapp-ready'));
route();
}
