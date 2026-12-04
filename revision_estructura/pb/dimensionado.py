"""Comprobaciones y dimensionado según Código Estructural (Anejo 19, basado en EC2)."""
import math
import numpy as np

from . import datos as D

AREA = {d: math.pi * d ** 2 / 4 for d in (6, 8, 10, 12, 16, 20, 25, 32)}   # mm2


# ---------------------------------------------------------------------------
# Flexión
# ---------------------------------------------------------------------------
def as_flexion(M, b, d, hf=None, bw=None):
    """Armadura de tracción (mm2) para M (kNm) en sección de ancho b (m), canto útil d (m).

    Diagrama rectangular (0,8x; fcd). Si se indica hf/bw (sección en T con
    compresión en ala) y la cabeza comprimida excede el ala, se resuelve en T.
    Devuelve (As_mm2, x_m, ok_ductilidad, As_comp_mm2).
    """
    M = abs(M) * 1e-3          # MN·m
    fcd, fyd = D.FCD, D.FYD
    if M <= 0:
        return 0.0, 0.0, True, 0.0
    disc = d ** 2 - 2 * M / (b * fcd)
    if disc >= 0:
        y = d - math.sqrt(disc)             # profundidad del bloque 0,8x
        if hf is None or y <= hf:
            x = y / 0.8
            As = b * y * fcd / fyd * 1e6
            if x / d <= 0.45:
                return As, x, True, 0.0
    if hf is not None and bw is not None:
        # T: alas (b - bw) * hf + alma bw * y
        Mf = (b - bw) * hf * fcd * (d - hf / 2)
        Mw = M - Mf
        disc = d ** 2 - 2 * Mw / (bw * fcd)
        if disc >= 0:
            y = d - math.sqrt(disc)
            x = y / 0.8
            As = ((b - bw) * hf + bw * y) * fcd / fyd * 1e6
            if x / d <= 0.45:
                return As, x, True, 0.0
    # se limita x = 0,45 d y se añade armadura de compresión
    bb = bw if (hf is not None and bw is not None) else b
    x = 0.45 * d
    y = 0.8 * x
    Mlim = bb * y * fcd * (d - y / 2)
    if hf is not None and bw is not None:
        Mlim += (b - bw) * hf * fcd * (d - hf / 2)
        Nc = (bb * y + (b - bw) * hf) * fcd
    else:
        Nc = bb * y * fcd
    d2 = 0.05
    Asc = (M - Mlim) / (fyd * (d - d2)) * 1e6
    As = Nc / fyd * 1e6 + Asc
    return As, x, False, Asc


def mrd(As_mm2, b, d):
    """Momento resistente (kNm) de sección rectangular (ancho comprimido b)."""
    T = As_mm2 * 1e-6 * D.FYD           # MN
    y = T / (b * D.FCD)
    return T * (d - y / 2) * 1e3


def as_min(bt, d):
    return max(0.26 * D.FCTM / D.FYK, 0.0013) * bt * d * 1e6


# ---------------------------------------------------------------------------
# Selección de barras
# ---------------------------------------------------------------------------
OPC_NERVIO = [(12, 12), (12, 16), (16, 16), (16, 20), (20, 20), (20, 25), (25, 25)]


def elegir_nervio(As_req):
    for a, b in OPC_NERVIO:
        if AREA[a] + AREA[b] >= As_req:
            return (a, b)
    return (32, 32)


def txt_nervio(par):
    a, b = par
    return f"2Ø{a}" if a == b else f"1Ø{a}+1Ø{b}"


def area_nervio(par):
    return AREA[par[0]] + AREA[par[1]]


def elegir_superior(As_req, nmax=6, diam=(12, 16, 20, 25)):
    """n barras de un mismo diámetro por franja de nervio (0,78 m)."""
    best = None
    for n in range(2, nmax + 1):
        for f in diam:
            A = n * AREA[f]
            if A >= As_req:
                key = (A, n)
                if best is None or key < best[0]:
                    best = (key, (n, f))
                break
    return best[1] if best else (math.ceil(As_req / AREA[25]), 25)


# ---------------------------------------------------------------------------
# Anclaje
# ---------------------------------------------------------------------------
def fbd(buena_adherencia=True):
    eta1 = 1.0 if buena_adherencia else 0.7
    return 2.25 * eta1 * 1.0 * D.FCTD


def lbd(phi_mm, buena_adherencia=True, sigma=None):
    sigma = D.FYD if sigma is None else sigma
    lb = phi_mm / 4 * sigma / fbd(buena_adherencia) / 1000
    return max(lb, 0.3 * phi_mm / 4 * D.FYD / fbd(buena_adherencia) / 1000, 10 * phi_mm / 1000, 0.10)


def l_solape(phi_mm, buena_adherencia=True):
    return max(1.5 * lbd(phi_mm, buena_adherencia), 15 * phi_mm / 1000, 0.20)


# ---------------------------------------------------------------------------
# Cortante
# ---------------------------------------------------------------------------
def vrd_c(bw, d, As_mm2):
    """Resistencia a cortante sin armadura (kN). bw, d en m."""
    k = min(1 + math.sqrt(200 / (d * 1000)), 2.0)
    rho = min(As_mm2 * 1e-6 / (bw * d), 0.02)
    v = 0.18 / D.GC * k * (100 * rho * D.FCK) ** (1 / 3)
    vmin = 0.035 * k ** 1.5 * D.FCK ** 0.5
    return max(v, vmin) * bw * d * 1e3


def vrd_max(bw, d, cot=2.5):
    nu1 = 0.6 * (1 - D.FCK / 250)
    z = 0.9 * d
    return bw * z * nu1 * D.FCD / (cot + 1 / cot) * 1e3


def asw_s(V, d, cot=2.5):
    """Armadura de cortante necesaria (mm2/m)."""
    z = 0.9 * d
    return V * 1e-3 / (z * D.FYD * cot) * 1e6


def asw_s_min(bw):
    rho_min = 0.08 * math.sqrt(D.FCK) / D.FYK
    return rho_min * bw * 1e6   # mm2/m


# ---------------------------------------------------------------------------
# Punzonamiento (Anejo 19, 6.4)
# ---------------------------------------------------------------------------
BETA = {"interior": 1.15, "borde": 1.40, "esquina": 1.50}


def perimetro(tipo, c, a):
    """Perímetro (m) a distancia a de la cara del soporte cuadrado de lado c."""
    if tipo == "interior":
        return 4 * c + 2 * math.pi * a
    if tipo == "borde":
        return 3 * c + math.pi * a
    return 2 * c + math.pi * a / 2


def perimetro_u0(tipo, c, d):
    if tipo == "interior":
        return 4 * c
    if tipo == "borde":
        return min(c + 3 * d, 3 * c)
    return min(3 * d, 2 * c)


def vrd_c_punz(d, rho):
    k = min(1 + math.sqrt(200 / (d * 1000)), 2.0)
    rho = min(rho, 0.02)
    v = 0.18 / D.GC * k * (100 * rho * D.FCK) ** (1 / 3)
    vmin = 0.035 * k ** 1.5 * D.FCK ** 0.5
    return max(v, vmin)   # MPa


def punzonamiento(tipo, c, VEd, d, rho, phi_sw=10):
    """Comprobación completa. VEd en kN. Devuelve dict de resultados."""
    beta = BETA[tipo]
    u0 = perimetro_u0(tipo, c, d)
    u1 = perimetro(tipo, c, 2 * d)
    nu = 0.6 * (1 - D.FCK / 250)
    vrdmax = 0.4 * nu * D.FCD
    v0 = beta * VEd * 1e-3 / (u0 * d)
    v1 = beta * VEd * 1e-3 / (u1 * d)
    vrdc = vrd_c_punz(d, rho)
    r = dict(tipo=tipo, c=c, VEd=VEd, d=d, rho=rho, beta=beta, u0=u0, u1=u1,
             vEd0=v0, vRdmax=vrdmax, vEd1=v1, vRdc=vrdc, necesita=v1 > vrdc)
    if v1 <= vrdc:
        return r
    # armadura de punzonamiento (6.52): vRd,cs = 0,75 vRd,c + 1,5 (d/sr) Asw fywd,ef (1/(u1 d))
    sr = math.floor(0.75 * d / 0.05) * 0.05            # separación radial (múltiplo de 5 cm)
    fywd_ef = min(250 + 0.25 * d * 1000, D.FYD)
    Asw = (v1 - 0.75 * vrdc) * u1 * d / (1.5 * d / sr * fywd_ef) * 1e6   # mm2 por perímetro
    # mínimo por rama (9.11)
    asw_min_rama = 0.08 * math.sqrt(D.FCK) / D.FYK * (sr * 1000) * (1.5 * sr * 1000) / 1.5
    uout = beta * VEd * 1e-3 / (vrdc * d)
    # distancia (desde la cara) al perímetro exterior uout
    if tipo == "interior":
        a_out = (uout - 4 * c) / (2 * math.pi)
    elif tipo == "borde":
        a_out = (uout - 3 * c) / math.pi
    else:
        a_out = (uout - 2 * c) / (math.pi / 2)
    s0 = 0.5 * d if 0.5 * d < 0.20 else 0.20
    s0 = max(0.3 * d, math.floor(0.5 * d / 0.025) * 0.025)
    a_last_req = a_out - 1.5 * d                      # el último perímetro a ≤ 1,5d de uout
    nper = max(2, math.ceil((a_last_req - s0) / sr + 1e-9) + 1)
    dist = [s0 + k * sr for k in range(nper)]
    # ramas por perímetro: separación tangencial ≤ 1,5d dentro de u1 (perímetros rectangulares)
    st_max = 1.5 * d
    ramas = []
    for a in dist:
        if tipo == "interior":
            u = 4 * (c + 2 * a)
        elif tipo == "borde":
            u = 3 * c + 4 * a        # tres lados (abierto hacia el borde)
        else:
            u = 2 * c + 2 * a
        ramas.append(max(math.ceil(u / st_max), 4 if tipo != "esquina" else 3))
    A1 = AREA[phi_sw]
    n_req = math.ceil(Asw / A1)
    ramas = [max(n, n_req) for n in ramas]
    # redondeo a múltiplo de las ramas por lado (simetría)
    lados = {"interior": 8, "borde": 6, "esquina": 4}[tipo]
    ramas = [int(math.ceil(n / lados) * lados) for n in ramas]
    r.update(sr=sr, s0=s0, fywd_ef=fywd_ef, Asw_req=Asw, uout=uout, a_out=a_out,
             nper=nper, dist=dist, ramas=ramas, phi_sw=phi_sw,
             Asw_prov=min(ramas) * A1, asw_min_rama=asw_min_rama,
             vRdcs=0.75 * vrdc + 1.5 * (d / sr) * min(ramas) * A1 * 1e-6 * fywd_ef / (u1 * d))
    return r
