"""Modelo de emparrillado (grillage) del forjado reticular.

Nudos en los cruces de nervios (intereje 0,78 m; los nervios coinciden con los
ejes de soportes). Cada barra representa la franja tributaria de su nervio:
nervio en T (nervio 15 cm + capa de compresión) en zona aligerada y sección
maciza en ábacos y zuncho perimetral.

GDL por nudo: w (flecha), sx = dw/dx, sy = dw/dy.
Barra en X: flexión con (w, sx); torsión con sy. Barra en Y: flexión con (w, sy); torsión con sx.
"""
import itertools
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from . import datos as D

# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------
GX = np.round(np.arange(D.NX * D.N_INT + 1) * D.INTEREJE, 6)   # 0 .. 23.40
GY = np.round(np.arange(D.NY * D.N_INT + 1) * D.INTEREJE, 6)   # 0 .. 15.60
NXN, NYN = len(GX), len(GY)
XMIN, XMAX = -D.VUELO, GX[-1] + D.VUELO
YMIN, YMAX = -D.VUELO, GY[-1] + D.VUELO


def nid(i, j):
    return j * NXN + i


def abacos():
    """Rectángulos macizos de ábaco [x0,x1,y0,y1] por soporte."""
    out = {}
    for j, yc in enumerate(D.YS):
        for i, xc in enumerate(D.XS):
            x0 = XMIN if i == 0 else xc - D.ABACO
            x1 = XMAX if i == D.NX else xc + D.ABACO
            y0 = YMIN if j == 0 else yc - D.ABACO
            y1 = YMAX if j == D.NY else yc + D.ABACO
            out[(i, j)] = (x0, x1, y0, y1)
    return out


ABACOS = abacos()


def zunchos():
    """Rectángulos macizos del zuncho perimetral."""
    z = D.ZUNCHO
    return [(XMIN, XMAX, YMIN, YMIN + z), (XMIN, XMAX, YMAX - z, YMAX),
            (XMIN, XMIN + z, YMIN, YMAX), (XMAX - z, XMAX, YMIN, YMAX)]


ZUNCHOS = zunchos()
MACIZOS = list(ABACOS.values()) + ZUNCHOS


def casetones():
    """Lista de casetones (centro x, centro y) que no caen en macizo."""
    out = []
    for i in range(NXN - 1):
        for j in range(NYN - 1):
            cx = GX[i] + D.INTEREJE / 2
            cy = GY[j] + D.INTEREJE / 2
            if not any(r[0] < cx < r[1] and r[2] < cy < r[3] for r in MACIZOS):
                out.append((cx, cy))
    return out


CASETONES = casetones()


def es_macizo(x, y):
    return any(r[0] <= x <= r[1] and r[2] <= y <= r[3] for r in MACIZOS)


def _intervalos_macizos_transv(dirn, coord_long):
    """Intervalos macizos en dirección transversal para una abscisa longitudinal."""
    out = []
    for r in MACIZOS:
        if dirn == "x":
            if r[0] < coord_long < r[1]:
                out.append((r[2], r[3]))
        else:
            if r[2] < coord_long < r[3]:
                out.append((r[0], r[1]))
    return out


def seccion_barra(dirn, c_long, c_trans):
    """Propiedades de la sección de la franja tributaria de un nervio.

    Devuelve dict con bt (ancho tributario), bw (ancho de alma), I, J, area,
    yg (profundidad del c.d.g. desde cara superior), maciza (bool).
    """
    tmin, tmax = (YMIN, YMAX) if dirn == "x" else (XMIN, XMAX)
    grid_t = GY if dirn == "x" else GX
    k = int(np.argmin(np.abs(grid_t - c_trans)))
    a = tmin if k == 0 else c_trans - D.INTEREJE / 2
    b = tmax if k == len(grid_t) - 1 else c_trans + D.INTEREJE / 2
    bt = b - a
    # alma: unión del nervio propio y de los tramos macizos dentro de la franja
    ints = [(c_trans - D.BN / 2, c_trans + D.BN / 2)]
    for (p, q) in _intervalos_macizos_transv(dirn, c_long):
        p, q = max(p, a), min(q, b)
        if q > p:
            ints.append((p, q))
    ints.sort()
    merged = []
    for p, q in ints:
        p, q = max(p, a), min(q, b)
        if merged and p <= merged[-1][1] + 1e-9:
            merged[-1] = (merged[-1][0], max(merged[-1][1], q))
        else:
            merged.append((p, q))
    bw = sum(q - p for p, q in merged)
    maciza = bw >= bt - 1e-6
    hf, h = D.HC, D.H
    if maciza:
        area = bt * h
        yg = h / 2
        inercia = bt * h ** 3 / 12
        jt = bt * h ** 3 / 6           # placa: rigidez torsional por unidad de ancho h^3/6
    else:
        a1, y1 = bt * hf, hf / 2
        a2, y2 = bw * (h - hf), hf + (h - hf) / 2
        area = a1 + a2
        yg = (a1 * y1 + a2 * y2) / area
        inercia = (bt * hf ** 3 / 12 + a1 * (yg - y1) ** 2 +
                   bw * (h - hf) ** 3 / 12 + a2 * (yg - y2) ** 2)

        def jrect(bb, tt):
            bb, tt = max(bb, tt), min(bb, tt)
            return bb * tt ** 3 / 3 * (1 - 0.63 * tt / bb)
        jt = jrect(bt, hf) + jrect(bw, h)
    return dict(bt=bt, bw=bw, I=inercia, J=jt, area=area, yg=yg, maciza=maciza)


# ---------------------------------------------------------------------------
# Barras
# ---------------------------------------------------------------------------
class Barra:
    __slots__ = ("n1", "n2", "dir", "Lb", "sec", "linea", "x0", "x1", "c")

    def __init__(self, n1, n2, dirn, Lb, sec, linea, x0, x1, c):
        self.n1, self.n2, self.dir, self.Lb, self.sec = n1, n2, dirn, Lb, sec
        self.linea, self.x0, self.x1, self.c = linea, x0, x1, c


def crear_barras():
    barras = []
    for j, y in enumerate(GY):
        for i in range(NXN - 1):
            xm = (GX[i] + GX[i + 1]) / 2
            barras.append(Barra(nid(i, j), nid(i + 1, j), "x", D.INTEREJE,
                                seccion_barra("x", xm, y), j, GX[i], GX[i + 1], y))
    for i, x in enumerate(GX):
        for j in range(NYN - 1):
            ym = (GY[j] + GY[j + 1]) / 2
            barras.append(Barra(nid(i, j), nid(i, j + 1), "y", D.INTEREJE,
                                seccion_barra("y", ym, x), i, GY[j], GY[j + 1], x))
    return barras


BARRAS = crear_barras()


def nudos_soporte():
    out = {}
    for j, yc in enumerate(D.YS):
        for i, xc in enumerate(D.XS):
            ii = int(round(xc / D.INTEREJE)); jj = int(round(yc / D.INTEREJE))
            out[(i, j)] = nid(ii, jj)
    return out


SOPORTES = nudos_soporte()


# ---------------------------------------------------------------------------
# Rigidez
# ---------------------------------------------------------------------------
def k_barra(EI, GJ, Lb):
    """Rigidez local [w1, s1, t1, w2, s2, t2] (s: giro de flexión dw/dl, t: torsión)."""
    k = np.zeros((6, 6))
    c = EI / Lb ** 3
    kb = c * np.array([[12, 6 * Lb, -12, 6 * Lb],
                       [6 * Lb, 4 * Lb ** 2, -6 * Lb, 2 * Lb ** 2],
                       [-12, -6 * Lb, 12, -6 * Lb],
                       [6 * Lb, 2 * Lb ** 2, -6 * Lb, 4 * Lb ** 2]])
    idx = [0, 1, 3, 4]
    for a in range(4):
        for b in range(4):
            k[idx[a], idx[b]] = kb[a, b]
    kt = GJ / Lb
    k[2, 2] += kt; k[5, 5] += kt; k[2, 5] -= kt; k[5, 2] -= kt
    return k


def dofs_barra(b):
    # global: 0 w, 1 sx, 2 sy
    if b.dir == "x":
        loc = [0, 1, 2]           # w, flex (sx), torsión (sy)
    else:
        loc = [0, 2, 1]           # w, flex (sy), torsión (sx)
    return [3 * b.n1 + loc[0], 3 * b.n1 + loc[1], 3 * b.n1 + loc[2],
            3 * b.n2 + loc[0], 3 * b.n2 + loc[1], 3 * b.n2 + loc[2]]


class Modelo:
    def __init__(self, f_torsion=1.0, EI_barras=None, E=None):
        self.E = E if E else D.ECM * 1e3          # kN/m2
        self.G = self.E / (2 * (1 + D.NU))
        self.EI = (np.array([self.E * b.sec["I"] for b in BARRAS])
                   if EI_barras is None else np.asarray(EI_barras))
        # factor de rigidez a torsión: escalar o uno por barra
        self.ft = np.broadcast_to(np.asarray(f_torsion, dtype=float), (len(BARRAS),)).copy()
        n = 3 * NXN * NYN
        rows, cols, vals = [], [], []
        for b, EI, ft in zip(BARRAS, self.EI, self.ft):
            kl = k_barra(EI, ft * self.G * b.sec["J"], b.Lb)
            dd = dofs_barra(b)
            for a in range(6):
                for c in range(6):
                    rows.append(dd[a]); cols.append(dd[c]); vals.append(kl[a, c])
        # resortes de giro de los soportes (pilar superior + inferior, empotrados en extremo)
        self.krot = {}
        for (i, j), nd in SOPORTES.items():
            bc = D.ancho_soporte(i, j)
            kr = 2 * 4 * self.E * bc ** 4 / 12 / D.H_PLANTA
            self.krot[(i, j)] = kr
            for g in (1, 2):
                rows.append(3 * nd + g); cols.append(3 * nd + g); vals.append(kr)
        K = coo_matrix((vals, (rows, cols)), shape=(n, n)).tocsr()
        self.K_full = K
        fijos = set(3 * nd for nd in SOPORTES.values())
        import os
        if os.environ.get("MUROS") == "1":
            for jj in range(NYN):
                for ii in range(NXN):
                    if ii in (0, NXN - 1) or jj in (0, NYN - 1):
                        fijos.add(3 * nid(ii, jj))
        fijos = sorted(fijos)
        self.libres = np.setdiff1d(np.arange(n), fijos)
        self.Kff = K[self.libres][:, self.libres].tocsc()
        self.n = n

    def resolver(self, F):
        """F: vector de cargas nodales (kN, en GDL w). Devuelve desplazamientos."""
        u = np.zeros(self.n)
        u[self.libres] = spsolve(self.Kff, F[self.libres])
        return u

    def esfuerzos(self, u):
        """Por barra: [V1, M1, T1, V2, M2, T2] en ejes locales (kN, kNm).

        Convención de salida: M_i positivo = tracción inferior (momento positivo de vano),
        V = cortante. Se devuelven momentos en extremos y cortante.
        """
        out = np.zeros((len(BARRAS), 4))
        for k, (b, EI, ft) in enumerate(zip(BARRAS, self.EI, self.ft)):
            dd = dofs_barra(b)
            ue = u[dd]
            kl = k_barra(EI, ft * self.G * b.sec["J"], b.Lb)
            f = kl @ ue
            # f = [F1, Mb1, T1, F2, Mb2, T2]: acciones de los nudos sobre la barra
            # (w positiva hacia abajo, s = dw/dl). Con este convenio el flector con
            # tracción inferior vale +Mb1 en el extremo 1 y -Mb2 en el extremo 2
            # (comprobado: momentos negativos sobre soportes, positivos en vano).
            out[k] = [f[1], -f[4], f[0], f[2]]
        return out  # M1, M2 (positivo = tracción inferior), V1 (cortante en extremo 1), torsión

    def reacciones(self, u, F):
        R = self.K_full @ u - F
        return R


# ---------------------------------------------------------------------------
# Cargas
# ---------------------------------------------------------------------------
def area_trib(i, j):
    x0 = XMIN if i == 0 else GX[i] - D.INTEREJE / 2
    x1 = XMAX if i == NXN - 1 else GX[i] + D.INTEREJE / 2
    y0 = YMIN if j == 0 else GY[j] - D.INTEREJE / 2
    y1 = YMAX if j == NYN - 1 else GY[j] + D.INTEREJE / 2
    return x0, x1, y0, y1


def carga_peso_propio():
    """Vector de cargas por peso propio (kN) en GDL w (w positiva hacia abajo)."""
    n = 3 * NXN * NYN
    F = np.zeros(n)
    vcas = D.CAS * D.CAS * D.HCAS
    for j in range(NYN):
        for i in range(NXN):
            x0, x1, y0, y1 = area_trib(i, j)
            F[3 * nid(i, j)] += (x1 - x0) * (y1 - y0) * D.H * D.GAMMA_HA
    for (cx, cy) in CASETONES:
        i = int(round((cx - D.INTEREJE / 2) / D.INTEREJE))
        j = int(round((cy - D.INTEREJE / 2) / D.INTEREJE))
        for (a, b) in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)):
            F[3 * nid(a, b)] -= vcas * D.GAMMA_HA / 4
    return F


def recinto_vano(bx, by):
    x0 = XMIN if bx == 0 else D.XS[bx]
    x1 = XMAX if bx == D.NX - 1 else D.XS[bx + 1]
    y0 = YMIN if by == 0 else D.YS[by]
    y1 = YMAX if by == D.NY - 1 else D.YS[by + 1]
    return x0, x1, y0, y1


def carga_superficial(q, recinto=None):
    n = 3 * NXN * NYN
    F = np.zeros(n)
    for j in range(NYN):
        for i in range(NXN):
            x0, x1, y0, y1 = area_trib(i, j)
            if recinto:
                x0, x1 = max(x0, recinto[0]), min(x1, recinto[1])
                y0, y1 = max(y0, recinto[2]), min(y1, recinto[3])
                if x1 <= x0 or y1 <= y0:
                    continue
            F[3 * nid(i, j)] += q * (x1 - x0) * (y1 - y0)
    return F


VANOS = [(bx, by) for by in range(D.NY) for bx in range(D.NX)]
PATRONES = list(itertools.product([0, 1], repeat=len(VANOS)))   # 64 alternancias de sobrecarga


def casos_basicos(modelo):
    """Resuelve G1, G2 y Q por vano. Devuelve dict caso -> (u, esfuerzos, reacciones)."""
    casos = {"G1": carga_peso_propio(), "G2": carga_superficial(D.G2)}
    for v in VANOS:
        casos[f"Q{v[0]}{v[1]}"] = carga_superficial(D.Q, recinto_vano(*v))
    res = {}
    for k, F in casos.items():
        u = modelo.resolver(F)
        res[k] = dict(F=F, u=u, esf=modelo.esfuerzos(u), R=modelo.reacciones(u, F))
    return res
