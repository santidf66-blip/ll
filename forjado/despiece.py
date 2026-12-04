"""Despiece de armaduras y mediciones."""
import math
from collections import OrderedDict, defaultdict

from . import datos as D
from . import emparrillado as E
from . import dimensionado as DM

KG_M = {d: DM.AREA[d] * 7.85e-3 for d in DM.AREA}     # kg/m
PATILLA = D.H - 2 * D.REC - 0.02                       # 0,37 m


def r05(x):
    return math.ceil(x / 0.05 - 1e-9) * 0.05


def extremos_linea(dirn):
    return (E.XMIN, E.XMAX) if dirn == "x" else (E.YMIN, E.YMAX)


def ejes(dirn):
    return D.XS if dirn == "x" else D.YS


class Grupo(dict):
    pass


def despiece(R):
    """Devuelve lista de grupos de barras con geometría para planos y medición."""
    grupos = []
    lineas = R["lineas"]

    # ---------------- Armadura inferior de nervios y zunchos ----------------
    for (dirn, ln), L_ in sorted(lineas.items()):
        s_min, s_max = extremos_linea(dirn)
        ej = ejes(dirn)
        nb = len(L_["tramos"])
        for b, tr in enumerate(L_["tramos"]):
            par = tr["barras"]
            phis = [par[0], par[1]] * (2 if L_["zuncho"] else 1)
            vecino = lambda k: lineas[(dirn, ln)]["tramos"][k]["barras"] if 0 <= k < nb else (0, 0)
            phi_max_i = max(max(par), max(vecino(b - 1)))
            phi_max_d = max(max(par), max(vecino(b + 1)))
            s0 = s_min + D.REC if b == 0 else ej[b] - r05(DM.l_solape(phi_max_i) / 2)
            s1 = s_max - D.REC if b == nb - 1 else ej[b + 1] + r05(DM.l_solape(phi_max_d) / 2)
            pat = [PATILLA if b == 0 else 0.0, PATILLA if b == nb - 1 else 0.0]
            for phi, n in sorted(((p, phis.count(p)) for p in set(phis)), reverse=True):
                grupos.append(Grupo(tipo="inf", dir=dirn, linea=ln, c=L_["c"], vano=b, phi=phi, n=n,
                                    s0=s0, s1=s1, patillas=pat, L=round(s1 - s0 + sum(pat), 2),
                                    zuncho=L_["zuncho"]))

    # ---------------- Armadura superior: negativos y corridas ----------------
    for (dirn, ln), L_ in sorted(lineas.items()):
        s_min, s_max = extremos_linea(dirn)
        ej = ejes(dirn)
        for ap in L_["apoyos"]:
            if ap is None:
                continue
            a = ap["apoyo"]
            if a == 0:
                s0, p0 = s_min + D.REC, PATILLA
            else:
                s0, p0 = ap["xc"] - ap["izq"], 0.0
            if a == len(ej) - 1:
                s1, p1 = s_max - D.REC, PATILLA
            else:
                s1, p1 = ap["xc"] + ap["der"], 0.0
            grupos.append(Grupo(tipo="sup", dir=dirn, linea=ln, c=L_["c"], apoyo=a, phi=ap["phi"],
                                n=ap["n"], s0=s0, s1=s1, patillas=[p0, p1],
                                L=round(s1 - s0 + p0 + p1, 2), zuncho=L_["zuncho"]))
        # corridas (montaje superior / negativos por alternancia de sobrecarga)
        nb = len(L_["tramos"])
        for b, tr in enumerate(L_["tramos"]):
            cont = tr["sup_corrida"]
            if L_["zuncho"] and cont is None:
                cont = (2, 12)
            if cont is None:
                continue
            n, phi = cont
            lb = r05(DM.lbd(phi, buena_adherencia=False))
            s0, p0 = (s_min + D.REC, PATILLA) if b == 0 else (ej[b] - lb, 0.0)
            s1, p1 = (s_max - D.REC, PATILLA) if b == nb - 1 else (ej[b + 1] + lb, 0.0)
            grupos.append(Grupo(tipo="corr", dir=dirn, linea=ln, c=L_["c"], vano=b, phi=phi, n=n,
                                s0=s0, s1=s1, patillas=[p0, p1], L=round(s1 - s0 + p0 + p1, 2),
                                zuncho=L_["zuncho"]))

    # ---------------- Cercos de cortante en nervios ----------------
    for z in R["estribos"]:
        L_ = lineas[(z["dir"], z["linea"])]
        bw = 0.40 if L_["zuncho"] else D.BN
        # zona: desde el borde del ábaco (o macizo) hacia el vano
        x0, x1 = z["x0"], z["x1"]
        # ajusta al borde real del macizo
        x0r, x1r = x0, x1
        for xa in (x0, x1):
            pass
        ncer = int(math.floor((x1r - x0r) / z["s"])) + 1
        lc = 2 * ((bw - 2 * D.REC) + (D.H - 2 * D.REC)) + 2 * 10 * z["phi"] / 1000
        grupos.append(Grupo(tipo="cerco", dir=z["dir"], linea=z["linea"], c=L_["c"], phi=z["phi"],
                            n=ncer, s0=x0r, s1=x1r, sep=z["s"], L=round(lc, 2),
                            forma=f"cerco {int((bw - 2 * D.REC) * 100)}x{int((D.H - 2 * D.REC) * 100)}",
                            zuncho=L_["zuncho"]))
    # cercos de montaje del zuncho perimetral (Ø8 c/0,30 fuera de zonas de cortante)
    per = 2 * ((E.XMAX - E.XMIN) + (E.YMAX - E.YMIN))
    lc = 2 * ((0.40 - 2 * D.REC) + (D.H - 2 * D.REC)) + 0.16
    grupos.append(Grupo(tipo="cerco_zuncho", dir="-", linea=-1, c=0, phi=8,
                        n=int(per / 0.30), L=round(lc, 2), forma="cerco 34x39", sep=0.30))

    # ---------------- Punzonamiento ----------------
    for (i, j), p in R["punz"].items():
        if not p["necesita"]:
            continue
        nramas = sum(p["ramas"])
        lr = D.H - 2 * D.REC + 2 * 0.10     # horquilla con ganchos que abrazan arm. sup. e inf.
        grupos.append(Grupo(tipo="punz", soporte=(i, j), dir="-", linea=-1, c=0, phi=p["phi_sw"],
                            n=nramas, L=round(lr, 2), forma="horquilla vertical"))

    # ---------------- Mallazo en capa de compresión ----------------
    return grupos


def marcas(grupos):
    """Asigna posición (marca) a cada combinación (tipo, Ø, L, forma)."""
    pref = {"inf": 1, "sup": 2, "corr": 3, "cerco": 4, "cerco_zuncho": 4, "punz": 5}
    claves = OrderedDict()
    for g in grupos:
        k = (g["tipo"] if g["tipo"] != "cerco_zuncho" else "cerco", g["phi"], g["L"],
             tuple(g.get("patillas", [])), g.get("forma", "recta"))
        claves.setdefault(k, []).append(g)
    cont = defaultdict(int)
    tabla = []
    for k in sorted(claves, key=lambda k: (pref[k[0]], -k[1], -k[2])):
        cont[k[0]] += 1
        marca = f"{pref[k[0]]}{cont[k[0]]:02d}"
        ntot = 0
        for g in claves[k]:
            g["marca"] = marca
            ntot += g["n"]
        tabla.append(dict(marca=marca, tipo=k[0], phi=k[1], L=k[2], patillas=k[3], forma=k[4],
                          n=ntot, long_total=ntot * k[2], kg=ntot * k[2] * KG_M[k[1]]))
    return tabla


def mediciones(R, grupos, tabla):
    area_planta = (E.XMAX - E.XMIN) * (E.YMAX - E.YMIN)
    n_cas = len(E.CASETONES)
    v_cas = D.CAS * D.CAS * D.HCAS
    v_horm = area_planta * D.H - n_cas * v_cas
    perim = 2 * ((E.XMAX - E.XMIN) + (E.YMAX - E.YMIN))
    area_hueco_sop = sum(D.ancho_soporte(i, j) ** 2 for (i, j) in E.SOPORTES)
    area_abacos = 0.0
    for (i, j), r in E.ABACOS.items():
        area_abacos += (r[1] - r[0]) * (r[3] - r[2])
    kg_diam = defaultdict(float)
    for t in tabla:
        kg_diam[t["phi"]] += t["kg"]
    kg_total = sum(kg_diam.values())
    malla_area = area_planta * 1.10              # 10 % de solapes
    malla_kg = malla_area * 2 * (DM.AREA[6] * 7.85e-3) / 0.15
    return dict(area_planta=area_planta, n_casetones=n_cas, v_casetones=n_cas * v_cas,
                v_hormigon=v_horm, espesor_medio=v_horm / area_planta, perimetro=perim,
                encofrado_horizontal=area_planta, encofrado_borde=perim * D.H,
                area_abacos=area_abacos, kg_diam=dict(sorted(kg_diam.items())), kg_barras=kg_total,
                malla_area=malla_area, malla_kg=malla_kg,
                cuantia_m2=(kg_total + malla_kg) / area_planta,
                cuantia_m3=(kg_total + malla_kg) / v_horm)
