/* Motor de cálculo Steel Frame — perfiles de acero conformado en frío
 * Base: EN 1993-1-3 / EN 1993-1-5 (anchos eficaces, abolladura distorsional, pandeo),
 * acciones y combinaciones según CTE DB-SE / DB-SE-AE.
 * Unidades internas: N, mm, MPa.  Cargas de entrada en kN/m o kN/m² (1 kN/m = 1 N/mm).
 */
(function (root) {
  'use strict';
  const E = 210000, G = 81000, NU = 0.3, RHO = 7.85e-6;
  const STEELS = { S280GD: 280, S320GD: 320, S350GD: 350, S390GD: 390, S450GD: 450 };

  /* ---------- catálogo ---------- */
  function catalog() {
    const L = [];
    const Cs = [[90, 40, 12], [100, 40, 12], [150, 40, 12], [200, 40, 12], [200, 50, 15], [250, 50, 15], [300, 50, 15]];
    const ts = [1.0, 1.2, 1.5, 2.0, 2.5];
    for (const [H, B, C] of Cs) for (const t of ts) {
      if (H >= 200 && t < 1.2) continue;
      L.push({ type: 'C', H, B, C, t });
    }
    for (const H of [92, 102, 152, 203, 253, 303]) for (const t of [1.0, 1.2, 1.5, 2.0]) L.push({ type: 'U', H, B: 35, C: 0, t });
    return L.map(p => Object.assign(p, { id: name(p) }));
  }
  function fmt(x) { return String(x).replace('.', ','); }
  function name(p) { return p.type === 'C' ? `C ${p.H}×${p.B}×${p.C}×${fmt(p.t)}` : `U ${p.H}×${p.B}×${fmt(p.t)}`; }

  /* ---------- geometría de línea media ---------- */
  function geom(p) {
    const t = p.t, lip = p.type === 'C' && p.C > 0;
    return { h: p.H - t, b: lip ? p.B - t : p.B - t / 2, c: lip ? p.C - t / 2 : 0, t, lip };
  }
  function nodes(g) {
    const { h, b, c, lip } = g, P = [];
    if (lip) P.push([b, -h / 2 + c]);
    P.push([b, -h / 2], [0, -h / 2], [0, h / 2], [b, h / 2]);
    if (lip) P.push([b, h / 2 - c]);
    return P;
  }
  const len = s => Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]);

  /* propiedades de un conjunto de segmentos rectos (y horizontal, z vertical) */
  function props(segs) {
    let A = 0, Sy = 0, Sz = 0;
    for (const s of segs) { const a = len(s) * s.t; A += a; Sy += a * (s.a[0] + s.b[0]) / 2; Sz += a * (s.a[1] + s.b[1]) / 2; }
    const yc = Sy / A, zc = Sz / A;
    let Iy = 0, Iz = 0, Iyz = 0;
    for (const s of segs) {
      const L = len(s), t = s.t; if (L <= 0) continue;
      const y1 = s.a[0] - yc, y2 = s.b[0] - yc, z1 = s.a[1] - zc, z2 = s.b[1] - zc;
      Iy += L * t * (z1 * z1 + z1 * z2 + z2 * z2) / 3 + t ** 3 * (y2 - y1) ** 2 / (12 * L);
      Iz += L * t * (y1 * y1 + y1 * y2 + y2 * y2) / 3 + t ** 3 * (z2 - z1) ** 2 / (12 * L);
      Iyz += L * t * (2 * y1 * z1 + y1 * z2 + y2 * z1 + 2 * y2 * z2) / 6;
    }
    return { A, yc, zc, Iy, Iz, Iyz };
  }

  /* sección bruta con propiedades sectoriales (centro de esfuerzos cortantes, Iw, It) */
  function gross(p) {
    const g = geom(p), P = nodes(g), t = g.t, segs = [];
    for (let i = 0; i < P.length - 1; i++) segs.push({ a: P[i], b: P[i + 1], t });
    const pr = props(segs);
    const Y = P.map(q => q[0] - pr.yc), Z = P.map(q => q[1] - pr.zc);
    const w = [0];
    for (let i = 0; i < P.length - 1; i++) w.push(w[i] + Y[i] * Z[i + 1] - Z[i] * Y[i + 1]);
    let Iwy = 0, Iwz = 0;
    for (let i = 0; i < segs.length; i++) {
      const k = len(segs[i]) * t / 6;
      Iwy += k * (2 * w[i] * Z[i] + w[i] * Z[i + 1] + w[i + 1] * Z[i] + 2 * w[i + 1] * Z[i + 1]);
      Iwz += k * (2 * w[i] * Y[i] + w[i] * Y[i + 1] + w[i + 1] * Y[i] + 2 * w[i + 1] * Y[i + 1]);
    }
    const D = pr.Iy * pr.Iz - pr.Iyz ** 2;
    const ys = (pr.Iz * Iwy - pr.Iyz * Iwz) / D, zs = (pr.Iyz * Iwy - pr.Iy * Iwz) / D;
    const ws = w.map((v, i) => v - ys * Z[i] + zs * Y[i]);
    let m = 0; for (let i = 0; i < segs.length; i++) m += len(segs[i]) * t * (ws[i] + ws[i + 1]) / 2;
    m /= pr.A;
    let Iw = 0, It = 0;
    for (let i = 0; i < segs.length; i++) {
      const L = len(segs[i]), a = ws[i] - m, b = ws[i + 1] - m;
      Iw += L * t * (a * a + a * b + b * b) / 3; It += L * t ** 3 / 3;
    }
    const zmax = g.h / 2 + t / 2;
    return Object.assign(pr, {
      g, segs, Iw, It, y0: ys, ysc: pr.yc + ys,
      Wy: pr.Iy / zmax, Wz: pr.Iz / Math.max(pr.yc + t / 2, g.b + t / 2 - pr.yc),
      kgm: pr.A * RHO * 1000
    });
  }

  /* ---------- anchos eficaces EN 1993-1-5 §4.4 ---------- */
  const lamP = (bp, t, k, fy) => (bp / t) / (28.4 * Math.sqrt(235 / fy) * Math.sqrt(k));
  function rhoInt(l, psi) { return l <= 0.5 + Math.sqrt(0.085 - 0.055 * psi) ? 1 : Math.min(1, (l - 0.055 * (3 + psi)) / (l * l)); }
  function rhoOut(l) { return l <= 0.748 ? 1 : Math.min(1, (l - 0.188) / (l * l)); }
  function kInt(psi) {
    if (psi >= 1) return 4;
    if (psi > 0) return 8.2 / (1.05 + psi);
    if (psi > -1) return 7.81 - 6.29 * psi + 9.78 * psi * psi;
    return 5.98 * (1 - psi) ** 2;
  }
  function kLip(c, b) { const r = c / b; return r <= 0.35 ? 0.5 : 0.5 + 0.83 * Math.cbrt((r - 0.35) ** 2); }

  /* abolladura distorsional del rigidizador de borde, EN 1993-1-3 §5.5.3.2 */
  function distortional(g, be2, ceff, kf, fy) {
    const { h, b, t } = g;
    const As = t * (be2 + ceff);
    const b1 = (be2 * (b - be2 / 2) + ceff * b) / (be2 + ceff);
    const zs = ceff * ceff / 2 / (be2 + ceff);
    const Is = t * ceff ** 3 / 12 + t * ceff * (ceff / 2 - zs) ** 2 + t * be2 * zs * zs;
    const K = E * t ** 3 / (4 * (1 - NU * NU)) / (b1 * b1 * h + b1 ** 3 + 0.5 * b1 * b1 * h * kf);
    const scr = 2 * Math.sqrt(K * E * Is) / As;
    const ld = Math.sqrt(fy / scr);
    const chi = ld <= 0.65 ? 1 : ld < 1.38 ? 1.47 - 0.723 * ld : 0.66 / ld;
    return { As, b1, Is, K, scr, ld, chi };
  }

  /* ala comprimida + labio, en la cota zf; sgn=+1 ala superior */
  function flangeComp(g, fy, kf, zf, sgn) {
    const { b, c, t, lip } = g, out = { segs: [] };
    if (lip) {
      out.rf = rhoInt(lamP(b, t, 4, fy), 1); const bef = out.rf * b;
      out.rc = rhoOut(lamP(c, t, kLip(c, b), fy)); out.ceff = out.rc * c;
      out.d = distortional(g, bef / 2, out.ceff, kf, fy);
      const tr = t * out.d.chi;
      out.segs.push({ a: [0, zf], b: [bef / 2, zf], t }, { a: [b - bef / 2, zf], b: [b, zf], t: tr }, { a: [b, zf], b: [b, zf - sgn * out.ceff], t: tr });
    } else {
      out.rf = rhoOut(lamP(b, t, 0.43, fy));
      out.segs.push({ a: [0, zf], b: [out.rf * b, zf], t });
    }
    return out;
  }
  function flangeFull(g, zf, sgn) {
    const { b, c, t, lip } = g, s = [{ a: [0, zf], b: [b, zf], t }];
    if (lip) s.push({ a: [b, zf], b: [b, zf - sgn * c], t });
    return s;
  }

  /* sección eficaz a compresión centrada */
  function effComp(p, fy, gr) {
    const g = geom(p), { h, t, b } = g;
    const rw = rhoInt(lamP(h, t, 4, fy), 1), bw = rw * h;
    const top = flangeComp(g, fy, 1, h / 2, 1), bot = flangeComp(g, fy, 1, -h / 2, -1);
    const segs = [...top.segs, ...bot.segs, { a: [0, h / 2], b: [0, h / 2 - bw / 2], t }, { a: [0, -h / 2], b: [0, -h / 2 + bw / 2], t }];
    const pr = props(segs);
    const eN = pr.yc - gr.yc;
    return Object.assign(pr, { segs, rw, fl: top, eN, Wz: pr.Iz / Math.max(pr.yc + t / 2, b + t / 2 - pr.yc) });
  }

  /* sección eficaz a flexión respecto al eje fuerte (ala superior comprimida) */
  function effBend(p, fy) {
    const g = geom(p), { h, t } = g;
    const top = flangeComp(g, fy, 0, h / 2, 1), bot = flangeFull(g, -h / 2, -1);
    let zNA = 0, pr, segs, psi, rho;
    for (let i = 0; i < 12; i++) {
      const bc = h / 2 - zNA; psi = -(h / 2 + zNA) / bc;
      rho = rhoInt(lamP(h, t, kInt(psi), fy), psi);
      const web = rho >= 1 ? [{ a: [0, h / 2], b: [0, -h / 2], t }]
        : [{ a: [0, h / 2], b: [0, h / 2 - 0.4 * rho * bc], t }, { a: [0, zNA + 0.6 * rho * bc], b: [0, -h / 2], t }];
      segs = [...top.segs, ...bot, ...web];
      pr = props(segs);
      if (Math.abs(pr.zc - zNA) < 1e-3) break;
      zNA = pr.zc;
    }
    const W = pr.Iy / Math.max(h / 2 + t / 2 - pr.zc, pr.zc + h / 2 + t / 2);
    return Object.assign(pr, { segs, fl: top, psi, rho, W });
  }

  function shear(p, fy) {
    const g = geom(p), lw = 0.346 * g.h / g.t * Math.sqrt(fy / E);
    const fbv = lw <= 0.83 ? 0.58 * fy : lw < 1.4 ? 0.48 * fy / lw : 0.67 * fy / (lw * lw);
    return { lw, fbv, V: g.h * g.t * fbv };
  }

  const cache = new Map();
  function analyze(p, fy) {
    const key = p.id + '|' + fy;
    if (cache.has(key)) return cache.get(key);
    const gr = gross(p), r = { p, fy, gr, comp: effComp(p, fy, gr), bend: effBend(p, fy), sh: shear(p, fy) };
    cache.set(key, r); return r;
  }

  /* ---------- comprobaciones de barra ---------- */
  function chi(l, a) { if (l <= 0.2) return 1; const f = 0.5 * (1 + a * (l - 0.2) + l * l); return Math.min(1, 1 / (f + Math.sqrt(f * f - l * l))); }

  /* montante: compresión + flexión eje fuerte (viento), EN 1993-1-3 §6.1.9, §6.2.5, ec. 6.36 */
  function stud(o) {
    const S = analyze(o.p, o.fy), gr = S.gr, A = S.comp.A, fy = o.fy;
    const i0sq = (gr.Iy + gr.Iz) / gr.A + gr.y0 ** 2;
    const Ncy = Math.PI ** 2 * E * gr.Iy / o.Ly ** 2;
    const Ncz = Math.PI ** 2 * E * gr.Iz / o.Lz ** 2;
    const NcT = (G * gr.It + Math.PI ** 2 * E * gr.Iw / o.LT ** 2) / i0sq;
    const beta = 1 - gr.y0 ** 2 / i0sq, r = NcT / Ncy;
    const NcTF = Ncy / (2 * beta) * (1 + r - Math.sqrt((1 - r) ** 2 + 4 * (gr.y0 ** 2 / i0sq) * r));
    const modes = [['Flexión eje fuerte', Ncy], ['Flexión eje débil', Ncz], ['Flexo-torsión', NcTF], ['Torsión', NcT]]
      .map(([n, Ncr]) => { const l = Math.sqrt(A * fy / Ncr); return { n, Ncr, l, chi: chi(l, 0.34) }; });
    const gov = modes.reduce((a, b) => b.chi < a.chi ? b : a);
    const NbRd = gov.chi * A * fy / o.gM1, NcRd = A * fy / o.gM0;
    const McRd = S.bend.W * fy / o.gM0, MzRd = S.comp.Wz * fy / o.gM0;
    const dMz = Math.abs(o.N * S.comp.eN);
    const uSec = o.N / NcRd + o.My / McRd + dMz / MzRd;
    const uBuck = (o.N / NbRd) ** 0.8 + (o.My / McRd) ** 0.8;
    return { S, modes, gov, NbRd, NcRd, McRd, MzRd, dMz, uSec, uBuck, u: Math.max(uSec, uBuck) };
  }

  /* abolladura del alma por carga concentrada o reacción, alma única sin rigidizar
     EN 1993-1-3 §6.1.7.2, ec. (6.16a)–(6.16e); φ = 90° (k3 = 1).
     end = true: apoyo a menos de 1,5·hw del extremo libre (apoyo extremo). */
  function crippling(p, fy, ss, rt, gM1, end) {
    const g = geom(p), t = g.t, hw = g.h, ht = hw / t, st = ss / t;
    const k = fy / 228, k1 = 1.33 - 0.33 * k, k2 = Math.min(1, Math.max(0.5, 1.15 - 0.15 * rt)), k3 = 1;
    const k4 = 1.22 - 0.22 * k, k5 = Math.min(1, 1.06 - 0.06 * rt);
    let R, eq;
    if (end) {
      if (g.lip) { R = k1 * k2 * k3 * (9.04 - ht / 60) * (1 + 0.01 * st); eq = '6.16a'; }
      else if (st <= 60) { R = k1 * k2 * k3 * (5.92 - ht / 132) * (1 + 0.01 * st); eq = '6.16b'; }
      else { R = k1 * k2 * k3 * (5.92 - ht / 132) * (0.71 + 0.015 * st); eq = '6.16c'; }
    } else if (st <= 60) { R = k3 * k4 * k5 * (14.7 - ht / 49.5) * (1 + 0.007 * st); eq = '6.16d'; }
    else { R = k3 * k4 * k5 * (14.7 - ht / 49.5) * (0.75 + 0.011 * st); eq = '6.16e'; }
    R = Math.max(0, R) * t * t * fy / gM1;
    return { R, eq, ht, st, k1, k2, k3, k4, k5, valid: ht <= 200 && rt <= 6 };
  }

  /* viga biapoyada con carga uniforme: forjado o dintel (n perfiles iguales) */
  function beam(o) {
    const S = analyze(o.p, o.fy), n = o.n || 1, L = o.L;
    const M = o.qd * L * L / 8, V = o.qd * L / 2;
    const McRd = n * S.bend.W * o.fy / o.gM0;
    let MbRd = McRd, lt = null;
    if (o.Lb > 0 && n === 1) {
      const gr = S.gr, Lb = o.Lb;
      const Mcr = 1.13 * Math.PI ** 2 * E * gr.Iz / Lb ** 2 * Math.sqrt(gr.Iw / gr.Iz + Lb * Lb * G * gr.It / (Math.PI ** 2 * E * gr.Iz));
      const l = Math.sqrt(S.bend.W * o.fy / Mcr), c = chi(l, 0.34);
      lt = { Mcr, l, chi: c }; MbRd = c * S.bend.W * o.fy / o.gM1;
    }
    const VRd = n * S.sh.V / o.gM0;
    let wc = null, uW = 0;
    if (o.ss > 0 && !o.stiff) {
      wc = crippling(o.p, o.fy, o.ss, o.rt || 2, o.gM1, true);
      wc.Rd = n * wc.R; uW = wc.valid ? V / wc.Rd : Infinity;
    }
    const I = n * S.bend.Iy;
    const dTot = 5 * o.qk * L ** 4 / (384 * E * I), dQ = 5 * o.qQk * L ** 4 / (384 * E * I);
    const lim = L / o.lim;
    let f1 = null;
    if (o.qm) { const m = o.qm * 1000 / 9.81; f1 = Math.PI / 2 * Math.sqrt(E * 1e6 * I * 1e-12 / (m * (L / 1000) ** 4)); }
    const uM = M / MbRd, uV = V / VRd, uD = dTot / lim;
    return { S, n, M, V, McRd, MbRd, lt, VRd, wc, I, dTot, dQ, lim, f1, uM, uV, uD, uW, u: Math.max(uM, uV, uD, uW) };
  }

  const api = { E, G, NU, RHO, STEELS, catalog, name, geom, nodes, props, gross, effComp, effBend, shear, analyze, stud, beam, crippling, chi, distortional };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SF = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
