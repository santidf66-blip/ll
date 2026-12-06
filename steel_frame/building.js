/* Edificio: planta de muros, varias plantas, forjados y cubierta, bajada de cargas y modelo 3D */
{
const A = window.SFAPP, SF = window.SF, { P, nf, esc, $, $$ } = A;
const B = () => A.S.bld;
const OSB = 18, GAP = 900;
const TOL = 1;

/* ---------- geometría de planta ---------- */
function segDist(px, py, w) {
  const dx = w.x2 - w.x1, dy = w.y2 - w.y1, L2 = dx * dx + dy * dy;
  const t = L2 ? Math.max(0, Math.min(1, ((px - w.x1) * dx + (py - w.y1) * dy) / L2)) : 0;
  return Math.hypot(px - w.x1 - t * dx, py - w.y1 - t * dy);
}
const same = (ax, ay, bx, by) => Math.abs(ax - bx) < TOL && Math.abs(ay - by) < TOL;
function geo(b) {
  const d = P(b.stud).H;
  const G = b.walls.map((w, i) => {
    const dx = w.x2 - w.x1, dy = w.y2 - w.y1, L = Math.hypot(dx, dy);
    return { i, w, L, ux: dx / L, uy: dy / L };
  }).filter(g => g.L > 300);
  const bb = { x0: Math.min(...G.map(g => Math.min(g.w.x1, g.w.x2))), x1: Math.max(...G.map(g => Math.max(g.w.x1, g.w.x2))), y0: Math.min(...G.map(g => Math.min(g.w.y1, g.w.y2))), y1: Math.max(...G.map(g => Math.max(g.w.y1, g.w.y2))) };
  for (const g of G) {
    const off = (px, py) => {
      let sh = false, ex = false;
      for (const h of G) {
        if (h === g || segDist(px, py, h.w) > TOL) continue;
        const end = same(px, py, h.w.x1, h.w.y1) || same(px, py, h.w.x2, h.w.y2);
        if (!end || h.i < g.i) sh = true; else ex = true;
      }
      return sh ? d / 2 : ex ? -d / 2 : 0;
    };
    g.a0 = off(g.w.x1, g.w.y1); g.a1 = off(g.w.x2, g.w.y2); g.Le = g.L - g.a0 - g.a1;
    g.par = Math.abs(g.uy) < 1e-3 ? 'x' : Math.abs(g.ux) < 1e-3 ? 'y' : 'o';
    const on = (k, v) => Math.abs(g.w[k + '1'] - v) < TOL && Math.abs(g.w[k + '2'] - v) < TOL;
    g.ext = on('x', bb.x0) || on('x', bb.x1) || on('y', bb.y0) || on('y', bb.y1);
  }
  return { G, bb, d };
}

/* viguetas: dir = eje en que salvan la luz; apoyan en muros perpendiculares a ese eje */
function joists(b, Gm) {
  const { G, bb } = Gm, dy = b.jdir === 'y';
  const sup = G.filter(g => g.par === (dy ? 'x' : 'y'));
  const c0 = dy ? bb.x0 : bb.y0, c1 = dy ? bb.x1 : bb.y1, js = +b.js;
  const lines = []; for (let c = c0; c < c1 - 50; c += js) lines.push(c); lines.push(c1);
  const pieces = [], trib = {};
  for (const c of lines) {
    const S = [];
    for (const g of sup) {
      const lo = dy ? Math.min(g.w.x1, g.w.x2) : Math.min(g.w.y1, g.w.y2), hi = dy ? Math.max(g.w.x1, g.w.x2) : Math.max(g.w.y1, g.w.y2);
      if (c < lo - TOL || c > hi + TOL) continue;
      const v = dy ? g.w.y1 : g.w.x1;
      if (!S.some(q => Math.abs(q.v - v) < TOL)) S.push({ v, g });
    }
    S.sort((p, q) => p.v - q.v);
    for (let k = 0; k < S.length; k++) {
      const sl = k ? S[k].v - S[k - 1].v : 0, sr = k < S.length - 1 ? S[k + 1].v - S[k].v : 0;
      trib[S[k].g.i] = Math.max(trib[S[k].g.i] || 0, (sl + sr) / 2);
      if (sr > 50) pieces.push({ c, a: S[k].v, b: S[k + 1].v, span: sr, edge: c === c0 || c === c1 });
    }
  }
  const covered = lines.filter(c => pieces.some(p => p.c === c)).length;
  return { pieces, trib, lines, sup, covered };
}

/* ---------- análisis ---------- */
function analyse() {
  const b = B(), Gm = geo(b);
  if (!Gm.G.length) return null;
  const J = joists(b, Gm), n = +b.n, H = +b.H, st = P(b.stud), hp = P(b.head), gw = A.S.ld.gw;
  const walls = Gm.G.map(g => {
    const lay = A.layout({ L: g.Le, H, s: +b.s, stud: b.stud, track: b.track, head: b.head, hn: A.S.head.n, rows: +b.rows, corner: true, ops: g.w.ops.map(o => Object.assign({}, o, { x: o.x - g.a0 })) });
    return { g, lay, trib: J.trib[g.i] ?? b.js / 2, bearing: J.trib[g.i] != null };
  });
  const st_ = [];
  for (let i = 0; i < n; i++) {
    const k = n - 1 - i;
    st_.push(walls.map(W => {
      const t = W.trib / 1000;
      const ov = { G: t * (b.Gf * k + b.Gr) + gw * H / 1000 * k, Q: t * b.Qf * k, S: t * Math.max(b.Sr, b.Qr), qe: W.g.ext ? A.qeOf() : 0, rows: +b.rows, gw };
      const stud = A.wallMember(st, W.lay.s, 1, W.lay, ov);
      const jamb = W.lay.ops.length ? A.jambs(st, W.lay, ov) : null;
      const head = A.header(hp, A.S.head.n, W.lay, ov);
      return { W, ov, stud, jamb, head, u: Math.max(stud.uT, jamb ? jamb.uT : 0, head ? head.u : 0) };
    }));
  }
  const levels = [];
  for (let l = 0; l < n; l++) {
    const roof = l === n - 1, jp = P(b.jp), s = b.js / 1000, J_ = A.S.joist;
    const V = roof ? Math.max(b.Qr, b.Sr) : b.Qf, G = roof ? b.Gr : b.Gf;
    const spans = [...new Set(J.pieces.map(p => Math.round(p.span)))].sort((x, y) => y - x);
    const res = {};
    for (const L of spans) res[L] = SF.beam({ p: jp, n: 1, fy: A.fyOf(), gM0: A.S.mat.gM0, gM1: A.S.mat.gM1, L, qd: (1.35 * G + 1.5 * V) * s, qk: (G + V) * s, qQk: V * s, qm: (G + (roof ? 0 : 0.3 * V)) * s, lim: J_.lim, Lb: J_.br ? 0 : +J_.Lb, ss: st.H, rt: A.S.mat.rt, stiff: !!J_.stiff });
    const u = Math.max(0, ...Object.values(res).map(r => r.u));
    levels.push({ l, roof, spans, res, u, G, V });
  }
  return { b, Gm, J, walls, st: st_, levels, n, H };
}

/* ---------- piezas del modelo ---------- */
const RIM = jp => A.matchTrack(jp) || jp;
function model(R) {
  const b = R.b, H = R.H, jp = P(b.jp), jh = jp.H, d = R.Gm.d, M = [];
  const zb = i => i * (H + jh + OSB);
  for (let i = 0; i < R.n; i++) {
    for (const r of R.st[i]) {
      const g = r.W.g, seen = new Set();
      for (const m of r.W.lay.M) {
        const ca = g.a0 + (m.x0 + m.x1) / 2;
        const u = /Jamba/.test(m.role) ? r.jamb && r.jamb.uT : m.role === 'Dintel' ? r.head && r.head.u : /^Montante/.test(m.role) ? r.stud.uT : null;
        const draw = !(m.role === 'Dintel' && seen.has(m.op)); if (m.role === 'Dintel') seen.add(m.op);
        M.push({ x: g.w.x1 + g.ux * ca, y: g.w.y1 + g.uy * ca, z: zb(i) + (m.y0 + m.y1) / 2, a: m.x1 - m.x0, c: d, v: m.y1 - m.y0, rot: Math.atan2(g.uy, g.ux), role: m.role, prof: m.prof, len: m.len, i, wall: g.i, u, draw });
      }
    }
    const roof = i === R.n - 1, lv = R.levels[i], z = zb(i) + H + jh / 2, dy = b.jdir === 'y';
    for (const p of R.J.pieces) {
      const mid = (p.a + p.b) / 2;
      M.push({ x: dy ? p.c : mid, y: dy ? mid : p.c, z, a: p.span, c: jp.B, v: jh, rot: dy ? Math.PI / 2 : 0, role: roof ? 'Vigueta de cubierta' : 'Vigueta', prof: jp.id, len: Math.round(p.span), i, wall: null, u: lv.res[Math.round(p.span)].u, draw: true, span: p.span });
    }
    for (const g of R.J.sup) if (g.ext) {
      const rp = RIM(jp);
      M.push({ x: (g.w.x1 + g.w.x2) / 2, y: (g.w.y1 + g.w.y2) / 2, z, a: g.L + d, c: 6, v: jh, rot: Math.atan2(g.uy, g.ux), role: 'Cenefa', prof: rp.id, len: Math.round(g.L + d), i, wall: g.i, u: null, draw: true });
    }
  }
  return M;
}
function bom(M) {
  const t = {}, perStorey = {};
  for (const m of M) {
    const k = m.prof, kg = m.len / 1000 * P(k).kgm;
    (t[k] = t[k] || { prof: k, n: 0, m: 0, kg: 0 }); t[k].n++; t[k].m += m.len / 1000; t[k].kg += kg;
    perStorey[m.i] = (perStorey[m.i] || 0) + kg;
  }
  return { rows: Object.values(t).sort((a, b) => b.kg - a.kg), perStorey };
}

/* ---------- visor 3D ---------- */
const v3 = $('#v3'), cv = $('#c3');
let R3 = null, MODEL = [], VIS = [], dirty = true, RES = null;
const ROLE_COL = { 'Montante': '#b9bec3', 'Montante de esquina': '#b9bec3', 'Montante corto sobre dintel': '#b9bec3', 'Montante corto bajo antepecho': '#b9bec3', 'Jamba': '#8d949b', 'Jamba de apoyo': '#8d949b', 'Dintel': '#4d555d', 'Solera inferior': '#6c757e', 'Canal superior': '#6c757e', 'Canal de antepecho': '#6c757e', 'Bloqueo': '#9da4ab', 'Vigueta': '#a7b6c4', 'Vigueta de cubierta': '#c4b49a', 'Cenefa': '#5e6871' };
function ramp(u) {
  if (u == null) return '#e4e4e0';
  const st = [[0, [200, 205, 210]], [0.5, [184, 196, 160]], [0.8, [255, 222, 0]], [1, [255, 140, 0]], [1.0001, [200, 20, 28]]];
  if (u > 1) return '#c8141c';
  let k = 0; while (k < st.length - 2 && u > st[k + 1][0]) k++;
  const [u0, c0] = st[k], [u1, c1] = st[k + 1], f = Math.max(0, Math.min(1, (u - u0) / (u1 - u0)));
  return '#' + c0.map((c, j) => Math.round(c + (c1[j] - c) * f).toString(16).padStart(2, '0')).join('');
}
function init3d() {
  if (R3) return R3;
  if (!window.THREE) { $('#v3msg').textContent = 'No se ha podido cargar el visor 3D (three.js). La planta, el cálculo y el despiece siguen disponibles.'; return null; }
  const T = THREE, renderer = new T.WebGLRenderer({ canvas: cv, antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(38, 1, 0.1, 1000);
  scene.add(new T.HemisphereLight(0xffffff, 0x777770, 0.85));
  const sun = new T.DirectionalLight(0xffffff, 0.55); sun.position.set(-6, 10, 8); scene.add(sun);
  const grid = new T.GridHelper(60, 60, 0x9a9a94, 0xc8c8c2); grid.material.transparent = true; grid.material.opacity = 0.5; scene.add(grid);
  R3 = { T, renderer, scene, camera, grid, mesh: null, plates: null, target: new T.Vector3(), r: 20, th: -0.85, ph: 1.05, raf: 0 };
  const ro = new ResizeObserver(() => { const w = v3.clientWidth, h = v3.clientHeight; if (!w) return; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); draw3(); });
  ro.observe(v3);
  controls();
  return R3;
}
function draw3() {
  if (!R3 || R3.raf) return;
  R3.raf = requestAnimationFrame(() => {
    R3.raf = 0;
    const { camera, target, r, th, ph } = R3;
    camera.position.set(target.x + r * Math.sin(ph) * Math.cos(th), target.y + r * Math.cos(ph), target.z - r * Math.sin(ph) * Math.sin(th));
    camera.lookAt(target);
    R3.renderer.render(R3.scene, camera);
  });
}
function fit() {
  if (!R3 || !RES) return;
  const bb = RES.Gm.bb, n = B().show === 'all' ? RES.n : 1, h = n * (RES.H + P(B().jp).H) / 1000;
  R3.target.set((bb.x0 + bb.x1) / 2000, h / 2, -(bb.y0 + bb.y1) / 2000);
  R3.r = 1.25 * Math.max((bb.x1 - bb.x0) / 1000, (bb.y1 - bb.y0) / 1000, h) + 6; R3.th = -0.85; R3.ph = 1.05;
  draw3();
}
function build3d() {
  if (!init3d() || !RES) return;
  const { T, scene } = R3, b = B();
  scene.background = new T.Color(getComputedStyle(v3).backgroundColor);
  if (R3.mesh) { scene.remove(R3.mesh); R3.mesh.geometry.dispose(); R3.mesh.material.dispose(); R3.mesh.dispose && R3.mesh.dispose(); }
  if (R3.plates) { scene.remove(R3.plates); R3.plates.traverse(o => { o.geometry && o.geometry.dispose(); o.material && o.material.dispose(); }); }
  const show = b.show === 'all' ? null : +b.show, gap = b.gap ? GAP : 0;
  VIS = MODEL.filter(m => m.draw && (show == null || m.i === show));
  const mesh = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshLambertMaterial({ color: 0xffffff }), Math.max(1, VIS.length));
  const o = new T.Object3D(), col = new T.Color();
  VIS.forEach((m, k) => {
    o.position.set(m.x / 1000, (m.z + m.i * gap) / 1000, -m.y / 1000);
    o.rotation.set(0, m.rot, 0);
    o.scale.set(Math.max(m.a, 1) / 1000, Math.max(m.v, 1) / 1000, Math.max(m.c, 1) / 1000);
    o.updateMatrix(); mesh.setMatrixAt(k, o.matrix);
    mesh.setColorAt(k, col.set(b.view === 'util' ? ramp(m.u) : ROLE_COL[m.role] || '#b9bec3'));
  });
  mesh.count = VIS.length; mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  scene.add(mesh); R3.mesh = mesh;
  const grp = new T.Group();
  if (b.osb) {
    const bb = RES.Gm.bb, d = RES.Gm.d, jh = P(b.jp).H;
    for (let i = 0; i < RES.n; i++) {
      if (show != null && show !== i) continue;
      const pl = new T.Mesh(new T.BoxGeometry((bb.x1 - bb.x0 + d) / 1000, OSB / 1000, (bb.y1 - bb.y0 + d) / 1000), new T.MeshLambertMaterial({ color: 0xd8bf8a, transparent: true, opacity: 0.28, depthWrite: false }));
      pl.position.set((bb.x0 + bb.x1) / 2000, (i * (RES.H + jh + OSB) + RES.H + jh + OSB / 2 + i * gap) / 1000, -(bb.y0 + bb.y1) / 2000);
      grp.add(pl);
    }
  }
  scene.add(grp); R3.plates = grp;
  draw3();
}
function controls() {
  const pts = new Map(); let last = null, moved = 0, pinch = null;
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); last = { x: e.clientX, y: e.clientY, pan: e.button === 2 || e.shiftKey }; moved = 0; pinch = null; });
  cv.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 2) {
      const [a, c] = [...pts.values()], dist = Math.hypot(a.x - c.x, a.y - c.y);
      if (pinch) R3.r = Math.max(2, Math.min(300, R3.r * pinch / dist));
      pinch = dist; moved += 10; draw3(); return;
    }
    const dx = e.clientX - last.x, dy = e.clientY - last.y; moved += Math.abs(dx) + Math.abs(dy);
    if (last.pan) pan(dx, dy); else { R3.th -= dx * 0.008; R3.ph = Math.max(0.08, Math.min(1.55, R3.ph - dy * 0.008)); }
    last.x = e.clientX; last.y = e.clientY; draw3();
  });
  const up = e => { if (pts.has(e.pointerId) && pts.size === 1 && moved < 5) pick(e); pts.delete(e.pointerId); if (pts.size < 2) pinch = null; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', e => pts.delete(e.pointerId));
  cv.addEventListener('contextmenu', e => e.preventDefault());
  cv.addEventListener('wheel', e => { e.preventDefault(); R3.r = Math.max(2, Math.min(300, R3.r * Math.exp(e.deltaY * 0.001))); draw3(); }, { passive: false });
  cv.addEventListener('keydown', e => {
    const k = { ArrowLeft: [0.12, 0], ArrowRight: [-0.12, 0], ArrowUp: [0, 0.08], ArrowDown: [0, -0.08] }[e.key];
    if (k) { e.preventDefault(); R3.th += k[0]; R3.ph = Math.max(0.08, Math.min(1.55, R3.ph + k[1])); draw3(); }
    if (e.key === '+' || e.key === '-') { R3.r *= e.key === '+' ? 0.9 : 1.1; draw3(); }
  });
}
function pan(dx, dy) {
  const { T, camera } = R3, k = R3.r * 0.0016;
  const right = new T.Vector3().setFromMatrixColumn(camera.matrix, 0), upv = new T.Vector3().setFromMatrixColumn(camera.matrix, 1);
  R3.target.addScaledVector(right, -dx * k).addScaledVector(upv, dy * k);
}
function pick(e) {
  if (!R3 || !R3.mesh) return;
  const { T } = R3, rc = new T.Raycaster(), r = cv.getBoundingClientRect();
  rc.setFromCamera(new T.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), R3.camera);
  const hit = rc.intersectObject(R3.mesh)[0];
  const m = hit && VIS[hit.instanceId];
  $('#pick').textContent = m ? `${storeyName(m.i, m.role)} · ${m.wall != null ? 'muro ' + (m.wall + 1) + ' · ' : ''}${m.role} · ${m.prof} · ${nf(m.len)} mm${m.u != null ? ' · aprovechamiento ' + nf(m.u, 2) : ''}` : 'Pulsa una pieza para ver sus datos.';
  if (m && m.wall != null && B().sel !== m.wall) { B().sel = m.wall; renderWallsTable(); renderOpsB(); planDraw(); }
}
const storeyName = (i, role) => role && /cubierta/.test(role) ? 'Cubierta' : i === 0 ? 'Planta baja' : `Planta ${i}`;

/* ---------- planta 2D ---------- */
const plan = $('#planSvg');
function planDraw() {
  if (!RES || !plan.clientWidth) return;
  const W = plan.clientWidth, Hh = plan.clientHeight, { bb, G, d } = RES.Gm, b = B(), m = 34;
  const k = Math.min((W - 2 * m) / (bb.x1 - bb.x0 || 1), (Hh - 2 * m) / (bb.y1 - bb.y0 || 1));
  const ox = (W - (bb.x1 - bb.x0) * k) / 2, oy = (Hh + (bb.y1 - bb.y0) * k) / 2;
  const X = x => ox + (x - bb.x0) * k, Y = y => oy - (y - bb.y0) * k;
  let o = '';
  for (const p of RES.J.pieces) {
    const [x1, y1, x2, y2] = b.jdir === 'y' ? [p.c, p.a, p.c, p.b] : [p.a, p.c, p.b, p.c];
    o += `<line x1="${X(x1)}" y1="${Y(y1)}" x2="${X(x2)}" y2="${Y(y2)}" stroke="var(--rule)" stroke-width="1"/>`;
  }
  const lw = Math.max(5, d * k);
  for (const g of G) {
    const w = g.w, sel = g.i === b.sel, r = RES.st[0].find(q => q.W.g === g);
    o += `<line x1="${X(w.x1)}" y1="${Y(w.y1)}" x2="${X(w.x2)}" y2="${Y(w.y2)}" stroke="${sel ? 'var(--y)' : 'var(--ink)'}" stroke-width="${lw}" stroke-linecap="square"/>`;
    for (const op of w.ops) {
      const a = op.x, c = op.x + op.w;
      o += `<line x1="${X(w.x1 + g.ux * a)}" y1="${Y(w.y1 + g.uy * a)}" x2="${X(w.x1 + g.ux * c)}" y2="${Y(w.y1 + g.uy * c)}" stroke="var(--bg)" stroke-width="${lw - 2.5}"/>`;
    }
    o += `<line x1="${X(w.x1)}" y1="${Y(w.y1)}" x2="${X(w.x2)}" y2="${Y(w.y2)}" stroke="transparent" stroke-width="22" data-wsel="${g.i}" style="cursor:pointer"/>`;
    const mx = X((w.x1 + w.x2) / 2) - g.uy * 14, my = Y((w.y1 + w.y2) / 2) - g.ux * 14;
    o += `<circle cx="${mx}" cy="${my}" r="11" fill="var(--bg)" stroke="var(--ink)" pointer-events="none"/><text x="${mx}" y="${my + 4.5}" text-anchor="middle" pointer-events="none" style="stroke:none">${g.i + 1}</text>`;
  }
  o += `<text x="${X((bb.x0 + bb.x1) / 2)}" y="${Hh - 8}" text-anchor="middle">${nf(bb.x1 - bb.x0)} mm</text><text transform="translate(${14} ${Y((bb.y0 + bb.y1) / 2)}) rotate(-90)" text-anchor="middle">${nf(bb.y1 - bb.y0)} mm</text>`;
  plan.innerHTML = o;
}
const roP = new ResizeObserver(planDraw); roP.observe(plan);
plan.addEventListener('click', e => { const t = e.target.closest('[data-wsel]'); if (t) { B().sel = +t.dataset.wsel; renderWallsTable(); renderOpsB(); planDraw(); A.save(); } });

/* ---------- tablas ---------- */
const cell = u => u == null ? '<td class="n">—</td>' : `<td class="n${u > 1 ? ' no' : ''}">${nf(u, 2)}</td>`;
function renderWallsTable() {
  const b = B();
  $('#walls').innerHTML = '<thead><tr><th>Muro</th><th class="n">x₁</th><th class="n">y₁</th><th class="n">x₂</th><th class="n">y₂</th><th></th></tr></thead><tbody>' +
    b.walls.map((w, i) => `<tr class="${i === b.sel ? 'sel' : ''}"><td><button type="button" data-wpick="${i}" aria-label="Editar huecos del muro ${i + 1}">${i + 1}</button></td>` +
      ['x1', 'y1', 'x2', 'y2'].map(f => `<td><input type="number" step="10" data-w="${i}" data-f="${f}" value="${w[f]}" aria-label="${f} muro ${i + 1}"></td>`).join('') +
      `<td><button type="button" data-wdel="${i}" aria-label="Quitar muro ${i + 1}" title="Quitar muro">×</button></td></tr>`).join('') + '</tbody>';
}
function renderOpsB() {
  const b = B(), w = b.walls[b.sel];
  $('#bopsTitle').textContent = w ? `Huecos del muro ${b.sel + 1}` : 'Huecos';
  if (!w) { $('#bops').innerHTML = ''; return; }
  $('#bops').innerHTML = `<thead><tr><th>Hueco</th><th class="n">x</th><th class="n">Ancho</th><th class="n">Alto</th><th class="n">Antepecho</th><th></th></tr></thead><tbody>` +
    w.ops.map((o, i) => `<tr><td><select data-bop="${i}" data-f="t" aria-label="Tipo"><option value="V"${o.t === 'V' ? ' selected' : ''}>Ventana</option><option value="P"${o.t === 'P' ? ' selected' : ''}>Puerta</option></select></td>` +
      ['x', 'w', 'h', 'sill'].map(f => `<td><input type="number" step="10" min="0" data-bop="${i}" data-f="${f}" value="${o[f]}"${f === 'sill' && o.t === 'P' ? ' disabled' : ''} aria-label="${f}"></td>`).join('') +
      `<td><button type="button" data-bdel="${i}" aria-label="Quitar hueco" title="Quitar hueco">×</button></td></tr>`).join('') +
    (w.ops.length ? '' : '<tr><td colspan="6" class="note">Muro ciego.</td></tr>') + '</tbody>';
}
function renderResults(R, M) {
  const b = B(), bm = bom(M), kg = bm.rows.reduce((a, r) => a + r.kg, 0), area = (R.Gm.bb.x1 - R.Gm.bb.x0) * (R.Gm.bb.y1 - R.Gm.bb.y0) / 1e6 * R.n;
  let worst = { u: 0 };
  R.st.forEach((row, i) => row.forEach(r => { if (r.u > worst.u) worst = { u: r.u, t: `${storeyName(i)}, muro ${r.W.g.i + 1}` }; }));
  R.levels.forEach(l => { if (l.u > worst.u) worst = { u: l.u, t: l.roof ? 'viguetas de cubierta' : `viguetas sobre ${storeyName(l.l).toLowerCase()}` }; });
  $('#bTitle').textContent = worst.u > 1 ? `No cumple: ${worst.t} llega al ${nf(worst.u * 100)} %` : `Todo cumple. Lo más exigido: ${worst.t}, al ${nf(worst.u * 100)} %`;
  $('#bSum').innerHTML = [[nf(kg, 0) + ' kg', 'acero estructural'], [nf(kg / area, 1), 'kg/m² construido'], [nf(area, 1) + ' m²', `en ${R.n} planta${R.n > 1 ? 's' : ''}`], [M.length, 'piezas'], [nf(worst.u, 2), 'aprovechamiento máximo']]
    .map(([v, s]) => `<div><b>${v}</b><span>${s}</span></div>`).join('');
  let h = '<thead><tr><th>Planta</th><th>Muro</th><th class="n">G · Q · S kN/m</th><th class="n">Viento</th><th class="n">Montante</th><th class="n">Jambas</th><th class="n">Dintel</th></tr></thead><tbody>';
  for (let i = R.n - 1; i >= 0; i--) for (const r of R.st[i]) h += `<tr><td>${storeyName(i)}</td><td>${r.W.g.i + 1}${r.W.bearing ? '' : ' <span class="note">(sin forjado)</span>'}</td><td class="n">${nf(r.ov.G, 1)} · ${nf(r.ov.Q, 1)} · ${nf(r.ov.S, 1)}</td><td class="n">${r.ov.qe ? nf(r.ov.qe, 2) : '—'}</td>${cell(r.stud.uT)}${cell(r.jamb && r.jamb.uT)}${cell(r.head && r.head.u)}</tr>`;
  $('#bChk').innerHTML = h + '</tbody>';
  $('#bLev').innerHTML = '<thead><tr><th>Nivel</th><th class="n">Luces mm</th><th class="n">q<sub>Ed</sub> kN/m</th><th class="n">Flexión</th><th class="n">Cortante</th><th class="n">Abolladura</th><th class="n">Flecha</th></tr></thead><tbody>' +
    R.levels.slice().reverse().map(l => { const r = l.res[l.spans[0]]; return r ? `<tr><td>${l.roof ? 'Cubierta' : 'Forjado sobre ' + storeyName(l.l).toLowerCase()}</td><td class="n">${l.spans.map(x => nf(x)).join(', ')}</td><td class="n">${nf((1.35 * l.G + 1.5 * l.V) * b.js / 1000, 2)}</td>${cell(r.uM)}${cell(r.uV)}${cell(r.wc ? r.uW : null)}${cell(r.uD)}</tr>` : ''; }).join('') + '</tbody>';
  $('#bBom').innerHTML = '<thead><tr><th>Perfil</th><th class="n">Piezas</th><th class="n">m</th><th class="n">kg</th></tr></thead><tbody>' +
    bm.rows.map(r => `<tr><td class="p">${esc(r.prof)}</td><td class="n">${r.n}</td><td class="n">${nf(r.m, 1)}</td><td class="n">${nf(r.kg, 0)}</td></tr>`).join('') +
    `<tr><td><b>Total</b></td><td class="n"><b>${M.length}</b></td><td class="n"><b>${nf(bm.rows.reduce((a, r) => a + r.m, 0), 1)}</b></td><td class="n"><b>${nf(kg, 0)}</b></td></tr></tbody>`;
  $('#bStorey').textContent = Object.keys(bm.perStorey).map(i => `${storeyName(+i)}${+i === R.n - 1 ? ' + cubierta' : ' + forjado'}: ${nf(bm.perStorey[i], 0)} kg`).join(' · ');
  const warn = [];
  for (const r of R.st[0]) for (const w of r.W.lay.warn) warn.push(`Muro ${r.W.g.i + 1}: ${w}`);
  if (R.Gm.G.some(g => g.par === 'o')) warn.push('Hay muros oblicuos: se modelan y calculan, pero no sirven de apoyo a las viguetas.');
  if (R.J.covered < R.J.lines.length) warn.push(`${R.J.lines.length - R.J.covered} líneas de viguetas no encuentran dos apoyos: revisa la dirección del forjado.`);
  $('#bWarn').innerHTML = warn.map(esc).join('<br>');
  $('#leg').hidden = b.view !== 'util';
  const sel = $('#b-show'), cur = String(b.show);
  sel.innerHTML = '<option value="all">Todas las plantas</option>' + Array.from({ length: R.n }, (_, i) => `<option value="${i}">${storeyName(i)}${i === R.n - 1 ? ' y cubierta' : ''}</option>`).join('');
  sel.value = [...sel.options].some(o => o.value === cur) ? cur : 'all';
  for (const [id, v] of [['#bvMat', 'mat'], ['#bvUtil', 'util']]) $(id).setAttribute('aria-pressed', b.view === v);
}

/* ---------- ciclo ---------- */
const visible = () => location.hash === '#edificio';
function update() {
  const b = B();
  if (b.sel >= b.walls.length) b.sel = Math.max(0, b.walls.length - 1);
  RES = analyse();
  if (!RES) { $('#bTitle').textContent = 'Dibuja al menos un muro'; MODEL = []; return; }
  MODEL = model(RES);
  renderResults(RES, MODEL); planDraw();
  dirty = true; if (visible()) { build3d(); dirty = false; }
}
let first = true;
function onRoute() {
  if (!visible()) return;
  planDraw();
  if (dirty) { build3d(); dirty = false; }
  if (first && R3) { first = false; fit(); }
}
window.addEventListener('hashchange', onRoute);
A.HOOKS.push(update);
A.SYNC.push(() => { renderWallsTable(); renderOpsB(); });

function optimise() {
  const b = B(), Cs = A.profiles().filter(p => p.type === 'C').sort((x, y) => x.kgm - y.kgm), keep = { stud: b.stud, head: b.head, jp: b.jp, track: b.track };
  const ok = (key, test) => { for (const p of Cs) { b[key] = p.id; const R = analyse(); if (R && test(R)) return p; } b[key] = keep[key]; return null; };
  const st = ok('stud', R => R.st.every(row => row.every(r => r.stud.uT <= 1 && (!r.jamb || r.jamb.uT <= 1))));
  if (st) { const u = A.matchTrack(st); if (u) b.track = u.id; }
  ok('head', R => R.st.every(row => row.every(r => !r.head || r.head.u <= 1)));
  ok('jp', R => R.levels.every(l => l.u <= 1));
}

document.addEventListener('input', e => {
  const el = e.target, b = B();
  if (el.dataset.w != null) { const v = parseFloat(el.value); if (!isFinite(v)) return; b.walls[+el.dataset.w][el.dataset.f] = v; A.render(); }
  else if (el.dataset.bop != null) {
    const o = b.walls[b.sel].ops[+el.dataset.bop], f = el.dataset.f;
    if (f === 't') { o.t = el.value; if (o.t === 'P') { o.sill = 0; o.h = 2100; } renderOpsB(); } else { const v = parseFloat(el.value); if (!isFinite(v)) return; o[f] = v; }
    A.render();
  } else if (el.id === 'b-show') { b.show = el.value; A.save(); build3d(); fit(); }
});
document.addEventListener('click', e => {
  const b = B(), t = e.target.closest('[data-wpick],[data-wdel],[data-bdel]');
  if (!t) return;
  if (t.dataset.wpick != null) { b.sel = +t.dataset.wpick; renderWallsTable(); renderOpsB(); planDraw(); A.save(); return; }
  if (t.dataset.wdel != null) { b.walls.splice(+t.dataset.wdel, 1); b.sel = Math.min(b.sel, b.walls.length - 1); }
  if (t.dataset.bdel != null) b.walls[b.sel].ops.splice(+t.dataset.bdel, 1);
  renderWallsTable(); renderOpsB(); A.render();
});
$('#bAddWall').onclick = () => {
  const b = B(), l = b.walls[b.walls.length - 1] || { x2: 0, y2: 0 };
  b.walls.push({ x1: l.x2, y1: l.y2, x2: l.x2 + 3000, y2: l.y2, ops: [] }); b.sel = b.walls.length - 1;
  renderWallsTable(); renderOpsB(); A.render();
};
const addOp = t => {
  const b = B(), w = b.walls[b.sel]; if (!w) return;
  const L = Math.hypot(w.x2 - w.x1, w.y2 - w.y1), last = w.ops.reduce((a, o) => Math.max(a, o.x + o.w), 300), wd = t === 'P' ? 900 : 1200;
  w.ops.push({ t, x: last + 600 + wd < L - 300 ? Math.round((last + 600) / 10) * 10 : Math.max(300, Math.round((L - wd) / 20) * 10), w: wd, h: t === 'P' ? 2100 : 1200, sill: t === 'P' ? 0 : 900 });
  renderOpsB(); A.render();
};
$('#bAddV').onclick = () => addOp('V');
$('#bAddP').onclick = () => addOp('P');
$('#bHouse').onclick = () => { const b = B(), d = JSON.parse(JSON.stringify(A.DEF.bld)); b.walls = d.walls; b.jdir = 'y'; b.sel = 0; renderWallsTable(); renderOpsB(); A.render(); first = true; onRoute(); fit(); };
$('#bBox').onclick = () => {
  const b = B();
  b.walls = [{ x1: 0, y1: 0, x2: 6000, y2: 0, ops: [{ t: 'P', x: 800, w: 900, h: 2100, sill: 0 }, { t: 'V', x: 3200, w: 1500, h: 1200, sill: 900 }] }, { x1: 6000, y1: 0, x2: 6000, y2: 4000, ops: [{ t: 'V', x: 1400, w: 1200, h: 1200, sill: 900 }] }, { x1: 6000, y1: 4000, x2: 0, y2: 4000, ops: [{ t: 'V', x: 2200, w: 1500, h: 1200, sill: 900 }] }, { x1: 0, y1: 4000, x2: 0, y2: 0, ops: [] }];
  b.jdir = 'y'; b.sel = 0; renderWallsTable(); renderOpsB(); A.render(); fit();
};
$('#bOpt').onclick = () => { optimise(); A.sync(); A.render(); };
$('#bvMat').onclick = () => { B().view = 'mat'; A.save(); update(); };
$('#bvUtil').onclick = () => { B().view = 'util'; A.save(); update(); };
$('#bFit').onclick = fit;

renderWallsTable(); renderOpsB(); update(); onRoute();
}
