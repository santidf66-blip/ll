"""Planos del forjado reticular: DXF (modelo en metros) y PDF (A1, escala 1:50)."""
import math
import os
from collections import defaultdict

import ezdxf
from ezdxf.enums import TextEntityAlignment
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import (Configuration, BackgroundPolicy, ColorPolicy,
                                          LineweightPolicy)

from . import datos as D
from . import emparrillado as E
from . import dimensionado as DM
from . import despiece as P

ESC = 50.0                    # escala de plano
A1 = (0.841 * ESC, 0.594 * ESC)
FR_X0, FR_Y0 = -4.7, -5.1     # esquina inferior izquierda de la lámina (coordenadas modelo)
MM = ESC / 1000.0             # 1 mm de papel en metros de modelo
EJES_X = ["1", "2", "3", "4"]
EJES_Y = ["A", "B", "C"]
FECHA = "Diciembre 2026"
PROY = "FORJADO RETICULAR 3x2 VANOS DE 7,80 m - SOBRECARGA DE USO 10 kN/m²"

COL = dict(EJES=1, CONTORNO=7, SOPORTES=7, ABACOS=8, CASETONES=8, ARM_INF=5, ARM_SUP=1,
           ARM_CORR=6, CERCOS=3, PUNZ=1, COTAS=7, TEXTOS=7, MARCO=7, TABLAS=7, HATCH=9)
LW = dict(EJES=13, CONTORNO=50, SOPORTES=35, ABACOS=18, CASETONES=9, ARM_INF=40, ARM_SUP=40,
          ARM_CORR=25, CERCOS=30, PUNZ=30, COTAS=13, TEXTOS=18, MARCO=50, TABLAS=18, HATCH=0)


# ---------------------------------------------------------------------------
# Utilidades de dibujo
# ---------------------------------------------------------------------------
class Lamina:
    def __init__(self, codigo, titulo, escala_txt="1:50"):
        self.codigo, self.titulo, self.escala_txt = codigo, titulo, escala_txt
        self.doc = ezdxf.new("R2010", setup=True, units=6)
        self.doc.header["$LTSCALE"] = 0.04
        self.doc.header["$INSUNITS"] = 6
        self.doc.styles.add("DEJAVU", font="DejaVuSans.ttf")
        for n, c in COL.items():
            self.doc.layers.add(n, color=c, lineweight=LW[n])
        self.doc.layers.get("EJES").dxf.linetype = "DASHDOT"
        self.msp = self.doc.modelspace()
        self.marco()

    # primitivas ----------------------------------------------------------
    def line(self, p, q, layer, **kw):
        a = {"layer": layer}; a.update(kw)
        return self.msp.add_line(p, q, dxfattribs=a)

    def pline(self, pts, layer, closed=False, **kw):
        a = {"layer": layer}; a.update(kw)
        return self.msp.add_lwpolyline(pts, close=closed, dxfattribs=a)

    def rect(self, x0, y0, x1, y1, layer, **kw):
        return self.pline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, closed=True, **kw)

    def fill(self, pts, layer="HATCH", rgb=(200, 200, 200)):
        h = self.msp.add_hatch(dxfattribs={"layer": layer})
        h.rgb = rgb
        h.paths.add_polyline_path(pts, is_closed=True)
        return h

    def text(self, s, x, y, h=2.0, layer="TEXTOS", align="MIDDLE_CENTER", rot=0.0, mm=True):
        hh = h * MM if mm else h
        s = s.replace("Ø", "%%c")          # código CAD de diámetro
        t = self.msp.add_text(s, height=hh, rotation=rot,
                              dxfattribs={"layer": layer, "style": "DEJAVU"})
        t.set_placement((x, y), align=getattr(TextEntityAlignment, align))
        return t

    def circle(self, c, r, layer, **kw):
        a = {"layer": layer}; a.update(kw)
        return self.msp.add_circle(c, r, dxfattribs=a)

    def cota(self, p1, p2, dist, txt=None, vertical=False, h=1.8):
        """Cota lineal sencilla (líneas + texto) a 'dist' del segmento p1-p2."""
        if not vertical:
            y = p1[1] + dist
            self.line((p1[0], y), (p2[0], y), "COTAS")
            for x in (p1[0], p2[0]):
                self.line((x, p1[1] + (0.15 if dist > 0 else -0.15)), (x, y + (0.15 if dist > 0 else -0.15)), "COTAS")
                self.line((x - 0.1, y - 0.1), (x + 0.1, y + 0.1), "COTAS", lineweight=35)
            s = txt or f"{abs(p2[0] - p1[0]):.2f}".replace(".", ",")
            self.text(s, (p1[0] + p2[0]) / 2, y + 0.12, h, "COTAS", "BOTTOM_CENTER")
        else:
            x = p1[0] + dist
            self.line((x, p1[1]), (x, p2[1]), "COTAS")
            for yy in (p1[1], p2[1]):
                self.line((p1[0] + (0.15 if dist > 0 else -0.15), yy), (x + (0.15 if dist > 0 else -0.15), yy), "COTAS")
                self.line((x - 0.1, yy - 0.1), (x + 0.1, yy + 0.1), "COTAS", lineweight=35)
            s = txt or f"{abs(p2[1] - p1[1]):.2f}".replace(".", ",")
            self.text(s, x - 0.12, (p1[1] + p2[1]) / 2, h, "COTAS", "BOTTOM_CENTER", rot=90)

    def tabla(self, x, y, anchos, filas, h=1.8, alto=None, cabecera=True, titulo=None):
        """Tabla con esquina superior izquierda en (x,y). anchos en mm de papel."""
        alto = alto or (h * 2.0)
        if titulo:
            self.text(titulo, x, y + 1.2 * MM, 2.5, "TABLAS", "BOTTOM_LEFT")
        W = sum(anchos) * MM
        Hh = alto * MM
        n = len(filas)
        self.rect(x, y - n * Hh, x + W, y, "TABLAS", lineweight=35)
        for k in range(1, n):
            self.line((x, y - k * Hh), (x + W, y - k * Hh), "TABLAS",
                      lineweight=35 if (cabecera and k == 1) else 13)
        xx = x
        for a in anchos[:-1]:
            xx += a * MM
            self.line((xx, y), (xx, y - n * Hh), "TABLAS", lineweight=13)
        for r, fila in enumerate(filas):
            xx = x
            for a, celda in zip(anchos, fila):
                self.text(str(celda), xx + a * MM / 2, y - (r + 0.5) * Hh, h, "TABLAS")
                xx += a * MM
        return y - n * Hh

    # marco y cajetín ---------------------------------------------------------
    def marco(self):
        x0, y0 = FR_X0, FR_Y0
        x1, y1 = x0 + A1[0], y0 + A1[1]
        self.rect(x0, y0, x1, y1, "MARCO", lineweight=13)
        m = 10 * MM
        self.ix0, self.iy0, self.ix1, self.iy1 = x0 + m, y0 + m, x1 - m, y1 - m
        self.rect(self.ix0, self.iy0, self.ix1, self.iy1, "MARCO", lineweight=70)
        # cajetín 180 x 50 mm
        cw, ch = 180 * MM, 50 * MM
        cx0, cy0 = self.ix1 - cw, self.iy0
        self.cajetin = (cx0, cy0, self.ix1, cy0 + ch)

    def rotular(self):
        cx0, cy0, cx1, cy1 = self.cajetin
        self.rect(cx0, cy0, cx1, cy1, "MARCO", lineweight=50)
        r = [cy0 + k * 10 * MM for k in range(6)]
        for yy in r[1:5]:
            self.line((cx0, yy), (cx1, yy), "MARCO", lineweight=18)
        xm = cx0 + 130 * MM
        self.line((xm, cy0), (xm, r[3]), "MARCO", lineweight=18)
        self.text("PROYECTO:", cx0 + 2 * MM, r[4] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text("Forjado reticular 3x2 vanos 7,80 m · q = 10 kN/m²", cx0 + 22 * MM, r[4] + 5 * MM, 2.5,
                  "TEXTOS", "MIDDLE_LEFT")
        self.text("NORMATIVA: Código Estructural (RD 470/2021) · CTE DB-SE / DB-SE-AE",
                  cx0 + 2 * MM, r[3] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text("PLANO:", cx0 + 2 * MM, r[2] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text(self.titulo, cx0 + 16 * MM, r[2] + 5 * MM, 3.0, "TEXTOS", "MIDDLE_LEFT")
        self.text("ESCALA", xm + 4 * MM, r[2] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text(self.escala_txt, cx1 - 4 * MM, r[2] + 5 * MM, 3.0, "TEXTOS", "MIDDLE_RIGHT")
        self.text(f"Fecha: {FECHA}", cx0 + 2 * MM, r[1] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text("Cotas en metros · Diámetros en mm", cx0 + 50 * MM, r[1] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text("Nº PLANO", xm + 4 * MM, r[1] + 5 * MM, 1.8, "TEXTOS", "MIDDLE_LEFT")
        self.text(self.codigo, (xm + cx1) / 2, cy0 + 9 * MM, 6.0, "TEXTOS", "MIDDLE_CENTER")
        self.text("Documento generado por cálculo automático · revisar y firmar por técnico competente",
                  cx0 + 2 * MM, cy0 + 4.5 * MM, 1.6, "TEXTOS", "MIDDLE_LEFT")

    # salida -------------------------------------------------------------------
    def guardar(self, carpeta):
        self.rotular()
        path = os.path.join(carpeta, f"{self.codigo}.dxf")
        self.doc.saveas(path)
        return path

    def figura(self):
        fig = plt.figure(figsize=(841 / 25.4, 594 / 25.4))
        ax = fig.add_axes([0, 0, 1, 1])
        # el glifo Ø de la fuente se rellena mal en el render: en el PDF se usa Φ
        for e in self.msp.query("TEXT"):
            e.dxf.text = e.dxf.text.replace("%%c", "Φ")
        ctx = RenderContext(self.doc)
        cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                            color_policy=ColorPolicy.COLOR,
                            lineweight_policy=LineweightPolicy.ABSOLUTE,
                            lineweight_scaling=1.0, min_lineweight=0.1)
        Frontend(ctx, MatplotlibBackend(ax), config=cfg).draw_layout(self.msp, finalize=False)
        ax.set_xlim(FR_X0, FR_X0 + A1[0]); ax.set_ylim(FR_Y0, FR_Y0 + A1[1])
        ax.set_aspect("equal"); ax.axis("off")
        return fig


# ---------------------------------------------------------------------------
# Elementos comunes de planta
# ---------------------------------------------------------------------------
def planta_base(lm, casetones=True, abacos_fill=True, cotas=True, ox=0.0, oy=0.0, k=1.0):
    T = lambda x, y: (ox + k * x, oy + k * y)
    # contorno
    lm.pline([T(E.XMIN, E.YMIN), T(E.XMAX, E.YMIN), T(E.XMAX, E.YMAX), T(E.XMIN, E.YMAX)],
             "CONTORNO", closed=True)
    # zuncho (línea interior)
    z = D.ZUNCHO
    lm.pline([T(E.XMIN + z, E.YMIN + z), T(E.XMAX - z, E.YMIN + z), T(E.XMAX - z, E.YMAX - z),
              T(E.XMIN + z, E.YMAX - z)], "ABACOS", closed=True)
    # ábacos
    for (i, j), r in E.ABACOS.items():
        x0, x1, y0, y1 = r
        x0 = max(x0, E.XMIN + z) if i == 0 else x0
        x1 = min(x1, E.XMAX - z) if i == D.NX else x1
        y0 = max(y0, E.YMIN + z) if j == 0 else y0
        y1 = min(y1, E.YMAX - z) if j == D.NY else y1
        pts = [T(x0, y0), T(x1, y0), T(x1, y1), T(x0, y1)]
        if abacos_fill:
            lm.fill(pts, rgb=(225, 225, 225))
        lm.pline(pts, "ABACOS", closed=True)
    if casetones:
        h = D.CAS / 2
        for (cx, cy) in E.CASETONES:
            lm.pline([T(cx - h, cy - h), T(cx + h, cy - h), T(cx + h, cy + h), T(cx - h, cy + h)],
                     "CASETONES", closed=True)
    # ejes
    ext = 2.7
    for i, x in enumerate(D.XS):
        lm.line(T(x, E.YMIN - ext), T(x, E.YMAX + ext), "EJES")
        for yy in (E.YMIN - ext - 0.45, E.YMAX + ext + 0.45):
            lm.circle(T(x, yy), 0.45 * k, "EJES", linetype="CONTINUOUS")
            lm.text(EJES_X[i], *T(x, yy), 4.0 * min(1, k * 1.2), "TEXTOS")
    for j, y in enumerate(D.YS):
        lm.line(T(E.XMIN - ext, y), T(E.XMAX + ext, y), "EJES")
        for xx in (E.XMIN - ext - 0.45, E.XMAX + ext + 0.45):
            lm.circle(T(xx, y), 0.45 * k, "EJES", linetype="CONTINUOUS")
            lm.text(EJES_Y[j], *T(xx, y), 4.0 * min(1, k * 1.2), "TEXTOS")
    # soportes
    for (i, j) in E.SOPORTES:
        b = D.ancho_soporte(i, j) / 2
        x, y = D.XS[i], D.YS[j]
        pts = [T(x - b, y - b), T(x + b, y - b), T(x + b, y + b), T(x - b, y + b)]
        lm.fill(pts, rgb=(40, 40, 40))
        lm.pline(pts, "SOPORTES", closed=True)
    if cotas:
        y0 = E.YMIN - 0.9
        for i in range(D.NX):
            lm.cota(T(D.XS[i], E.YMIN), T(D.XS[i + 1], E.YMIN), -0.9)
        lm.cota(T(E.XMIN, E.YMIN), T(D.XS[0], E.YMIN), -0.9, txt="0,325")
        lm.cota(T(D.XS[-1], E.YMIN), T(E.XMAX, E.YMIN), -0.9, txt="0,325")
        lm.cota(T(E.XMIN, E.YMIN), T(E.XMAX, E.YMIN), -1.5 - 0.6)
        for j in range(D.NY):
            lm.cota(T(E.XMIN, D.YS[j]), T(E.XMIN, D.YS[j + 1]), -0.9, vertical=True)
        lm.cota(T(E.XMIN, E.YMIN), T(E.XMIN, E.YMAX), -2.1, vertical=True)


def nombres_soportes(lm, info=True):
    for (i, j) in E.SOPORTES:
        b = D.ancho_soporte(i, j)
        x, y = D.XS[i], D.YS[j]
        dx = 0.55 if i < D.NX else -0.55
        dy = 0.55 if j < D.NY else -0.55
        al = ("BOTTOM_" if dy > 0 else "TOP_") + ("LEFT" if dx > 0 else "RIGHT")
        s = f"{D.nombre_soporte(i, j)} ({int(b * 100)}x{int(b * 100)})" if info else D.nombre_soporte(i, j)
        lm.text(s, x + dx, y + dy, 2.2, "TEXTOS", al)


def cuadro_caracteristicas(lm, x, y):
    filas = [["ELEMENTO", "HORMIGÓN", "ACERO", "CONTROL"],
             ["Forjado", "HA-30/B/20/XC1", "B500S / B500T", "Estadístico"],
             ["γc / γs", "1,50", "1,15", "-"],
             ["Recubr. nominal", "30 mm (cmin 15 + Δc 10, fuego)", "", ""],
             ["Cemento / árido", "CEM II/A-L 42,5 R · árido 20 mm", "", ""],
             ["Acciones", "G1 = p.p.  G2 = 3,0 kN/m²  Q = 10 kN/m²", "", ""],
             ["Coef. ELU", "γG = 1,35   γQ = 1,50   ψ2 = 0,8", "", ""]]
    return lm.tabla(x, y, [28, 72, 30, 24], filas, h=1.8, titulo="CUADRO DE CARACTERÍSTICAS (Código Estructural)")


def leyenda_seccion(lm, x, y):
    lm.text("FORJADO RETICULAR 40+5 = 45 cm", x, y, 2.8, "TEXTOS", "TOP_LEFT")
    t = ["Casetón recuperable 63x63x40 cm · intereje 78 cm (10 por vano)",
         "Nervios de 15 cm · capa de compresión 5 cm",
         "Mallazo ME 15x15 Ø6-6 B500T en capa de compresión",
         "Ábacos macizos de 3,27 x 3,27 m (interiores) centrados en soportes",
         "Zuncho perimetral macizo de 40 cm de ancho y 45 cm de canto"]
    for k, s in enumerate(t):
        if s:
            lm.text(s, x, y - (5 + 3.6 * k) * MM, 2.0, "TEXTOS", "TOP_LEFT")


# ---------------------------------------------------------------------------
# Láminas
# ---------------------------------------------------------------------------
def lam_geometria(R, med):
    lm = Lamina("E-01", "PLANTA DE GEOMETRÍA Y REPLANTEO")
    planta_base(lm)
    nombres_soportes(lm)
    # cotas de ábaco y retícula (vano 1-2 / A-B)
    lm.cota((D.XS[1] - D.ABACO, D.YS[1]), (D.XS[1] + D.ABACO, D.YS[1]), D.ABACO + 0.4, txt="3,27")
    lm.cota((D.XS[1], D.YS[1] - D.ABACO), (D.XS[1], D.YS[1] + D.ABACO), D.ABACO + 0.4, vertical=True, txt="3,27")
    xs = [D.XS[2] + k * D.INTEREJE for k in range(2, 9)]
    for a, b in zip(xs[:-1], xs[1:]):
        lm.cota((a, D.YS[1] - 3.9), (b, D.YS[1] - 3.9), 0.0, txt="0,78")
    lm.text("Retícula de nervios: intereje 0,78 m (casetón 0,63 + nervio 0,15)",
            D.XS[2] + 3.9, D.YS[1] - 3.35, 2.0, "TEXTOS")
    x = 27.6
    y = cuadro_caracteristicas(lm, x, 23.6)
    leyenda_seccion(lm, x, y - 1.2)
    filas = [["SOPORTE", "TIPO", "b (cm)", "Gk (kN)", "Qk (kN)", "Nd (kN)", "Md,x (kNm)", "Md,y (kNm)"]]
    for (i, j), r in sorted(R["reacciones"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
        filas.append([D.nombre_soporte(i, j), D.tipo_soporte(i, j), int(D.ancho_soporte(i, j) * 100),
                      f"{r['Gk']:.0f}", f"{r['Qk']:.0f}", f"{r['N_ELU']:.0f}",
                      f"{r['M_dirX']:.0f}", f"{r['M_dirY']:.0f}"])
    y2 = lm.tabla(x, y - 13.5, [16, 17, 12, 15, 15, 15, 18, 18], filas, h=1.7,
                  titulo="CARGAS TRANSMITIDAS A SOPORTES POR ESTA PLANTA")
    lm.text("Md: momento de cálculo transmitido a cada tramo de pilar (superior e inferior).", x, y2 - 0.4,
            1.6, "TEXTOS", "TOP_LEFT")
    lm.text("Nd: envolvente ELU con alternancia de sobrecargas. Gk incluye peso propio y G2.", x, y2 - 1.2,
            1.6, "TEXTOS", "TOP_LEFT")
    # resumen de mediciones
    filas = [["CONCEPTO", "MEDICIÓN"],
             ["Superficie de forjado", f"{med['area_planta']:.2f} m²"],
             ["Hormigón HA-30", f"{med['v_hormigon']:.2f} m³"],
             ["Casetones recuperables 63x63x40", f"{med['n_casetones']} ud"],
             ["Acero B500S en barras", f"{med['kg_barras']:.0f} kg"],
             ["Mallazo ME 15x15 Ø6 B500T", f"{med['malla_area']:.1f} m²"],
             ["Cuantía total de acero", f"{med['cuantia_m2']:.1f} kg/m²"]]
    lm.tabla(x, y2 - 3.2, [50, 30], filas, h=1.8, titulo="RESUMEN DE MEDICIONES")
    return lm


def texto_grupos(gs):
    gs = sorted(gs, key=lambda g: -g["phi"])
    agg = defaultdict(int)
    for g in gs:
        agg[g["phi"]] += g["n"]
    s = "+".join(f"{n}Ø{p}" for p, n in sorted(agg.items(), reverse=True))
    L = max(g["L"] for g in gs)
    marcas = "/".join(sorted({g["marca"] for g in gs}))
    return f"{s} L={L:.2f}".replace(".", ",") + f" [{marcas}]"


def lam_armado(R, grupos, tipo, dirn, codigo, titulo):
    lm = Lamina(codigo, titulo)
    planta_base(lm, casetones=True, cotas=False)
    nombres_soportes(lm, info=False)
    capa = "ARM_INF" if tipo == "inf" else "ARM_SUP"
    sel = [g for g in grupos if g["dir"] == dirn and g["tipo"] in ((tipo,) if tipo == "inf" else ("sup", "corr"))]
    # agrupar por (linea, vano/apoyo, tipo)
    bloques = defaultdict(list)
    for g in sel:
        k = (g["linea"], g["tipo"], g.get("vano", g.get("apoyo")))
        bloques[k].append(g)
    for (ln, tp, idx), gs in sorted(bloques.items()):
        g0 = gs[0]
        c = g0["c"]
        if tp == "inf":
            off = 0.03 if idx % 2 == 0 else -0.03
        elif tp == "sup":
            off = 0.03 if idx % 2 == 0 else -0.03
        else:
            off = 0.0
        s0, s1 = g0["s0"], g0["s1"]
        cc = c + off
        lay = "ARM_CORR" if tp == "corr" else capa
        if dirn == "x":
            pts = [(s0, cc), (s1, cc)]
            if g0["patillas"][0]:
                pts.insert(0, (s0, cc - 0.18 if tp == "inf" else cc - 0.18))
            if g0["patillas"][1]:
                pts.append((s1, cc - 0.18))
        else:
            pts = [(cc, s0), (cc, s1)]
            if g0["patillas"][0]:
                pts.insert(0, (cc - 0.18, s0))
            if g0["patillas"][1]:
                pts.append((cc - 0.18, s1))
        lm.pline(pts, lay, **({"linetype": "DASHED"} if tp == "corr" else {}))
        # marcas de extremo
        txt = texto_grupos(gs)
        if tp == "inf":
            sm = (s0 + s1) / 2
        elif tp == "sup":
            ej = D.XS if dirn == "x" else D.YS
            xc = ej[idx]
            sm = xc + (0.35 if idx < len(ej) - 1 else -0.35)
            sm = xc + 0.0
            # texto a un lado del apoyo, dentro de la barra
            if idx == 0:
                sm = s0 + 0.25
            elif idx == len(ej) - 1:
                sm = s1 - 0.25
            else:
                sm = xc + (0.45 if (ln % 2 == 0) else -0.45)
        else:
            sm = (s0 + s1) / 2
        al_h = "CENTER"
        if tp == "sup":
            if idx == 0:
                al_h = "LEFT"
            elif idx == len(D.XS if dirn == "x" else D.YS) - 1:
                al_h = "RIGHT"
            else:
                al_h = "LEFT" if ln % 2 == 0 else "RIGHT"
        h = 1.7
        if dirn == "x":
            lm.text(txt, sm, cc + (0.05 if off >= 0 else -0.05), h, lay,
                    ("BOTTOM_" if off >= 0 else "TOP_") + al_h)
        else:
            lm.text(txt, cc + (-0.05 if off >= 0 else 0.05), sm, h, lay,
                    ("BOTTOM_" if off >= 0 else "TOP_") + al_h, rot=90)
    # leyenda
    x, y = 27.6, 23.6
    lm.text(f"DIRECCIÓN {dirn.upper()}", x, y, 4.0, "TEXTOS", "TOP_LEFT")
    notas = []
    if tipo == "inf":
        notas = ["Armadura inferior de nervios: 2 barras por nervio (4 en zuncho).",
                 "Las barras solapan sobre los ejes de soportes, en la zona de ábaco,",
                 "con longitud de solape total indicada en el cuadro de anclajes (E-07).",
                 "En bordes, las barras terminan en patilla de 37 cm dentro del zuncho.",
                 "En todas las líneas que pasan por soporte hay al menos 2 barras inferiores",
                 "continuas a través del pilar (armadura de integridad).",
                 "Texto: nº barras + Ø, longitud total (m) [posición de despiece]."]
    else:
        notas = ["Línea continua: negativos de apoyo (sobre ábacos y bandas de soporte).",
                 "Línea discontinua: armadura superior corrida del vano (montaje / alternancia).",
                 "Las barras de cada franja de nervio (0,78 m) se reparten uniformemente",
                 "en su ancho dentro del ábaco y sobre el nervio fuera de él.",
                 "Negativos en borde: patilla de 37 cm dentro del zuncho.",
                 "Mallazo ME 15x15 Ø6-6 B500T en toda la planta (no dibujado).",
                 "Longitudes medidas desde el eje del soporte; ver cuadro de despiece (E-08)."]
    for k, s in enumerate(notas):
        lm.text(s, x, y - (9 + 3.4 * k) * MM, 1.9, "TEXTOS", "TOP_LEFT")
    # tabla resumen por posición
    tab = defaultdict(lambda: [0, 0, 0.0, 0.0])
    for g in sel:
        t = tab[g["marca"]]
        t[0] = g["phi"]; t[1] += g["n"]; t[2] = g["L"]
    filas = [["POS.", "Ø", "Nº", "L (m)", "kg"]]
    for mk in sorted(tab):
        phi, n, L, _ = tab[mk]
        filas.append([mk, phi, n, f"{L:.2f}", f"{n * L * P.KG_M[phi]:.0f}"])
    tot = sum(float(f[4]) for f in filas[1:])
    filas.append(["TOTAL", "", "", "", f"{tot:.0f}"])
    yy = y - (9 + 3.4 * len(notas) + 6) * MM
    # puede ser larga: en dos columnas
    mitad = (len(filas) + 1) // 2 if len(filas) > 26 else len(filas)
    lm.tabla(x, yy, [14, 9, 10, 14, 14], filas[:mitad], h=1.7, titulo="RESUMEN DE POSICIONES")
    if mitad < len(filas):
        lm.tabla(x + 66 * MM, yy, [14, 9, 10, 14, 14], [filas[0]] + filas[mitad:], h=1.7)
    return lm


def lam_cortante_punz(R, grupos):
    lm = Lamina("E-06", "CORTANTE EN NERVIOS Y PUNZONAMIENTO", "1:100 / 1:25")
    k = 0.5      # planta a 1:100 dentro de lámina 1:50
    ox, oy = 0.6, 11.6
    planta_base(lm, casetones=False, cotas=False, ox=ox, oy=oy, k=k)
    T = lambda x, y: (ox + k * x, oy + k * y)
    for g in grupos:
        if g["tipo"] != "cerco":
            continue
        c = g["c"]
        if g["dir"] == "x":
            p, q = T(g["s0"], c), T(g["s1"], c)
        else:
            p, q = T(c, g["s0"]), T(c, g["s1"])
        lm.line(p, q, "CERCOS", lineweight=70)
    lm.text("PLANTA DE CERCOS EN NERVIOS  E 1:100", ox + k * 11.7, oy + k * E.YMAX + 2.0, 3.5, "TEXTOS")
    lm.text("Trazo grueso: nervios con cercos Ø8 de 2 ramas a 25 cm (pos. 401/402), "
            "desde la cara del ábaco o zuncho.", ox - 0.3, oy - 2.4, 2.0, "TEXTOS", "TOP_LEFT")
    lm.text("Fuera de estas zonas el nervio no necesita armadura de cortante (VEd ≤ VRd,c).",
            ox - 0.3, oy - 3.0, 2.0, "TEXTOS", "TOP_LEFT")
    # detalles de punzonamiento a 1:25 (factor 2)
    kd = 2.0
    tipos = {}
    for (i, j), p in R["punz"].items():
        tipos.setdefault(p["tipo"], ((i, j), p))
    xs0 = {"interior": 1.0, "borde": 11.5, "esquina": 21.5}
    yb = -1.2
    for tp in ("interior", "borde", "esquina"):
        (i, j), p = tipos[tp]
        cx = xs0[tp] + 4.5
        cy = yb + 4.3
        c = p["c"]
        # el borde libre (lado -x / -y) se dibuja para borde / esquina
        def Tl(x, y):
            return (cx + kd * x, cy + kd * y)
        h = c / 2
        lm.fill([Tl(-h, -h), Tl(h, -h), Tl(h, h), Tl(-h, h)], rgb=(40, 40, 40))
        if tp == "interior":
            lm.pline([Tl(-D.ABACO, -D.ABACO), Tl(D.ABACO, -D.ABACO), Tl(D.ABACO, D.ABACO),
                      Tl(-D.ABACO, D.ABACO)], "ABACOS", closed=True)
        elif tp == "borde":
            e = -D.VUELO
            lm.pline([Tl(e, -D.ABACO), Tl(D.ABACO, -D.ABACO), Tl(D.ABACO, D.ABACO), Tl(e, D.ABACO)],
                     "ABACOS", closed=True)
            lm.line(Tl(e, -D.ABACO - 0.4), Tl(e, D.ABACO + 0.4), "CONTORNO")
        else:
            e = -D.VUELO
            lm.pline([Tl(e, e), Tl(D.ABACO, e), Tl(D.ABACO, D.ABACO), Tl(e, D.ABACO)], "ABACOS", closed=True)
            lm.line(Tl(e, e), Tl(e, D.ABACO + 0.4), "CONTORNO")
            lm.line(Tl(e, e), Tl(D.ABACO + 0.4, e), "CONTORNO")
        # perímetros de armadura (rectangulares) con ramas
        for a, nr in zip(p["dist"], p["ramas"]):
            xa = h + a
            if tp == "interior":
                lados = [((-xa, -xa), (xa, -xa)), ((xa, -xa), (xa, xa)), ((xa, xa), (-xa, xa)), ((-xa, xa), (-xa, -xa))]
            elif tp == "borde":
                lados = [((-h, -xa), (xa, -xa)), ((xa, -xa), (xa, xa)), ((xa, xa), (-h, xa))]
            else:
                lados = [((xa, -h), (xa, xa)), ((xa, xa), (-h, xa))]
            Ltot = sum(math.dist(u, v) for u, v in lados)
            sep = Ltot / nr
            acc = sep / 2
            for u, v in lados:
                Ll = math.dist(u, v)
                while acc <= Ll + 1e-9:
                    t = acc / Ll
                    px = u[0] + t * (v[0] - u[0]); py = u[1] + t * (v[1] - u[1])
                    lm.circle(Tl(px, py), 0.05 * kd, "PUNZ", lineweight=50)
                    acc += sep
                acc -= Ll
        # perímetros de control u1 (2d) y uout
        d = p["d"]
        for rr, lt in ((2 * d, "DASHED"), (p.get("a_out", 0), "DASHDOT")):
            if rr <= 0:
                continue
            if tp == "interior":
                pts = []
                for q in range(4):
                    ang0 = q * math.pi / 2
                    cxq = [h, -h, -h, h][q]; cyq = [h, h, -h, -h][q]
                    for t in range(0, 11):
                        an = ang0 + t * math.pi / 20
                        pts.append(Tl(cxq + rr * math.cos(an), cyq + rr * math.sin(an)))
                lm.pline(pts, "PUNZ", closed=True, linetype=lt)
            elif tp == "borde":
                pts = [Tl(-h, -h - rr)]
                for t in range(0, 11):
                    an = -math.pi / 2 + t * math.pi / 20
                    pts.append(Tl(h + rr * math.cos(an), -h + rr * math.sin(an)))
                for t in range(0, 11):
                    an = t * math.pi / 20
                    pts.append(Tl(h + rr * math.cos(an), h + rr * math.sin(an)))
                pts.append(Tl(-h, h + rr))
                lm.pline(pts, "PUNZ", linetype=lt)
            else:
                pts = [Tl(h + rr, -h)]
                for t in range(0, 11):
                    an = t * math.pi / 20
                    pts.append(Tl(h + rr * math.cos(an), h + rr * math.sin(an)))
                pts.append(Tl(-h, h + rr))
                lm.pline(pts, "PUNZ", linetype=lt)
        nom = {"interior": "SOPORTE INTERIOR", "borde": "SOPORTE DE BORDE", "esquina": "SOPORTE DE ESQUINA"}[tp]
        lm.text(f"{nom} ({int(c * 100)}x{int(c * 100)})  E 1:25", cx, cy + kd * 2.15, 2.8, "TEXTOS")
        txt = (f"{p['nper']} perímetros · ramas/perímetro: {max(p['ramas'])} · Ø{p['phi_sw']}" if p["necesita"]
               else "No necesita armadura de punzonamiento")
        lm.text(txt, cx, cy - kd * 2.0, 2.0, "TEXTOS")
        if p["necesita"]:
            lm.text(f"1er perímetro a {p['s0'] * 100:.0f} cm de la cara · separación radial {p['sr'] * 100:.0f} cm",
                    cx, cy - kd * 2.0 - 0.45, 2.0, "TEXTOS")
    lm.text("Trazo discontinuo: perímetro crítico u1 (2d). Trazo y punto: perímetro uout (no necesita armadura).",
            1.0, yb - 1.0 + 0.2 - 0.6 + 0.4 - 1.2 + 0.4, 2.0, "TEXTOS", "TOP_LEFT")
    lm.text("Ramas: horquillas verticales Ø10 (pos. 501) que abrazan la armadura superior e inferior; "
            "admisible sustituir por pernos conectores de capacidad equivalente.",
            1.0, yb - 1.0 + 0.2 - 0.6 + 0.4 - 1.2 + 0.4 - 0.55, 2.0, "TEXTOS", "TOP_LEFT")
    # tabla de punzonamiento
    filas = [["SOP.", "TIPO", "VEd kN", "β", "ρl ‰", "vEd,0", "vRd,max", "vEd,1", "vRd,c", "vRd,cs", "Nº per.", "ramas"]]
    for (i, j), p in sorted(R["punz"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
        filas.append([D.nombre_soporte(i, j), p["tipo"], f"{p['VEd']:.0f}", f"{p['beta']:.2f}",
                      f"{p['rho'] * 1000:.1f}", f"{p['vEd0']:.2f}", f"{p['vRdmax']:.2f}",
                      f"{p['vEd1']:.2f}", f"{p['vRdc']:.2f}",
                      f"{p.get('vRdcs', 0):.2f}" if p["necesita"] else "-",
                      p.get("nper", "-"), max(p["ramas"]) if p["necesita"] else "-"])
    lm.tabla(25.0, 23.6, [11, 14, 12, 8, 9, 11, 13, 11, 11, 12, 11, 11], filas, h=1.7,
             titulo="COMPROBACIÓN DE PUNZONAMIENTO (tensiones en MPa)")
    return lm


def lam_detalles(R, grupos, tabla):
    lm = Lamina("E-07", "DETALLES CONSTRUCTIVOS", "1:10 / 1:20")
    # ---- Detalle 1: sección tipo aligerada (1:10 -> factor 5) ----
    k = 5.0
    ox, oy = -1.8, 17.0
    T = lambda x, y: (ox + k * x, oy + k * y)
    H, hc, bn, cas = D.H, D.HC, D.BN, D.CAS
    # dos casetones y tres nervios
    x0 = 0.0
    xs_n = [x0 + m * D.INTEREJE for m in range(3)]
    # contorno del hormigón
    pts = [T(xs_n[0] - bn / 2 - 0.2, H), T(xs_n[-1] + bn / 2 + 0.2, H), T(xs_n[-1] + bn / 2 + 0.2, H - hc)]
    lm.line(T(-0.275, H), T(xs_n[-1] + 0.275, H), "CONTORNO")
    lm.line(T(-0.275, H - hc), T(-bn / 2, H - hc), "CONTORNO")
    for m, xn in enumerate(xs_n):
        lm.pline([T(xn - bn / 2, H - hc), T(xn - bn / 2, 0), T(xn + bn / 2, 0), T(xn + bn / 2, H - hc)], "CONTORNO")
        if m < 2:
            lm.line(T(xn + bn / 2, H - hc), T(xs_n[m + 1] - bn / 2, H - hc), "CONTORNO")
            # casetón (recuperable, hueco)
            lm.text("CASETÓN 63x63x40", (T(xn + D.INTEREJE / 2, 0)[0]), T(0, (H - hc) / 2)[1], 2.2, "TEXTOS")
    lm.line(T(xs_n[-1] + bn / 2, H - hc), T(xs_n[-1] + 0.275, H - hc), "CONTORNO")
    # armaduras en nervio central
    for xn in xs_n:
        lm.pline([T(xn - bn / 2 + 0.03, 0.03), T(xn + bn / 2 - 0.03, 0.03), T(xn + bn / 2 - 0.03, H - 0.03),
                  T(xn - bn / 2 + 0.03, H - 0.03)], "CERCOS", closed=True)
        for dx in (-0.035, 0.035):
            lm.circle(T(xn + dx, 0.03 + 0.008 + 0.01), 0.01 * k, "ARM_INF", lineweight=50)
            lm.circle(T(xn + dx, H - 0.03 - 0.008 - 0.008), 0.008 * k, "ARM_SUP", lineweight=50)
    lm.line(T(-0.275, H - 0.025), T(xs_n[-1] + 0.275, H - 0.025), "ARM_CORR", lineweight=25)
    lm.cota(T(xs_n[0] - bn / 2, 0), T(xs_n[0] + bn / 2, 0), -0.7, txt="0,15")
    lm.cota(T(xs_n[0] + bn / 2, 0), T(xs_n[1] - bn / 2, 0), -0.7, txt="0,63")
    lm.cota(T(xs_n[0], 0), T(xs_n[1], 0), -1.4, txt="0,78")
    lm.cota(T(xs_n[-1] + 0.275, 0), T(xs_n[-1] + 0.275, H), 0.6, vertical=True, txt="0,45")
    lm.cota(T(xs_n[-1] + 0.275, H - hc), T(xs_n[-1] + 0.275, H), 1.4, vertical=True, txt="0,05")
    lm.text("DETALLE 1 · SECCIÓN TIPO DE FORJADO ALIGERADO  E 1:10", T(0.78, H)[0], T(0, H)[1] + 1.2, 3.0, "TEXTOS")
    lm.text("2 barras inferiores por nervio (ver E-02/E-03) · cercos Ø8 c/25 sólo en zonas indicadas en E-06",
            T(0.78, 0)[0], T(0, 0)[1] - 2.3, 2.0, "TEXTOS")
    lm.text("Mallazo ME 15x15 Ø6-6 B500T · negativos y corridas (E-04/E-05) sobre el nervio",
            T(0.78, 0)[0], T(0, 0)[1] - 2.85, 2.0, "TEXTOS")

    # ---- Detalle 2: sección por ábaco interior (1:20 -> factor 2.5) ----
    k = 2.5
    ox, oy = 15.5, 16.5
    T = lambda x, y: (ox + k * x, oy + k * y)
    pint = next(p for p in R["punz"].values() if p["tipo"] == "interior")
    c = pint["c"]
    a = D.ABACO
    # forjado aligerado a ambos lados
    lm.pline([T(-a - 0.9, H), T(a + 0.9, H)], "CONTORNO")
    lm.pline([T(-a, 0), T(-c / 2, 0)], "CONTORNO")
    lm.pline([T(c / 2, 0), T(a, 0)], "CONTORNO")
    for sgn in (-1, 1):
        lm.pline([T(sgn * a, 0), T(sgn * a, H - hc), T(sgn * (a + 0.63), H - hc),
                  T(sgn * (a + 0.63), 0), T(sgn * (a + 0.78), 0), T(sgn * (a + 0.78), H - hc),
                  T(sgn * (a + 0.9), H - hc)], "CONTORNO")
        lm.pline([T(sgn * c / 2, 0), T(sgn * c / 2, -1.0)], "CONTORNO")
        lm.pline([T(sgn * c / 2, H), T(sgn * c / 2, H + 0.8)], "CONTORNO")
    lm.fill([T(-c / 2, -1.0), T(c / 2, -1.0), T(c / 2, 0), T(-c / 2, 0)], rgb=(215, 215, 215))
    lm.fill([T(-c / 2, H), T(c / 2, H), T(c / 2, H + 0.8), T(-c / 2, H + 0.8)], rgb=(215, 215, 215))
    # armaduras
    lm.line(T(-a - 0.85, H - 0.045), T(a + 0.85, H - 0.045), "ARM_SUP", lineweight=60)
    lm.line(T(-a - 0.85, 0.045), T(a + 0.85, 0.045), "ARM_INF", lineweight=60)
    for k_, dd in enumerate(pint["dist"]):
        for sgn in (-1, 1):
            xx = sgn * (c / 2 + dd)
            lm.pline([T(xx - 0.04, H - 0.03), T(xx, H - 0.03), T(xx, 0.03), T(xx + 0.04, 0.03)], "PUNZ", lineweight=40)
    # armadura del pilar
    for sgn in (-1, 1):
        lm.line(T(sgn * (c / 2 - 0.05), -1.0), T(sgn * (c / 2 - 0.05), H + 0.8), "ARM_INF", lineweight=50)
    lm.cota(T(-a, 0), T(a, 0), -1.4, txt=f"{2 * a:.2f}".replace(".", ","))
    lm.cota(T(c / 2, 0), T(c / 2 + pint["s0"], 0), -0.7, txt=f"{pint['s0']:.2f}".replace(".", ","))
    lm.cota(T(c / 2 + pint["s0"], 0), T(c / 2 + pint["s0"] + pint["sr"], 0), -0.7,
            txt=f"{pint['sr']:.2f}".replace(".", ","))
    lm.text("DETALLE 2 · SECCIÓN POR ÁBACO EN SOPORTE INTERIOR  E 1:20", T(0, H)[0], T(0, H)[1] + 2.9, 3.0, "TEXTOS")
    lm.text(f"Horquillas de punzonamiento Ø{pint['phi_sw']} en {pint['nper']} perímetros (ver E-06)",
            T(0, 0)[0], T(0, 0)[1] - 3.3, 2.0, "TEXTOS")
    lm.text("Negativos sobre ábaco (E-04/E-05) · inferiores de nervio continuos a través del soporte",
            T(0, 0)[0], T(0, 0)[1] - 3.85, 2.0, "TEXTOS")

    # ---- Detalle 3: zuncho de borde y soporte de fachada (1:10) ----
    k = 5.0
    ox, oy = 0.0, 7.2
    T = lambda x, y: (ox + k * x, oy + k * y)
    z = D.ZUNCHO
    lm.pline([T(0, 0), T(0, H), T(z + 0.70, H)], "CONTORNO")
    lm.pline([T(0, 0), T(z, 0), T(z, H - hc), T(z + 0.63, H - hc), T(z + 0.63, 0), T(z + 0.70, 0)], "CONTORNO")
    lm.pline([T(z, 0), T(z, H - hc)], "CONTORNO")
    # cerco zuncho
    lm.pline([T(0.03, 0.03), T(z - 0.03, 0.03), T(z - 0.03, H - 0.03), T(0.03, H - 0.03)], "CERCOS", closed=True)
    for xx in (0.05, z - 0.05, 0.05 + (z - 0.1) / 3, 0.05 + 2 * (z - 0.1) / 3):
        lm.circle(T(xx, 0.05), 0.01 * k, "ARM_INF", lineweight=50)
    for xx in (0.05, z - 0.05):
        lm.circle(T(xx, H - 0.05), 0.006 * k, "ARM_SUP", lineweight=50)
    # negativo con patilla
    lm.pline([T(0.05, H - 0.05 - P.PATILLA + 0.02), T(0.05, H - 0.045), T(z + 0.70, H - 0.045)], "ARM_SUP", lineweight=60)
    lm.pline([T(0.07, 0.07 + P.PATILLA - 0.02), T(0.07, 0.065), T(z + 0.70, 0.065)], "ARM_INF", lineweight=60)
    lm.cota(T(0, 0), T(z, 0), -0.7, txt="0,40")
    lm.cota(T(0, 0), T(0, H), -0.9, vertical=True, txt="0,45")
    lm.text("DETALLE 3 · ZUNCHO PERIMETRAL  E 1:10", T(0.55, H)[0], T(0, H)[1] + 1.1, 3.0, "TEXTOS")
    lm.text("Zuncho 40x45: 4 barras inferiores (E-02/E-03), 2Ø12 sup. corridas mín.,",
            T(0.55, 0)[0], T(0, 0)[1] - 2.1, 2.0, "TEXTOS")
    lm.text("cercos Ø8 c/30 (pos. 4xx) y c/25 en zonas de cortante. Patillas de 37 cm.",
            T(0.55, 0)[0], T(0, 0)[1] - 2.65, 2.0, "TEXTOS")

    # ---- Detalle 4: formas de cerco y horquilla (sin escala) ----
    ox, oy = 11.0, 7.8
    lm.text("DETALLE 4 · FORMAS DE ARMADO (s/e)", ox + 3.0, oy + 4.1, 3.0, "TEXTOS")
    k = 3.5
    T = lambda x, y: (ox + k * x, oy + k * y)
    lm.pline([T(0, 0), T(0.09, 0), T(0.09, 0.39), T(0, 0.39), T(0, 0.02), T(0.05, 0.07)], "CERCOS", lineweight=50)
    lm.text("Cerco de nervio Ø8", T(0.045, 0)[0], T(0, 0)[1] - 0.4, 2.0, "TEXTOS")
    lm.text("9x39 cm (L=1,12 m)", T(0.045, 0)[0], T(0, 0)[1] - 0.85, 2.0, "TEXTOS")
    ox2 = ox + 2.4
    T = lambda x, y: (ox2 + k * x, oy + k * y)
    lm.pline([T(0, 0), T(0.34, 0), T(0.34, 0.39), T(0, 0.39), T(0, 0.02), T(0.05, 0.07)], "CERCOS", lineweight=50)
    lm.text("Cerco de zuncho Ø8", T(0.17, 0)[0], T(0, 0)[1] - 0.4, 2.0, "TEXTOS")
    lm.text("34x39 cm (L=1,62 m)", T(0.17, 0)[0], T(0, 0)[1] - 0.85, 2.0, "TEXTOS")
    ox3 = ox2 + 2.6
    T = lambda x, y: (ox3 + k * x, oy + k * y)
    lm.pline([T(0.10, 0.39), T(0, 0.39), T(0, 0), T(0.10, 0)], "PUNZ", lineweight=50)
    lm.text("Horquilla Ø10", T(0.05, 0)[0], T(0, 0)[1] - 0.4, 2.0, "TEXTOS")
    lm.text("39 cm + 2x10 (L=0,59 m)", T(0.05, 0)[0], T(0, 0)[1] - 0.85, 2.0, "TEXTOS")

    # ---- Detalle 5: alzado de nervio en el encuentro con ábaco (1:20) ----
    k = 2.5
    ox, oy = 3.0, 0.5
    T = lambda x, y: (ox + k * x, oy + k * y)
    c = pint["c"]; a = D.ABACO
    Lx = 3.6
    lm.pline([T(-0.9, H), T(Lx, H)], "CONTORNO")
    lm.pline([T(c / 2, 0), T(Lx, 0)], "CONTORNO")
    lm.pline([T(-0.9, 0), T(-c / 2, 0)], "CONTORNO")
    lm.line(T(a, 0), T(a, H - hc), "ABACOS", linetype="DASHED")
    lm.fill([T(-c / 2, -0.9), T(c / 2, -0.9), T(c / 2, H + 0.6), T(-c / 2, H + 0.6)], rgb=(215, 215, 215))
    for sgn in (-1, 1):
        lm.line(T(sgn * c / 2, -0.9), T(sgn * c / 2, 0), "CONTORNO")
        lm.line(T(sgn * c / 2, H), T(sgn * c / 2, H + 0.6), "CONTORNO")
    # inferiores solapando sobre el eje
    lm.line(T(-0.9, 0.05), T(0.55, 0.05), "ARM_INF", lineweight=60)
    lm.line(T(-0.55, 0.075), T(Lx, 0.075), "ARM_INF", lineweight=60)
    # negativo y corrida
    lm.line(T(-0.9, H - 0.05), T(2.1, H - 0.05), "ARM_SUP", lineweight=60)
    lm.line(T(1.2, H - 0.075), T(Lx, H - 0.075), "ARM_CORR", lineweight=40, linetype="DASHED")
    # cercos desde la cara del ábaco
    xx = a + 0.05
    while xx <= a + 0.80:
        lm.line(T(xx, 0.03), T(xx, H - 0.03), "CERCOS", lineweight=40)
        xx += 0.25
    lm.cota(T(0, 0), T(a, 0), -1.3, txt="1,635 (ábaco)")
    lm.cota(T(a, 0), T(a + 0.80, 0), -1.3, txt="0,80")
    lm.cota(T(-0.55, 0), T(0.55, 0), -0.6, txt="solape l0")
    lm.text("DETALLE 5 · ALZADO DE NERVIO EN EL ENCUENTRO CON EL ÁBACO  E 1:20", T(1.3, H)[0],
            T(0, H)[1] + 2.4, 3.0, "TEXTOS")
    lm.text("Cercos Ø8 c/25 desde la cara del ábaco en los nervios indicados en E-06 (mín. 0,80 m)",
            T(1.3, 0)[0], T(0, 0)[1] - 4.3, 2.0, "TEXTOS")
    lm.text("Inferiores solapados sobre el eje del soporte · negativo (E-04/E-05) · corrida superior discontinua",
            T(1.3, 0)[0], T(0, 0)[1] - 4.85, 2.0, "TEXTOS")

    # ---- Cuadro de anclajes y solapes ----
    filas = [["Ø (mm)", "lbd posición I (m)", "lbd posición II (m)", "Solape inf. (m)", "Solape sup. (m)"]]
    for phi in (8, 10, 12, 16, 20, 25):
        filas.append([phi, f"{DM.lbd(phi, True):.2f}", f"{DM.lbd(phi, False):.2f}",
                      f"{DM.l_solape(phi, True):.2f}", f"{DM.l_solape(phi, False):.2f}"])
    y = lm.tabla(25.5, 23.6, [16, 28, 28, 24, 24], filas, h=1.8,
                 titulo="ANCLAJE Y SOLAPE (prolongación recta, σsd = fyd, α6 = 1,5)")
    notas = ["NOTAS GENERALES",
             "1. Hormigón HA-30/B/20/XC1. Acero B500S (barras) y B500T (mallas).",
             "2. Recubrimiento nominal 30 mm en todas las caras (separadores cada 1 m).",
             "3. Posición I: armadura inferior (buena adherencia). Posición II: superior.",
             "4. Las barras inferiores solapan sobre ejes de soportes (zona comprimida).",
             "5. Los negativos no deben solaparse en la cara del ábaco.",
             "6. Desencofrar tras alcanzar el 70 % de fck y con puntales hasta 28 días.",
             "7. Contraflecha: no se dispone; flechas calculadas en la memoria.",
             "8. Huecos en forjado: no previstos; cualquier hueco > 1 casetón requiere",
             "   comprobación y zunchado específico.",
             "9. Juntas de hormigonado: a 1/3 de la luz, perpendiculares a los nervios.",
             "10. Curado mínimo 7 días manteniendo la humedad superficial."]
    for kk, s in enumerate(notas):
        lm.text(s, 25.5, y - 1.5 - kk * 3.6 * MM, 2.6 if kk == 0 else 2.0, "TEXTOS", "TOP_LEFT")
    return lm


def lam_despiece(tabla, med):
    lm = Lamina("E-08", "CUADRO DE DESPIECE Y RESUMEN DE ACERO", "s/e")
    filas = [["POS.", "TIPO", "Ø", "FORMA", "L unit. (m)", "Nº", "L total (m)", "kg"]]
    nombres = {"inf": "inferior", "sup": "negativo", "corr": "sup. corrida", "cerco": "cerco", "punz": "horquilla"}
    for t in tabla:
        forma = t["forma"] if t["forma"] != "recta" else (
            "recta" if not any(t["patillas"]) else ("1 patilla" if sum(1 for p in t["patillas"] if p) == 1 else "2 patillas"))
        filas.append([t["marca"], nombres[t["tipo"]], t["phi"], forma, f"{t['L']:.2f}", t["n"],
                      f"{t['long_total']:.1f}", f"{t['kg']:.1f}"])
    n1 = 27
    x = -3.6
    y = 23.4
    anchos = [16, 30, 11, 38, 24, 14, 26, 22]
    bloques = [filas[1:][i:i + n1] for i in range(0, len(filas) - 1, n1)]
    for b, blk in enumerate(bloques):
        lm.tabla(x + b * 190 * MM, y, anchos, [filas[0]] + blk, h=2.6, alto=7.0,
                 titulo="CUADRO DE DESPIECE" if b == 0 else None)
    # resumen por diámetro
    rf = [["Ø (mm)", "kg/m", "kg", "kg (+5 % mermas)"]]
    tot = 0
    for phi, kg in med["kg_diam"].items():
        rf.append([phi, f"{P.KG_M[phi]:.3f}", f"{kg:.0f}", f"{kg * 1.05:.0f}"])
        tot += kg
    rf.append(["Barras", "", f"{tot:.0f}", f"{tot * 1.05:.0f}"])
    rf.append(["Mallazo", "", f"{med['malla_kg']:.0f}", f"{med['malla_kg']:.0f}"])
    rf.append(["TOTAL", "", f"{tot + med['malla_kg']:.0f}", f"{tot * 1.05 + med['malla_kg']:.0f}"])
    yy = lm.tabla(x + len(bloques) * 190 * MM, y, [22, 20, 26, 36], rf, h=2.6, alto=7.0,
                  titulo="RESUMEN POR DIÁMETRO (B500S)")
    notas = ["Longitudes unitarias en metros, incluidas patillas de 37 cm.",
             "Pesos teóricos sin mermas; mallazo con 10 % de solapes.",
             "Posiciones 1xx: inferiores de nervio / zuncho.",
             "Posiciones 2xx: negativos de apoyo.  3xx: superiores corridas.",
             "Posiciones 4xx: cercos.  5xx: horquillas de punzonamiento.",
             "Situación de cada posición: planos E-02 a E-06."]
    for k, t in enumerate(notas):
        lm.text(t, x + len(bloques) * 190 * MM, yy - 1.0 - k * 4.5 * MM, 2.4, "TEXTOS", "TOP_LEFT")
    return lm


# ---------------------------------------------------------------------------
def generar(R, grupos, tabla, med, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    lams = [lam_geometria(R, med),
            lam_armado(R, grupos, "inf", "x", "E-02", "ARMADO INFERIOR DE NERVIOS - DIRECCIÓN X"),
            lam_armado(R, grupos, "inf", "y", "E-03", "ARMADO INFERIOR DE NERVIOS - DIRECCIÓN Y"),
            lam_armado(R, grupos, "sup", "x", "E-04", "ARMADO SUPERIOR - DIRECCIÓN X"),
            lam_armado(R, grupos, "sup", "y", "E-05", "ARMADO SUPERIOR - DIRECCIÓN Y"),
            lam_cortante_punz(R, grupos),
            lam_detalles(R, grupos, tabla),
            lam_despiece(tabla, med)]
    rutas = []
    pdf_path = os.path.join(carpeta, "Planos_forjado_reticular.pdf")
    with PdfPages(pdf_path) as pdf:
        for lm in lams:
            rutas.append(lm.guardar(carpeta))
            fig = lm.figura()
            pdf.savefig(fig)
            plt.close(fig)
    return pdf_path, rutas
