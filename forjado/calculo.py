"""Cálculo completo: análisis, envolventes, dimensionado y comprobaciones ELS."""
import json
import math
import numpy as np

from . import datos as D
from . import emparrillado as E
from . import dimensionado as DM

GAMMA = {"G": D.GG, "Q": D.GQ}
QCASES = [f"Q{bx}{by}" for (bx, by) in E.VANOS]


# ---------------------------------------------------------------------------
# Utilidades de envolvente
# ---------------------------------------------------------------------------
def envolvente(vals, gG=D.GG, gQ=D.GQ, psi=1.0):
    """vals: dict caso->array. Devuelve (max, min) con G siempre y Q alternada."""
    g = gG * (vals["G1"] + vals["G2"])
    qs = np.array([vals[q] for q in QCASES]) * gQ * psi
    return g + np.clip(qs, 0, None).sum(0), g + np.clip(qs, None, 0).sum(0)


def barras_linea(dirn, linea):
    idx = [k for k, b in enumerate(E.BARRAS) if b.dir == dirn and b.linea == linea]
    return sorted(idx, key=lambda k: E.BARRAS[k].x0)


def ejes(dirn):
    return D.XS if dirn == "x" else D.YS


def coord_lineas(dirn):
    return E.GY if dirn == "x" else E.GX


def soporte_en(dirn, linea, s_eje):
    """Si la línea pasa por un soporte en la abscisa s_eje, devuelve (i,j)."""
    c = coord_lineas(dirn)[linea]
    otros = D.YS if dirn == "x" else D.XS
    for k, o in enumerate(otros):
        if abs(o - c) < 1e-6:
            ia = int(np.argmin(np.abs(ejes(dirn) - s_eje)))
            return (ia, k) if dirn == "x" else (k, ia)
    return None


# ---------------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------------
def analizar():
    m = E.Modelo(f_torsion=D.FACTOR_TORSION_ELU)
    res = E.casos_basicos(m)
    return m, res


def diagramas(res):
    """Para cada dirección y línea: abscisas y momentos por caso en extremos de barra."""
    out = {}
    for dirn in ("x", "y"):
        for ln in range(len(coord_lineas(dirn))):
            idx = barras_linea(dirn, ln)
            s, Mc, Vc = [], {k: [] for k in res}, {k: [] for k in res}
            for k in idx:
                b = E.BARRAS[k]
                s += [b.x0, b.x1]
                for c in res:
                    e = res[c]["esf"][k]
                    Mc[c] += [e[0], e[1]]
                    Vc[c] += [e[2], e[2]]
            out[(dirn, ln)] = dict(s=np.array(s), M={c: np.array(v) for c, v in Mc.items()},
                                   V={c: np.array(v) for c, v in Vc.items()}, idx=idx)
    return out


def m_en(diag, caso, s0):
    """Momento interpolado (caso) en la abscisa s0 dentro de la barra que la contiene."""
    s = diag["s"]
    M = diag["M"][caso]
    for a in range(0, len(s), 2):
        if s[a] - 1e-9 <= s0 <= s[a + 1] + 1e-9:
            t = (s0 - s[a]) / (s[a + 1] - s[a])
            return M[a] + t * (M[a + 1] - M[a])
    raise ValueError(s0)


# ---------------------------------------------------------------------------
# Dimensionado a flexión por líneas de nervio
# ---------------------------------------------------------------------------
def muestreo(diag, paso=0.05):
    s0, s1 = diag["s"][0], diag["s"][-1]
    ss = np.round(np.arange(s0, s1 + 1e-9, paso), 6)
    vals = {c: np.array([m_en(diag, c, x) for x in ss]) for c in diag["M"]}
    return ss, vals


def longitud_negativo(ss, Mmin, xc, lado, Mrd_full, d, lb, cara, luz, Mrd_cont=0.0):
    """Extremo de la barra superior de apoyo, medido desde el eje (Anejo 19, 9.2.1.3).

    La capacidad de la barra crece linealmente a lo largo de lbd desde su extremo y,
    sumada a la de la armadura superior corrida del vano (Mrd_cont), debe cubrir la
    envolvente de negativos desplazada a_l = d. Longitud mínima: cara + 0,2 L.
    """
    al = d
    sel = (ss >= xc) if lado > 0 else (ss <= xc)
    xs = ss[sel]; ms = Mmin[sel]
    if lado < 0:
        xs, ms = xs[::-1], ms[::-1]
    dist = np.abs(xs - xc)
    keep = dist <= luz + 1e-9
    dist, ms = dist[keep], ms[keep]
    neg = np.where(ms < 0, -ms, 0.0)
    # dentro del soporte se toma el valor en la cara
    k_cara = int(np.argmax(dist >= cara - 1e-9))
    neg[:k_cara] = neg[k_cara]
    shifted = np.array([neg[(dist >= di - al - 1e-9) & (dist <= di + 1e-9)].max() for di in dist])
    # zona dependiente de este apoyo: hasta que la envolvente desplazada cae por debajo
    # de la capacidad de la armadura corrida
    fin = len(dist)
    for k in range(len(dist)):
        if dist[k] > cara and shifted[k] <= Mrd_cont + 1e-6:
            fin = k
            break
    dem = shifted.copy()
    dem[fin:] = 0.0
    e_min = cara + 0.2 * luz
    for e in np.arange(max(cara, 0.30), dist[-1] + 1e-9, 0.05):
        cap = Mrd_full * np.clip((e - dist) / lb, 0, 1) + Mrd_cont
        m = dist <= e
        if np.all(cap[m] >= dem[m] - 1e-6) and np.all(dem[~m] <= Mrd_cont + 1e-6):
            return float(max(e, e_min))
    return float(dist[-1])


def dimensionar_lineas(diags):
    lineas = {}
    for (dirn, ln), dg in diags.items():
        c_tr = coord_lineas(dirn)[ln]
        ss, vals = muestreo(dg)
        Mmax, Mmin = envolvente(vals)
        dinf, dsup = D.D_INF[dirn], D.D_SUP[dirn]
        # ancho tributario y tipo
        sec_mid = E.seccion_barra(dirn, D.L / 2, c_tr)
        bt = sec_mid["bt"]
        bw_mid = sec_mid["bw"]
        es_zuncho = ln in (0, len(coord_lineas(dirn)) - 1)
        en_abaco = any(abs(c_tr - o) <= D.ABACO for o in (D.YS if dirn == "x" else D.XS))
        tramos = []
        for b in range(D.NX if dirn == "x" else D.NY):
            a0, a1 = ejes(dirn)[b], ejes(dirn)[b + 1]
            sel = (ss >= a0) & (ss <= a1)
            Mp = float(Mmax[sel].max())
            i_mp = np.argmax(np.where(sel, Mmax, -1e9))
            As, x, duct, _ = DM.as_flexion(Mp, bt, dinf, hf=D.HC, bw=bw_mid)
            As = max(As, DM.as_min(bw_mid, dinf))
            if es_zuncho:
                par = DM.elegir_nervio(As / 2)     # zuncho: 2 parejas (4 barras)
                As_prov = 2 * DM.area_nervio(par)
            else:
                par = DM.elegir_nervio(As)
                As_prov = DM.area_nervio(par)
            # negativos en la zona central del vano (alternancia de sobrecargas)
            cen = (ss >= a0 + 0.3 * D.L) & (ss <= a1 - 0.3 * D.L)
            Mc = float(Mmin[cen].min())
            cont = None
            if Mc < 0:
                Asc_req = max(DM.as_flexion(Mc, bw_mid, dsup)[0], DM.as_min(bw_mid, dsup))
                cont = DM.elegir_superior(Asc_req, nmax=4, diam=(12, 16, 20))
            Mrd_c = DM.mrd(cont[0] * DM.AREA[cont[1]], bw_mid, dsup) if cont else 0.0
            tramos.append(dict(vano=b, Mmax=Mp, s_Mmax=float(ss[i_mp]), As_req=As, barras=par,
                               As_prov=As_prov, x=x, ductil=duct, M_central_neg=Mc,
                               sup_corrida=cont, Mrd_corrida=Mrd_c))
        apoyos = []
        for a, xc in enumerate(ejes(dirn)):
            sop = soporte_en(dirn, ln, xc)
            cara = D.ancho_soporte(*sop) / 2 if sop else 0.0
            near = np.abs(ss - xc) <= D.L / 2
            sel = near & (np.abs(ss - xc) >= cara - 1e-9)
            Mn = float(Mmin[sel].min())
            if Mn >= 0:
                apoyos.append(None)
                continue
            # sección en la que se produce el máximo negativo
            i_mn = int(np.argmin(np.where(sel, Mmin, 1e9)))
            sec = E.seccion_barra(dirn, ss[i_mn] + (1e-3 if ss[i_mn] < xc else -1e-3), c_tr)
            bcomp = sec["bw"] if not sec["maciza"] else sec["bt"]
            As, x, duct, Asc = DM.as_flexion(Mn, bcomp, dsup)
            As = max(As, DM.as_min(bw_mid, dsup))
            extremo = a in (0, len(ejes(dirn)) - 1)
            if extremo and sop is None:
                # borde sin soporte: al menos el 25 % de la armadura del vano contiguo (9.3.1.2)
                tr = tramos[0] if a == 0 else tramos[-1]
                As = max(As, 0.25 * tr["As_prov"])
            # banda de punzonamiento (c/2 + 3d a cada lado del soporte): cuantía mínima
            otros = D.YS if dirn == "x" else D.XS
            for k_o, o in enumerate(otros):
                ij = (a, k_o) if dirn == "x" else (k_o, a)
                cb = D.ancho_soporte(*ij)
                if abs(c_tr - o) <= cb / 2 + 3 * dsup:
                    As = max(As, D.RHO_PUNZ * bt * dsup * 1e6)
            nmax = 8 if (en_abaco or es_zuncho) else 4
            sel_b = DM.elegir_superior(As, nmax=nmax)
            n, f = sel_b
            Asp = n * DM.AREA[f]
            # comprobación de la sección en el borde del ábaco (compresión en el nervio)
            lb = DM.lbd(f, buena_adherencia=False)
            Mrd_full = DM.mrd(Asp, bcomp, dsup)
            na = len(ejes(dirn))
            izq = longitud_negativo(ss, Mmin, xc, -1, Mrd_full, dsup, lb, cara, D.L,
                                    tramos[a - 1]["Mrd_corrida"]) if a > 0 else None
            der = longitud_negativo(ss, Mmin, xc, +1, Mrd_full, dsup, lb, cara, D.L,
                                    tramos[a]["Mrd_corrida"]) if a < na - 1 else None
            apoyos.append(dict(apoyo=a, xc=float(xc), soporte=sop, Mmin=Mn, s_Mmin=float(ss[i_mn]),
                               As_req=As, n=n, phi=f, As_prov=Asp, x=x, ductil=duct, Asc=Asc,
                               maciza=bool(sec["maciza"]),
                               lb=lb, izq=izq, der=der))
        lineas[(dirn, ln)] = dict(dir=dirn, linea=ln, c=float(c_tr), bt=bt, bw=bw_mid,
                                  zuncho=es_zuncho, abaco=en_abaco, tramos=tramos, apoyos=apoyos,
                                  ss=ss, Mmax=Mmax, Mmin=Mmin)
    return lineas


def redondear_longitudes(lineas, paso=0.05):
    for L_ in lineas.values():
        for ap in L_["apoyos"]:
            if ap is None:
                continue
            for k in ("izq", "der"):
                if ap[k] is not None:
                    ap[k] = math.ceil(ap[k] / paso - 1e-9) * paso


# ---------------------------------------------------------------------------
# Cortante en nervios
# ---------------------------------------------------------------------------
def cortante(res, lineas):
    filas = []
    for (dirn, ln), L_ in lineas.items():
        idx = barras_linea(dirn, ln)
        d = D.D_SUP[dirn]
        for k in idx:
            b = E.BARRAS[k]
            if b.sec["maciza"]:
                continue
            vals = {c: np.array([res[c]["esf"][k][2]]) for c in res}
            vmax, vmin = envolvente(vals)
            V = float(max(abs(vmax[0]), abs(vmin[0])))
            # armadura longitudinal traccionada: superior si la barra está en zona de negativos
            xm = (b.x0 + b.x1) / 2
            As_t = None
            for ap in L_["apoyos"]:
                if ap is None:
                    continue
                lo = ap["xc"] - (ap["izq"] or 0)
                hi = ap["xc"] + (ap["der"] or 0)
                if lo <= xm <= hi:
                    As_t = ap["As_prov"]
            if As_t is None:
                tr = L_["tramos"][min(int(xm // D.L), len(L_["tramos"]) - 1)]
                As_t = tr["As_prov"]
            bw = b.sec["bw"]
            vrdc = DM.vrd_c(bw, d, As_t)
            nec = V > vrdc
            filas.append(dict(dir=dirn, linea=ln, x0=b.x0, x1=b.x1, VEd=V, VRdc=vrdc, bw=bw,
                              necesita=nec, Asw_s=DM.asw_s(V, d) if nec else 0.0,
                              VRdmax=DM.vrd_max(bw, d)))
    return filas


def zonas_estribos(filas, phi=8, ramas=2):
    """Agrupa barras con necesidad de cercos en zonas contiguas por línea."""
    zonas = []
    by = {}
    for f in filas:
        by.setdefault((f["dir"], f["linea"]), []).append(f)
    A = ramas * DM.AREA[phi]
    for key, fs in by.items():
        fs.sort(key=lambda f: f["x0"])
        cur = None
        for f in fs:
            if f["necesita"]:
                bw = f["bw"]
                req = max(f["Asw_s"], DM.asw_s_min(bw))
                s = min(A / req, 0.75 * D.D_SUP[key[0]], 0.30)
                s = math.floor(s / 0.05) * 0.05
                if cur and abs(cur["x1"] - f["x0"]) < 1e-6:
                    cur["x1"] = f["x1"]; cur["s"] = min(cur["s"], s); cur["VEd"] = max(cur["VEd"], f["VEd"])
                else:
                    cur = dict(dir=key[0], linea=key[1], x0=f["x0"], x1=f["x1"], s=s, VEd=f["VEd"], phi=phi)
                    zonas.append(cur)
            else:
                cur = None
    return zonas


# ---------------------------------------------------------------------------
# Punzonamiento
# ---------------------------------------------------------------------------
def reacciones(res, modelo):
    out = {}
    for (i, j), nd in E.SOPORTES.items():
        kr = modelo.krot[(i, j)]
        vals = {c: np.array([-res[c]["R"][3 * nd], kr * res[c]["u"][3 * nd + 1] / 2,
                             kr * res[c]["u"][3 * nd + 2] / 2]) for c in res}
        vmax, vmin = envolvente(vals)
        gk = vals["G1"] + vals["G2"]
        qk = sum(vals[q] for q in QCASES)
        out[(i, j)] = dict(N_ELU=float(vmax[0]), Gk=float(gk[0]), Qk=float(qk[0]),
                           # momento transmitido a CADA tramo de pilar (superior e inferior)
                           M_dirX=float(max(abs(vmax[1]), abs(vmin[1]))),   # flexión en el plano XZ
                           M_dirY=float(max(abs(vmax[2]), abs(vmin[2]))))   # flexión en el plano YZ
    return out


def rho_punz(lineas, i, j):
    c = D.ancho_soporte(i, j)
    d = (D.D_SUP["x"] + D.D_SUP["y"]) / 2
    rho = []
    for dirn, xc, yc in (("x", D.XS[i], D.YS[j]), ("y", D.YS[j], D.XS[i])):
        band = c / 2 + 3 * d
        As, W = 0.0, 0.0
        for (dd, ln), L_ in lineas.items():
            if dd != dirn or abs(L_["c"] - yc) > band:
                continue
            ap = next(a for a in L_["apoyos"] if a and abs(a["xc"] - xc) < 1e-6) if any(
                a and abs(a["xc"] - xc) < 1e-6 for a in L_["apoyos"]) else None
            if ap:
                As += ap["As_prov"]
            W += L_["bt"]
        rho.append(As * 1e-6 / (W * D.D_SUP[dirn]))
    return math.sqrt(rho[0] * rho[1])


def punzonamiento(reac, lineas):
    out = {}
    d = (D.D_SUP["x"] + D.D_SUP["y"]) / 2
    for (i, j), r in reac.items():
        tipo = D.tipo_soporte(i, j)
        c = D.ancho_soporte(i, j)
        out[(i, j)] = DM.punzonamiento(tipo, c, r["N_ELU"], d, rho_punz(lineas, i, j))
    return out


# ---------------------------------------------------------------------------
# Flechas (Anejo 19, 7.4.3: interpolación entre estados I y II)
# ---------------------------------------------------------------------------
def EI_fisurado(b, h, d, As, bw=None, hf=None, n=None):
    """Inercia fisurada (m4) de sección rectangular o en T (compresión en ala)."""
    n = n or D.ES / D.ECM
    As = As * 1e-6
    # eje neutro rectangular
    x = n * As / b * (-1 + math.sqrt(1 + 2 * b * d / (n * As)))
    if bw is not None and hf is not None and x > hf:
        # T: resolver bw x^2/2 + (b-bw) hf (x - hf/2) = n As (d - x)
        A_ = bw / 2
        B_ = (b - bw) * hf + n * As
        C_ = -((b - bw) * hf ** 2 / 2 + n * As * d)
        x = (-B_ + math.sqrt(B_ ** 2 - 4 * A_ * C_)) / (2 * A_)
        I = bw * x ** 3 / 3 + (b - bw) * (hf ** 3 / 12 + hf * (x - hf / 2) ** 2) + n * As * (d - x) ** 2
    else:
        I = b * x ** 3 / 3 + n * As * (d - x) ** 2
    return I


def rigideces_fisuradas(res, lineas, comb_M, beta_z, E_mod):
    """EI efectivo por barra para la combinación de servicio dada (dict barra->M)."""
    EIs = []
    n = D.ES / E_mod
    for k, b in enumerate(E.BARRAS):
        sec = b.sec
        M = comb_M[k]
        L_ = lineas[(b.dir, b.linea)]
        dinf, dsup = D.D_INF[b.dir], D.D_SUP[b.dir]
        I1 = sec["I"]
        if M >= 0:   # tracción inferior
            Mcr = D.FCTM * 1e3 * I1 / (D.H - sec["yg"])
            xm = (b.x0 + b.x1) / 2
            tr = L_["tramos"][min(int(xm // D.L), len(L_["tramos"]) - 1)]
            As = tr["As_prov"]
            I2 = EI_fisurado(sec["bt"], D.H, dinf, As,
                             bw=None if sec["maciza"] else sec["bw"], hf=None if sec["maciza"] else D.HC, n=n)
        else:
            Mcr = D.FCTM * 1e3 * I1 / sec["yg"]
            xm = (b.x0 + b.x1) / 2
            As = 0.0
            for ap in L_["apoyos"]:
                if ap is None:
                    continue
                lo = ap["xc"] - (ap["izq"] or 0); hi = ap["xc"] + (ap["der"] or 0)
                if lo <= xm <= hi:
                    As = ap["As_prov"]
            As = max(As, 1.88 * 100 * sec["bt"])   # malla de reparto como mínimo
            bc = sec["bt"] if sec["maciza"] else sec["bw"]
            I2 = EI_fisurado(bc, D.H, dsup, As, n=n)
        Ma = abs(M)
        zeta = 0.0 if Ma <= Mcr else 1 - beta_z * (Mcr / Ma) ** 2
        EIeff = E_mod * 1e3 / (zeta / I2 + (1 - zeta) / I1)
        EIs.append(EIeff)
    return np.array(EIs)


def m_barras(res, factores, patron_q=None):
    """Momento máximo en valor absoluto por barra (con signo) para una combinación."""
    tot = np.zeros((len(E.BARRAS), 2))
    for c, f in factores.items():
        tot += f * res[c]["esf"][:, :2]
    i = np.argmax(np.abs(tot), axis=1)
    return tot[np.arange(len(tot)), i]


def flechas(res, lineas, phi_creep=2.5):
    Ecm = D.ECM
    Eeff = Ecm / (1 + phi_creep)
    # momentos de servicio
    fac_car = {"G1": 1, "G2": 1, **{q: 1 for q in QCASES}}
    fac_qp = {"G1": 1, "G2": 1, **{q: D.PSI2 for q in QCASES}}
    M_car = m_barras(res, fac_car)
    M_qp = m_barras(res, fac_qp)
    M_g1 = m_barras(res, {"G1": 1})
    EI_inst = rigideces_fisuradas(res, lineas, M_car, 1.0, Ecm)
    EI_lp = rigideces_fisuradas(res, lineas, M_qp, 0.5, Eeff)
    EI_g1 = rigideces_fisuradas(res, lineas, M_g1, 1.0, Ecm)
    I_b = np.array([b.sec["I"] for b in E.BARRAS])
    # la rigidez a torsión se reduce en la misma proporción que la de flexión (fisuración)
    ft = lambda EI, Em: np.clip(EI / (Em * 1e3 * I_b), 0.0, 1.0)
    m_inst = E.Modelo(f_torsion=ft(EI_inst, Ecm), EI_barras=EI_inst, E=Ecm * 1e3)
    m_lp = E.Modelo(f_torsion=ft(EI_lp, Eeff), EI_barras=EI_lp, E=Eeff * 1e3)
    m_g1 = E.Modelo(f_torsion=ft(EI_g1, Ecm), EI_barras=EI_g1, E=Ecm * 1e3)
    m_bruta = E.Modelo(f_torsion=1.0)
    w = {}
    for nombre, mod in (("inst", m_inst), ("lp", m_lp), ("g1", m_g1), ("bruta", m_bruta)):
        w[nombre] = {c: mod.resolver(res[c]["F"])[0::3] for c in res}

    def wnode(x, y):
        return E.nid(int(round(x / D.INTEREJE)), int(round(y / D.INTEREJE)))

    puntos = []
    for (bx, by) in E.VANOS:
        xc = D.XS[bx] + D.L / 2; yc = D.YS[by] + D.L / 2
        puntos.append(("centro", f"V{bx + 1}{by + 1}", xc, yc, D.L * math.sqrt(2)))
    for j, y in enumerate(D.YS):
        for bx in range(D.NX):
            puntos.append(("eje X", f"y={y:.2f}", D.XS[bx] + D.L / 2, y, D.L))
    for i, x in enumerate(D.XS):
        for by in range(D.NY):
            puntos.append(("eje Y", f"x={x:.2f}", x, D.YS[by] + D.L / 2, D.L))

    filas = []
    for tipo, nom, x, y, Lref in puntos:
        nd = wnode(x, y)

        def fval(model, casos):
            return sum(w[model][c][nd] * f for c, f in casos.items())
        # sobrecarga: alternancia más desfavorable para el punto
        q_pos = sum(max(w["inst"][q][nd], 0) for q in QCASES)
        q_pos_lp = sum(max(w["lp"][q][nd], 0) for q in QCASES)
        f_g1 = w["g1"]["G1"][nd]             # fisuración debida sólo al peso propio
        f_lp = w["lp"]["G1"][nd] + w["lp"]["G2"][nd] + D.PSI2 * q_pos_lp
        f_tot = f_lp + (1 - D.PSI2) * q_pos            # total con sobrecarga característica
        f_act = f_tot - f_g1                           # tras ejecutar la tabiquería
        filas.append(dict(tipo=tipo, nombre=nom, x=x, y=y, Lref=Lref,
                          f_g1=f_g1 * 1e3, f_inst_q=q_pos * 1e3, f_lp_qp=f_lp * 1e3,
                          f_tot=f_tot * 1e3, f_act=f_act * 1e3,
                          f_bruta=(w["bruta"]["G1"][nd] + w["bruta"]["G2"][nd] +
                                   sum(max(w["bruta"][q][nd], 0) for q in QCASES)) * 1e3))
    qall_lp = sum(w["lp"][q] for q in QCASES)
    qall_in = sum(w["inst"][q] for q in QCASES)
    campo_tot = (w["lp"]["G1"] + w["lp"]["G2"] + D.PSI2 * qall_lp + (1 - D.PSI2) * qall_in) * 1e3
    campo_act = campo_tot - w["g1"]["G1"] * 1e3
    return filas, dict(phi=phi_creep, Eeff=Eeff, campo_tot=campo_tot, campo_act=campo_act)


# ---------------------------------------------------------------------------
# Fisuración (tensión en servicio, cuasipermanente)
# ---------------------------------------------------------------------------
MALLA_AS_M = 2 * 0 + 1000 / 150 * math.pi * 6 ** 2 / 4      # mm2/m (ME 15x15 Ø6)


def wk_seccion(M, As, phi, d, b_comp, b_tr, c, n_sep_ok=True, rect_T=None):
    """Abertura de fisura (mm) por cálculo directo (Anejo 19, 7.3.4)."""
    Ecm = D.ECM
    ae = D.ES / Ecm
    Asm = As * 1e-6
    # eje neutro fisurado
    if rect_T:
        bt, bw, hf = rect_T
        x = n_x = None
        I = EI_fisurado(bt, D.H, d, As, bw=bw, hf=hf, n=ae)
        # x por equilibrio (misma rutina)
        x = ae * Asm / bt * (-1 + math.sqrt(1 + 2 * bt * d / (ae * Asm)))
        if x > hf:
            A_ = bw / 2; B_ = (bt - bw) * hf + ae * Asm; C_ = -((bt - bw) * hf ** 2 / 2 + ae * Asm * d)
            x = (-B_ + math.sqrt(B_ ** 2 - 4 * A_ * C_)) / (2 * A_)
    else:
        x = ae * Asm / b_comp * (-1 + math.sqrt(1 + 2 * b_comp * d / (ae * Asm)))
    z = d - x / 3
    sig = M * 1e-3 / (Asm * z)                       # MPa
    hcef = min(2.5 * (D.H - d), (D.H - x) / 3, D.H / 2)
    rho = Asm / (b_tr * hcef)
    kt = 0.4
    eps = max((sig - kt * D.FCTM / rho * (1 + ae * rho)) / D.ES, 0.6 * sig / D.ES)
    if n_sep_ok:
        sr = 3.4 * c + 0.425 * 0.8 * 0.5 * phi / 1000 / rho
    else:
        sr = 1.3 * (D.H - x)
    return dict(sigma=sig, x=x, rho=rho, sr=sr, wk=sr * eps * 1000)


def fisuracion(lineas):
    """Fisuración: cálculo directo de wk en combinación cuasipermanente (Anejo 19, 7.3.4).

    Límite wk ≤ 0,4 mm (XC1, tabla 7.1N). En zonas de momento negativo se considera
    también el mallazo de reparto de la capa de compresión.
    """
    out = []
    g1 = 6.13   # peso propio medio (kN/m2), ver mediciones
    ratio = (D.G2 + g1 + D.PSI2 * D.Q) / (D.GG * (D.G2 + g1) + D.GQ * D.Q)
    for key, L_ in lineas.items():
        dirn = key[0]
        bw = L_["bw"]
        for tr in L_["tramos"]:
            M = tr["Mmax"] * ratio
            d = D.D_INF[dirn]
            phi = max(tr["barras"])
            r = wk_seccion(M, tr["As_prov"], phi, d, None, bw, c=D.REC + 0.008,
                           rect_T=(L_["bt"], bw, D.HC))
            out.append(dict(dir=dirn, linea=L_["linea"], zona=f"vano {tr['vano'] + 1}", M=M,
                            phi=phi, As=tr["As_prov"], **r, cumple=r["wk"] <= 0.4))
        for ap in L_["apoyos"]:
            if ap is None:
                continue
            M = abs(ap["Mmin"]) * ratio
            d = D.D_SUP[dirn]
            As = ap["As_prov"] + MALLA_AS_M * L_["bt"]
            phi = ap["phi"]
            bcomp = L_["bt"] if ap["maciza"] else bw
            r = wk_seccion(M, As, phi, d, bcomp, L_["bt"], c=D.REC)
            out.append(dict(dir=dirn, linea=L_["linea"], zona=f"apoyo {ap['apoyo'] + 1}", M=M,
                            phi=phi, As=As, **r, cumple=r["wk"] <= 0.4))
    return out


TABLA_72N = [(160, 40), (200, 32), (240, 20), (280, 16), (320, 12), (360, 10), (400, 8), (450, 6)]


TABLA_73N = [(160, 0.300), (200, 0.300), (240, 0.250), (280, 0.200), (320, 0.150), (360, 0.100)]


def s_max_73N(sig):
    """Separación máxima de barras (wk = 0,4 mm), tabla 7.3N interpolada."""
    if sig <= TABLA_73N[0][0]:
        return TABLA_73N[0][1]
    for (s0, p0), (s1, p1) in zip(TABLA_73N[:-1], TABLA_73N[1:]):
        if sig <= s1:
            return p0 + (p1 - p0) * (sig - s0) / (s1 - s0)
    return 0.0


def phi_max_72N(sig):
    """Diámetro máximo (wk = 0,4 mm) interpolando linealmente la tabla 7.2N."""
    if sig <= TABLA_72N[0][0]:
        return TABLA_72N[0][1]
    for (s0, p0), (s1, p1) in zip(TABLA_72N[:-1], TABLA_72N[1:]):
        if sig <= s1:
            return p0 + (p1 - p0) * (sig - s0) / (s1 - s0)
    return 0.0


def equilibrio(res):
    """Suma de flectores en secciones transversales completas con carga ELU total
    frente al momento isostático del vano interior en X (comprobación del modelo)."""
    fac = {"G1": D.GG, "G2": D.GG, **{q: D.GQ for q in QCASES}}
    Ftot = sum(f * res[c]["F"] for c, f in fac.items())
    esf = sum(f * res[c]["esf"] for c, f in fac.items())

    def suma_en(xs):
        tot = 0.0
        for k, b in enumerate(E.BARRAS):
            if b.dir != "x":
                continue
            if abs(b.x0 - xs) < 1e-6:
                tot += esf[k][0] / 2
            if abs(b.x1 - xs) < 1e-6:
                tot += esf[k][1] / 2
        return tot
    x0, x1 = D.XS[1], D.XS[2]
    Mi, Md, Mc = suma_en(x0), suma_en(x1), suma_en((x0 + x1) / 2)
    # carga en la banda x0..x1 (nudos interiores completos + mitad de los de borde de banda)
    q_lin = 0.0
    for i, x in enumerate(E.GX):
        w = 0.5 if (abs(x - x0) < 1e-6 or abs(x - x1) < 1e-6) else (1.0 if x0 < x < x1 else 0.0)
        if w:
            q_lin += w * sum(Ftot[3 * E.nid(i, j)] for j in range(E.NYN))
    q_lin /= D.L
    M0 = q_lin * D.L ** 2 / 8
    return dict(M_izq=Mi, M_der=Md, M_centro=Mc, M0=M0, suma=Mc - (Mi + Md) / 2)


# ---------------------------------------------------------------------------
def ejecutar():
    m, res = analizar()
    diags = diagramas(res)
    lineas = dimensionar_lineas(diags)
    redondear_longitudes(lineas)
    filas_v = cortante(res, lineas)
    zonas_v = zonas_estribos(filas_v)
    reac = reacciones(res, m)
    punz = punzonamiento(reac, lineas)
    fl, fl_par = flechas(res, lineas)
    fis = fisuracion(lineas)
    eq = equilibrio(res)
    return dict(equilibrio=eq, modelo=m, res=res, diags=diags, lineas=lineas, cortante=filas_v, estribos=zonas_v,
                reacciones=reac, punz=punz, flechas=fl, flechas_par=fl_par, fisuracion=fis)


if __name__ == "__main__":
    R = ejecutar()
    print("ok")
