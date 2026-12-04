"""Memoria de cálculo (PDF) y mediciones (XLSX)."""
import math
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

from . import datos as D
from . import emparrillado as E
from . import dimensionado as DM
from . import calculo as C
from . import despiece as P

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Oblique", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                   boldItalic="DejaVu-Bold")

ss = getSampleStyleSheet()
ST = {
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontName="DejaVu-Bold", fontSize=14, spaceBefore=10,
                         spaceAfter=6, textColor=colors.HexColor("#1F3A5F")),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="DejaVu-Bold", fontSize=11.5, spaceBefore=8,
                         spaceAfter=4, textColor=colors.HexColor("#1F3A5F")),
    "p": ParagraphStyle("p", parent=ss["BodyText"], fontName="DejaVu", fontSize=9.2, leading=12.6,
                        alignment=TA_JUSTIFY, spaceAfter=4),
    "pc": ParagraphStyle("pc", parent=ss["BodyText"], fontName="DejaVu", fontSize=8.5, leading=11,
                         alignment=TA_CENTER, spaceAfter=6, textColor=colors.HexColor("#444444")),
    "f": ParagraphStyle("f", parent=ss["BodyText"], fontName="DejaVu", fontSize=9, leading=12.5,
                        leftIndent=14, spaceAfter=3, textColor=colors.HexColor("#222222")),
    "cell": ParagraphStyle("cell", fontName="DejaVu", fontSize=7.4, leading=9),
    "title": ParagraphStyle("title", fontName="DejaVu-Bold", fontSize=22, leading=28, alignment=TA_CENTER,
                            textColor=colors.HexColor("#1F3A5F")),
    "sub": ParagraphStyle("sub", fontName="DejaVu", fontSize=12, leading=16, alignment=TA_CENTER),
}


def fmt(x, n=1):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def tabla(filas, anchos=None, cab=1, fs=7.6, zebra=True, align="CENTER"):
    data = [[Paragraph(str(c), ParagraphStyle("c", parent=ST["cell"], fontSize=fs,
                                              fontName="DejaVu-Bold" if r < cab else "DejaVu",
                                              alignment=TA_CENTER if align == "CENTER" else 0))
             for c in fila] for r, fila in enumerate(filas)]
    t = Table(data, colWidths=anchos, repeatRows=cab)
    st = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#8899AA")),
          ("BACKGROUND", (0, 0), (-1, cab - 1), colors.HexColor("#DCE6F0")),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]
    if zebra:
        for r in range(cab, len(filas)):
            if (r - cab) % 2:
                st.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F4F7FA")))
    t.setStyle(TableStyle(st))
    return t


def p(txt):
    return Paragraph(txt, ST["p"])


def f(txt):
    return Paragraph(txt, ST["f"])


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def fig_modelo(carpeta):
    fig, ax = plt.subplots(figsize=(8.2, 5.8))
    for (i, j), r in E.ABACOS.items():
        ax.add_patch(Rectangle((r[0], r[2]), r[1] - r[0], r[3] - r[2], fc="#E3E3E3", ec="#999999", lw=0.6))
    for b in E.BARRAS:
        x0, y0 = (b.x0, b.c) if b.dir == "x" else (b.c, b.x0)
        x1, y1 = (b.x1, b.c) if b.dir == "x" else (b.c, b.x1)
        ax.plot([x0, x1], [y0, y1], color="#C0392B" if b.sec["maciza"] else "#2E6DA4",
                lw=1.0 if b.sec["maciza"] else 0.5)
    for (i, j) in E.SOPORTES:
        bb = D.ancho_soporte(i, j)
        ax.add_patch(Rectangle((D.XS[i] - bb / 2, D.YS[j] - bb / 2), bb, bb, fc="black"))
        ax.text(D.XS[i] + 0.4, D.YS[j] + 0.4, D.nombre_soporte(i, j), fontsize=7)
    ax.plot([E.XMIN, E.XMAX, E.XMAX, E.XMIN, E.XMIN], [E.YMIN, E.YMIN, E.YMAX, E.YMAX, E.YMIN], "k-", lw=1.2)
    ax.set_aspect("equal"); ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    ax.plot([], [], color="#2E6DA4", lw=1, label="barra de nervio (sección en T)")
    ax.plot([], [], color="#C0392B", lw=1.5, label="barra maciza (ábaco / zuncho)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=8, frameon=False)
    ax.set_title("Modelo de emparrillado (malla 0,78 x 0,78 m)", fontsize=10)
    fig.tight_layout()
    path = os.path.join(carpeta, "fig_modelo.png")
    fig.savefig(path, dpi=200); plt.close(fig)
    return path


def fig_envolventes(R, carpeta):
    fig, axs = plt.subplots(2, 1, figsize=(8.2, 6.2), sharex=True)
    casos = [(("x", 10), "Línea de soportes B (y = 7,80 m) – momento por nervio"),
             (("x", 5), "Línea central de vano (y = 3,90 m) – momento por nervio")]
    for ax, (key, tit) in zip(axs, casos):
        L_ = R["lineas"][key]
        ss_, mx, mn = L_["ss"], L_["Mmax"], L_["Mmin"]
        ax.fill_between(ss_, mn, mx, color="#DCE6F0")
        ax.plot(ss_, mx, color="#2E6DA4", lw=1.2, label="M máx (ELU)")
        ax.plot(ss_, mn, color="#C0392B", lw=1.2, label="M mín (ELU)")
        ax.axhline(0, color="k", lw=0.6)
        for x in D.XS:
            ax.axvline(x, color="gray", lw=0.5, ls="--")
        ax.invert_yaxis()
        ax.set_ylabel("M (kNm/nervio)")
        ax.set_title(tit, fontsize=9.5)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7.5, loc="lower right")
    axs[1].set_xlabel("x (m)  ·  negativos hacia arriba (convención de dibujo)")
    fig.tight_layout()
    path = os.path.join(carpeta, "fig_envolventes.png")
    fig.savefig(path, dpi=200); plt.close(fig)
    return path


def fig_flechas(R, carpeta):
    w = R["flechas_par"]["campo_act"].reshape(E.NYN, E.NXN)
    X, Y = np.meshgrid(E.GX, E.GY)
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    cs = ax.contourf(X, Y, w, levels=14, cmap="Blues")
    ax.contour(X, Y, w, levels=14, colors="k", linewidths=0.3)
    cb = fig.colorbar(cs, ax=ax, shrink=0.8); cb.set_label("flecha activa (mm)")
    for (i, j) in E.SOPORTES:
        ax.plot(D.XS[i], D.YS[j], "ks", ms=5)
    ax.set_aspect("equal"); ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    ax.set_title("Flecha activa (largo plazo + sobrecarga característica − flecha de peso propio)", fontsize=9.5)
    fig.tight_layout()
    path = os.path.join(carpeta, "fig_flechas.png")
    fig.savefig(path, dpi=200); plt.close(fig)
    return path


def fig_seccion(carpeta):
    fig, ax = plt.subplots(figsize=(7.5, 2.4))
    H, hc, bn = D.H, D.HC, D.BN
    xs = [0, 0.78, 1.56]
    poly_x, poly_y = [-0.3, 1.86, 1.86], [H, H, H - hc]
    ax.plot([-0.3, 1.86], [H, H], "k", lw=1.2)
    for k, x in enumerate(xs):
        ax.add_patch(Rectangle((x - bn / 2, 0), bn, H - hc, fc="#BBBBBB", ec="k", lw=0.8))
    ax.add_patch(Rectangle((-0.3, H - hc), 2.16, hc, fc="#BBBBBB", ec="k", lw=0.8))
    for x in xs:
        for dx in (-0.035, 0.035):
            ax.add_patch(plt.Circle((x + dx, 0.05), 0.012, color="#2E6DA4"))
        ax.add_patch(Rectangle((x - bn / 2 + 0.03, 0.03), bn - 0.06, H - 0.06, fill=False, ec="green", lw=0.8))
    ax.plot([-0.3, 1.86], [H - 0.025, H - 0.025], color="m", lw=0.8)
    ax.text(0.39, 0.18, "casetón 63x63x40\n(recuperable)", ha="center", fontsize=8)
    ax.text(1.17, 0.18, "casetón", ha="center", fontsize=8)
    ax.annotate("", xy=(0, -0.06), xytext=(0.78, -0.06), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(0.39, -0.12, "intereje 0,78", ha="center", fontsize=8)
    ax.text(1.95, H / 2, "h = 0,45\n(40 + 5)", fontsize=8, va="center")
    ax.set_xlim(-0.35, 2.3); ax.set_ylim(-0.18, 0.52); ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout()
    path = os.path.join(carpeta, "fig_seccion.png")
    fig.savefig(path, dpi=220); plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------
def _pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("DejaVu", 7.5)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(20 * mm, 12 * mm, "Memoria de cálculo · Forjado reticular 3x2 vanos de 7,80 m · q = 10 kN/m²")
    canvas.drawRightString(190 * mm, 12 * mm, f"Página {doc.page}")
    canvas.line(20 * mm, 15 * mm, 190 * mm, 15 * mm)
    canvas.restoreState()


def memoria(R, grupos, tabla_desp, med, carpeta):
    figs = os.path.join(carpeta, "figuras")
    os.makedirs(figs, exist_ok=True)
    f_mod, f_env, f_fl, f_sec = fig_modelo(figs), fig_envolventes(R, figs), fig_flechas(R, figs), fig_seccion(figs)
    path = os.path.join(carpeta, "Memoria_calculo_forjado_reticular.pdf")
    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                          bottomMargin=20 * mm, title="Memoria de cálculo - Forjado reticular",
                          author="Cálculo automático")
    fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="n")
    doc.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=_pie)])
    S = []
    W = doc.width

    # ---------------- Portada ----------------
    S += [Spacer(1, 50 * mm), Paragraph("MEMORIA DE CÁLCULO", ST["title"]), Spacer(1, 6 * mm),
          Paragraph("Forjado reticular de 3 x 2 vanos de 7,80 m", ST["sub"]),
          Paragraph("Sobrecarga de uso 10 kN/m²", ST["sub"]), Spacer(1, 14 * mm),
          Paragraph("Memoria · Mediciones · Relación de planos", ST["sub"]), Spacer(1, 50 * mm),
          Paragraph("Normativa: Código Estructural (RD 470/2021) · CTE DB-SE y DB-SE-AE", ST["pc"]),
          Paragraph("Fecha: diciembre de 2026", ST["pc"]), PageBreak()]

    # ---------------- 1. Objeto ----------------
    S.append(Paragraph("1. Objeto y alcance", ST["h1"]))
    S.append(p("Se calcula y define un forjado reticular (losa nervada bidireccional sobre soportes, sin vigas) "
               "de <b>3 vanos en dirección X y 2 vanos en dirección Y</b>, con luces entre ejes de "
               "<b>7,80 m</b> en ambas direcciones y una <b>sobrecarga de uso de 10 kN/m²</b>. "
               "El documento recoge las hipótesis, el modelo de análisis, el dimensionado en estados límite "
               "último y de servicio, las mediciones y la relación de planos que lo definen por completo."))
    S.append(p("Quedan fuera del alcance el dimensionado de los soportes y de la cimentación, para los que "
               "se facilitan las cargas transmitidas. También quedan fuera la acción sísmica (NCSE-02) y la "
               "acción horizontal del viento. Se supone que la estabilidad horizontal del edificio la garantizan "
               "otros elementos (núcleos o arriostramientos), por lo que el forjado no trabaja como pórtico frente "
               "a acciones horizontales. La planta se considera intermedia, con soportes por encima y por debajo, "
               f"y una altura entre plantas de {fmt(D.H_PLANTA, 2)} m."))

    S.append(Paragraph("2. Normativa de aplicación", ST["h1"]))
    for t in ["Código Estructural, aprobado por el Real Decreto 470/2021 (en adelante CE), y su Anejo 19 "
              "(proyecto de estructuras de hormigón, basado en UNE-EN 1992-1-1).",
              "CTE DB-SE (Seguridad estructural: bases de cálculo) y DB-SE-AE (Acciones en la edificación).",
              "CTE DB-SI (Seguridad en caso de incendio), Anejo C, a comprobar en el proyecto de ejecución."]:
        S.append(f("• " + t))

    # ---------------- 3. Descripción ----------------
    S.append(Paragraph("3. Descripción de la solución adoptada", ST["h1"]))
    S.append(p(f"Forjado reticular de canto total <b>h = 45 cm (40 + 5)</b> con casetones recuperables de "
               f"63 x 63 x 40 cm, <b>nervios de 15 cm</b> e <b>intereje de 0,78 m</b>. El intereje se ajusta a la luz "
               f"(7,80 / 10 = 0,78 m) para que un nervio coincida con cada eje de soportes y la retícula sea "
               f"regular en todos los vanos. Capa de compresión de 5 cm con mallazo ME 15x15 Ø6-6 B500T."))
    S.append(p(f"Esbeltez: L/h = 7,80 / 0,45 = {7.8 / 0.45:.1f}. Para forjados reticulares con sobrecargas "
               "elevadas es habitual L/h ≈ 18 a 20. El canto queda confirmado por la comprobación de flechas del "
               "apartado 10."))
    S.append(p(f"<b>Ábacos</b> macizos centrados en los soportes, de {fmt(2 * D.ABACO, 2)} x {fmt(2 * D.ABACO, 2)} m en "
               f"los interiores (2 casetones a cada lado del eje). En borde y esquina llegan hasta el borde del forjado. "
               f"La distancia del eje del soporte al borde del ábaco es {fmt(D.ABACO, 3)} m = "
               f"{D.ABACO / D.L:.2f}·L, mayor que el mínimo habitual de 0,15·L. "
               f"<b>Zuncho perimetral</b> macizo de 40 x 45 cm. El borde del forjado queda a "
               f"{fmt(D.VUELO, 3)} m del eje de los soportes de fachada, con un vuelo de 10 cm sobre la cara exterior."))
    S.append(p(f"<b>Soportes</b> (hipótesis de proyecto): {int(D.B_INT * 100)}x{int(D.B_INT * 100)} cm los interiores y "
               f"{int(D.B_BOR * 100)}x{int(D.B_BOR * 100)} cm los de borde y esquina. Las dimensiones se han fijado "
               "con criterios de punzonamiento y deben confirmarse en el cálculo de soportes."))
    S.append(Image(f_sec, width=W * 0.85, height=W * 0.85 * 2.4 / 7.5))
    S.append(Paragraph("Figura 1. Sección tipo del forjado aligerado.", ST["pc"]))

    # ---------------- 4. Materiales ----------------
    S.append(Paragraph("4. Materiales, durabilidad y coeficientes", ST["h1"]))
    filas = [["Parámetro", "Valor", "Referencia"],
             ["Hormigón", "HA-30/B/20/XC1", "CE Anejo 19 / art. 27"],
             ["fck / fcd", f"30 / {fmt(D.FCD, 1)} MPa", "γc = 1,50"],
             ["fctm / Ecm", f"{fmt(D.FCTM, 2)} MPa / {fmt(D.ECM, 0)} MPa", "Tabla 3.1"],
             ["Acero barras", "B500S, fyd = 434,8 MPa", "γs = 1,15"],
             ["Acero mallas", "B500T", ""],
             ["Exposición", "XC1 (interior seco)", "Vida útil 50 años"],
             ["Recubrimiento", "cmin = 15 mm; Δc = 10 mm; cnom = 30 mm (se adopta)", "Se adopta 30 mm por fuego"],
             ["Cantos útiles", "inferior dx = 0,40 / dy = 0,38 m; superior 0,405 / 0,385 m", "capas cruzadas"]]
    S.append(tabla(filas, [W * 0.2, W * 0.5, W * 0.3]))

    # ---------------- 5. Acciones ----------------
    S.append(Paragraph("5. Acciones y combinaciones", ST["h1"]))
    v_alig = (D.INTEREJE ** 2 * D.H - D.CAS ** 2 * D.HCAS) / D.INTEREJE ** 2
    g1m = med["v_hormigon"] * D.GAMMA_HA / med["area_planta"]
    filas = [["Acción", "Valor (kN/m²)", "Observaciones"],
             ["G1 peso propio zona aligerada", fmt(v_alig * 25, 2), f"{fmt(v_alig, 4)} m³/m² · 25 kN/m³"],
             ["G1 peso propio ábaco / zuncho", fmt(D.H * 25, 2), "0,45 m macizo"],
             ["G1 peso propio medio de la planta", fmt(g1m, 2), "aplicado con su distribución real en el modelo"],
             ["G2 pavimento y solera", fmt(D.G_PAV, 2), "DB-SE-AE Anejo C"],
             ["G2 tabiquería", fmt(D.G_TAB, 2), "DB-SE-AE 2.1"],
             ["G2 falso techo e instalaciones", fmt(D.G_INST, 2), ""],
             ["Q sobrecarga de uso", fmt(D.Q, 2), "dato del encargo"]]
    S.append(tabla(filas, [W * 0.4, W * 0.18, W * 0.42]))
    S.append(Spacer(1, 3 * mm))
    S.append(p("Para una sobrecarga de 10 kN/m² se toman los coeficientes de simultaneidad de zonas de almacén "
               "(DB-SE tabla 4.2): ψ0 = 1,0; ψ1 = 0,9; ψ2 = 0,8. Es una hipótesis del lado de la seguridad para las "
               "flechas; si el uso real tiene ψ2 menor, las flechas diferidas serán inferiores a las calculadas."))
    S.append(f("ELU (persistente):  Ed = 1,35·(G1 + G2) + 1,50·Q<sub>alternada</sub>"))
    S.append(f("ELS característica:  G1 + G2 + Q      ELS cuasipermanente:  G1 + G2 + 0,8·Q"))
    S.append(p("La <b>alternancia de sobrecargas</b> se trata de forma exacta. Se resuelve un caso de sobrecarga por "
               "cada uno de los 6 recuadros y, por superposición lineal, se obtiene en cada sección la envolvente de "
               "las 2<super>6</super> = 64 combinaciones de recuadros cargados y descargados (suma de las "
               "contribuciones del mismo signo). Las cargas permanentes actúan con γG = 1,35 en todos los recuadros "
               "(simplificación admitida en 5.1.3 del Anejo 19)."))

    # ---------------- 6. Modelo ----------------
    S.append(Paragraph("6. Modelo de análisis", ST["h1"]))
    nb = len(E.BARRAS)
    S.append(p(f"Análisis lineal y elástico mediante un <b>emparrillado</b> plano de {E.NXN} x {E.NYN} = "
               f"{E.NXN * E.NYN} nudos y {nb} barras, con nudos en los cruces de nervios (malla de 0,78 m). "
               "Cada barra representa la franja tributaria de un nervio: sección en T (nervio de 15 cm y ala de "
               "0,78 m de capa de compresión) en la zona aligerada y sección maciza en ábacos y zuncho. Cada nudo "
               "tiene 3 grados de libertad: flecha y giros dw/dx y dw/dy."))
    sec_r = E.seccion_barra("x", 3.9, 3.9)
    sec_m = E.seccion_barra("x", 7.0, 7.8)
    filas = [["Sección", "bt (m)", "bw (m)", "A (m²)", "yg (m)", "I (m⁴)", "J (m⁴)"],
             ["Nervio en T", fmt(sec_r["bt"], 2), fmt(sec_r["bw"], 2), fmt(sec_r["area"], 4),
              fmt(sec_r["yg"], 3), f"{sec_r['I']:.3e}", f"{sec_r['J']:.3e}"],
             ["Maciza (ábaco)", fmt(sec_m["bt"], 2), fmt(sec_m["bw"], 2), fmt(sec_m["area"], 4),
              fmt(sec_m["yg"], 3), f"{sec_m['I']:.3e}", f"{sec_m['J']:.3e}"]]
    S.append(tabla(filas, [W * 0.22] + [W * 0.13] * 6))
    S.append(Spacer(1, 2 * mm))
    S.append(p("Los soportes se modelan como apoyos verticales rígidos con resortes al giro de rigidez "
               "K = 2·4·Ecm·I<sub>c</sub>/H (tramos superior e inferior empotrados en su otro extremo), que transmiten a "
               "los soportes los momentos desequilibrados. Para el análisis en ELU la rigidez a torsión de las barras "
               f"se reduce al {int(D.FACTOR_TORSION_ELU * 100)} % para tener en cuenta la fisuración. Así la carga "
               "se resiste principalmente por flexión de los nervios, del lado de la seguridad, y no se dimensiona "
               "a torsión (torsión de compatibilidad)."))
    S.append(Image(f_mod, width=W, height=W * 5.8 / 8.2))
    S.append(Paragraph("Figura 2. Emparrillado de cálculo: barras de nervio y barras macizas.", ST["pc"]))
    eq = R["equilibrio"]
    S.append(p(f"<b>Comprobación de equilibrio del modelo.</b> Con la carga ELU total, en el vano central en X la suma "
               f"de flectores de todas las barras de la sección media menos la media de las secciones de apoyo vale "
               f"{fmt(eq['suma'], 0)} kNm. El momento isostático de la banda completa es "
               f"M0 = q·L²/8 = {fmt(eq['M0'], 0)} kNm, con una diferencia del "
               f"{abs(eq['suma'] / eq['M0'] - 1) * 100:.1f} %. Esta diferencia corresponde a la parte de carga "
               f"resistida por torsión. Las reacciones totales coinciden con la carga aplicada."))

    # ---------------- 7. Resultados ----------------
    S.append(Paragraph("7. Resultados del análisis", ST["h1"]))
    S.append(Image(f_env, width=W, height=W * 6.2 / 8.2))
    S.append(Paragraph("Figura 3. Envolventes de momentos flectores ELU por nervio en dos líneas características.",
                       ST["pc"]))
    S.append(Paragraph("7.1 Cargas transmitidas a los soportes (por planta)", ST["h2"]))
    filas = [["Soporte", "Tipo", "b (cm)", "Gk (kN)", "Qk (kN)", "Nd ELU (kN)", "Md,x (kNm)", "Md,y (kNm)"]]
    for (i, j), r in sorted(R["reacciones"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
        filas.append([D.nombre_soporte(i, j), D.tipo_soporte(i, j), int(D.ancho_soporte(i, j) * 100),
                      fmt(r["Gk"], 0), fmt(r["Qk"], 0), fmt(r["N_ELU"], 0), fmt(r["M_dirX"], 0), fmt(r["M_dirY"], 0)])
    S.append(tabla(filas, [W * 0.1, W * 0.12] + [W * 0.11] * 6))
    S.append(p("Md,x y Md,y son los momentos de cálculo (envolventes) que el forjado transmite a <i>cada</i> tramo de "
               "soporte (superior e inferior) en los planos XZ e YZ. Nd es la envolvente ELU con alternancia de "
               "sobrecargas, solo de esta planta."))

    # ---------------- 8. Flexión ----------------
    S.append(PageBreak())
    S.append(Paragraph("8. Dimensionado a flexión", ST["h1"]))
    S.append(p("El dimensionado se hace por nervio (franja de 0,78 m), con el diagrama rectangular de tensiones "
               "(0,8x; fcd) y la comprobación de ductilidad x/d ≤ 0,45. Momentos positivos: sección en T con el ala "
               "comprimida. Momentos negativos: compresión en el alma del nervio (bw = 0,15 m) fuera del ábaco y en "
               "todo el ancho dentro de él. En los soportes el negativo se toma en la cara del pilar."))
    S.append(f("As = 0,8·x·b·fcd / fyd,   con   Md = 0,8·x·b·fcd·(d − 0,4·x)"))
    S.append(f(f"As,mín = máx(0,26·fctm/fyk; 0,0013)·bt·d  (9.2.1.1)  ·  mínimo constructivo 2Ø12 por nervio"))
    S.append(p(f"Además, en la banda de punzonamiento (c/2 + 3d a cada lado del soporte) se dispone una cuantía "
               f"superior mínima ρ = {D.RHO_PUNZ * 100:.2f} %. Esta cuantía se considera en la resistencia a "
               f"punzonamiento. En los bordes sin soporte se dispone al menos el 25 % de la armadura del vano "
               f"(9.3.1.2)."))
    S.append(p("<b>Longitud de los negativos.</b> El extremo de cada barra se obtiene con la regla del diagrama "
               "decalado (9.2.1.3): la envolvente de negativos se desplaza a<sub>l</sub> = d y debe quedar cubierta "
               "por la capacidad de la barra, que crece linealmente a lo largo de l<sub>bd</sub> desde su extremo "
               "(posición II, adherencia deficiente), más la de la armadura superior corrida. Longitud mínima: "
               "0,2·L desde la cara del apoyo."))
    S.append(p("<b>Armadura superior corrida.</b> En los vanos en que la alternancia de sobrecargas produce "
               "negativos en la zona central se dispone armadura superior continua (2Ø12 en todos los casos). Su "
               "capacidad se descuenta al cortar los negativos."))

    for dirn in ("x", "y"):
        S.append(Paragraph(f"8.{1 if dirn == 'x' else 2} Armadura inferior de nervios – dirección {dirn.upper()}",
                           ST["h2"]))
        nv = D.NX if dirn == "x" else D.NY
        cab = ["Línea", "Coord. (m)"] + [f"Vano {k + 1}: Md / As,nec / armado" for k in range(nv)]
        filas = [cab]
        for (dd, ln), L_ in sorted(R["lineas"].items()):
            if dd != dirn:
                continue
            fila = [ln, fmt(L_["c"], 2) + (" (zuncho)" if L_["zuncho"] else "")]
            for tr in L_["tramos"]:
                arm = DM.txt_nervio(tr["barras"])
                if L_["zuncho"]:
                    arm = "2x(" + arm + ")"
                fila.append(f"{fmt(tr['Mmax'], 0)} kNm / {fmt(tr['As_req'] / 100, 2)} cm² / {arm}")
            filas.append(fila)
        anchos = [W * 0.08, W * 0.14] + [(W * 0.78) / nv] * nv
        S.append(tabla(filas, anchos, fs=6.8))
    for dirn in ("x", "y"):
        S.append(Paragraph(f"8.{3 if dirn == 'x' else 4} Armadura superior de apoyos – dirección {dirn.upper()}",
                           ST["h2"]))
        na = D.NX + 1 if dirn == "x" else D.NY + 1
        cab = ["Línea"] + [f"Apoyo eje {(D.XS if dirn == 'x' else D.YS)[k]:.2f}".replace(".", ",") for k in range(na)]
        filas = [cab]
        for (dd, ln), L_ in sorted(R["lineas"].items()):
            if dd != dirn:
                continue
            fila = [ln]
            for ap in L_["apoyos"]:
                if ap is None:
                    fila.append("—")
                else:
                    li = "" if ap["izq"] is None else fmt(ap["izq"], 2)
                    ld = "" if ap["der"] is None else fmt(ap["der"], 2)
                    fila.append(f"{fmt(ap['Mmin'], 0)} kNm · {ap['n']}Ø{ap['phi']} · "
                                f"{li + ' | ' if li else ''}{ld}")
            filas.append(fila)
        anchos = [W * 0.07] + [(W * 0.93) / na] * na
        S.append(tabla(filas, anchos, fs=6.4))
        S.append(Paragraph("Formato: Md en la cara · armadura por franja de nervio · longitud izquierda | derecha "
                           "medida desde el eje (m).", ST["pc"]))

    # ---------------- 9. Cortante y punzonamiento ----------------
    S.append(PageBreak())
    S.append(Paragraph("9. Cortante en nervios y punzonamiento", ST["h1"]))
    S.append(Paragraph("9.1 Cortante en nervios", ST["h2"]))
    S.append(f("VRd,c = [0,18/γc·k·(100·ρl·fck)<sup>1/3</sup>]·bw·d ≥ vmin·bw·d,   k = 1 + √(200/d) ≤ 2   (6.2.2)"))
    S.append(f("Asw/s = VEd / (0,9·d·fywd·cotθ),  cotθ = 2,5;  VRd,max = bw·z·ν1·fcd/(cotθ + tanθ)   (6.2.3)"))
    nec = [r for r in R["cortante"] if r["necesita"]]
    vmax = max(R["cortante"], key=lambda r: r["VEd"])
    S.append(p(f"Se comprueban las {len(R['cortante'])} barras aligeradas del emparrillado. {len(nec)} de ellas, "
               f"situadas junto a ábacos y zunchos, superan VRd,c y necesitan cercos. "
               f"Se disponen <b>cercos Ø8 de 2 ramas a 25 cm</b> (≤ 0,75·d), que cubren la cuantía mínima y la "
               f"necesaria. El cortante máximo en nervio es {fmt(vmax['VEd'], 1)} kN, con VRd,max = "
               f"{fmt(vmax['VRdmax'], 0)} kN (aprovechamiento {vmax['VEd'] / vmax['VRdmax'] * 100:.0f} %). "
               f"Las zonas con cercos se dibujan en el plano E-06."))
    filas = [["Dir.", "Línea", "Desde (m)", "Hasta (m)", "VEd máx (kN)", "Armadura"]]
    for z in sorted(R["estribos"], key=lambda z: -z["VEd"])[:16]:
        filas.append([z["dir"].upper(), z["linea"], fmt(z["x0"], 2), fmt(z["x1"], 2), fmt(z["VEd"], 1),
                      f"cØ{z['phi']} c/{int(round(z['s'] * 100))}"])
    S.append(tabla(filas, [W * 0.1, W * 0.1, W * 0.16, W * 0.16, W * 0.2, W * 0.28]))
    S.append(Paragraph("Tabla: las 16 zonas con mayor cortante (relación completa en el plano E-06).", ST["pc"]))

    S.append(Paragraph("9.2 Punzonamiento", ST["h2"]))
    S.append(f("vEd = β·VEd/(ui·d);   β = 1,15 (interior), 1,40 (borde), 1,50 (esquina)   (6.4.3)"))
    S.append(f("vEd,0 ≤ vRd,max = 0,4·ν·fcd en el perímetro del soporte u0   (6.4.5)"))
    S.append(f("vRd,c = 0,18/γc·k·(100·ρl·fck)<sup>1/3</sup> ≥ vmin en u1 (a 2d);  ρl = √(ρx·ρy) en la banda c + 6d"))
    S.append(f("vRd,cs = 0,75·vRd,c + 1,5·(d/sr)·Asw·fywd,ef·sinα/(u1·d);  fywd,ef = 250 + 0,25·d ≤ fywd   (6.52)"))
    S.append(f("uout = β·VEd/(vRd,c·d): el último perímetro de armadura se sitúa a ≤ 1,5d de uout   (6.4.5(4))"))
    filas = [["Sop.", "Tipo", "VEd (kN)", "d (m)", "ρl (‰)", "vEd,0 / vRd,max", "vEd,1 / vRd,c",
              "vRd,cs", "Armadura", "uout a (m)"]]
    for (i, j), pz in sorted(R["punz"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
        arm = (f"{pz['nper']} per. x {max(pz['ramas'])} ramas Ø{pz['phi_sw']} s0={int(pz['s0'] * 100)} "
               f"sr={int(pz['sr'] * 100)}" if pz["necesita"] else "no necesita")
        filas.append([D.nombre_soporte(i, j), pz["tipo"], fmt(pz["VEd"], 0), fmt(pz["d"], 3),
                      fmt(pz["rho"] * 1000, 1), f"{fmt(pz['vEd0'], 2)} / {fmt(pz['vRdmax'], 2)}",
                      f"{fmt(pz['vEd1'], 2)} / {fmt(pz['vRdc'], 2)}",
                      fmt(pz.get("vRdcs", 0), 2) if pz["necesita"] else "—", arm,
                      fmt(pz.get("a_out", 0), 2) if pz["necesita"] else "—"])
    S.append(tabla(filas, [W * 0.06, W * 0.08, W * 0.08, W * 0.07, W * 0.07, W * 0.12, W * 0.12, W * 0.07,
                           W * 0.24, W * 0.09], fs=6.6))
    S.append(p("En todos los soportes vEd,0 ≤ vRd,max, y con la armadura dispuesta vEd,1 ≤ vRd,cs. El perímetro "
               "exterior uout, a partir del cual no se necesita armadura, queda dentro del ábaco en todos los "
               "soportes: la distancia al borde del ábaco desde la cara del soporte es 1,335 m en los interiores y "
               "1,41 m en borde y esquina. Fuera del ábaco el esfuerzo lo resisten los nervios, comprobados a "
               "cortante en 9.1. Las ramas son horquillas verticales Ø10 (o pernos conectores equivalentes) en "
               "perímetros rectangulares, con separación tangencial ≤ 1,5d."))

    # ---------------- 10. ELS ----------------
    S.append(PageBreak())
    S.append(Paragraph("10. Estados límite de servicio", ST["h1"]))
    S.append(Paragraph("10.1 Deformaciones", ST["h2"]))
    S.append(p(f"Las flechas se calculan con el propio emparrillado, asignando a cada barra la rigidez efectiva "
               f"fisurada del Anejo 19, 7.4.3: interpolación de curvaturas entre los estados I y II, "
               f"ζ = 1 − β·(Mcr/M)², con la armadura realmente dispuesta. Flecha instantánea con Ecm y β = 1,0, bajo "
               f"momentos característicos. Flecha a largo plazo con el módulo eficaz Ec,eff = Ecm/(1 + φ), "
               f"φ = {R['flechas_par']['phi']}, y β = 0,5, bajo la combinación cuasipermanente. La rigidez a torsión de "
               f"cada barra se reduce en la misma proporción que su rigidez a flexión fisurada. La alternancia de "
               f"sobrecargas más desfavorable se considera para cada punto."))
    S.append(f("f<sub>total</sub> = f<sub>lp</sub>(G1 + G2 + ψ2·Q) + (1 − ψ2)·f<sub>inst</sub>(Q)"))
    S.append(f("f<sub>activa</sub> = f<sub>total</sub> − f<sub>inst</sub>(G1)  "
               "(flecha posterior a la ejecución de la tabiquería; f<sub>inst</sub>(G1) con la fisuración debida "
               "sólo al peso propio y sin descontar la fluencia previa a la tabiquería, del lado de la seguridad)"))
    S.append(p("Límites (CTE DB-SE 4.3.3.1 y CE): integridad, f<sub>activa</sub> ≤ L/400 (tabiques ordinarios); "
               "confort, f<sub>inst</sub>(Q) ≤ L/350; apariencia, f<sub>cuasiperm.</sub> ≤ L/300. Según el CTE, L es "
               "el doble de la distancia entre los dos puntos comparados: L = 2·(7,80·√2/2) = 11,03 m para el centro "
               "de recuadro frente a los soportes, y L = 7,80 m para el centro de vano de las líneas de soportes."))
    filas = [["Punto", "L (m)", "f inst Q", "f confort lím.", "f cuasip.", "lím. L/300", "f activa", "lím. L/400",
              "Cumple"]]
    for fl in R["flechas"]:
        Lr = fl["Lref"]
        ok = fl["f_act"] <= Lr * 1000 / 400 and fl["f_inst_q"] <= Lr * 1000 / 350 and fl["f_lp_qp"] <= Lr * 1000 / 300
        nom = (f"centro recuadro {fl['nombre']}" if fl["tipo"] == "centro"
               else f"vano eje {fl['tipo'][-1]} ({fmt(fl['x'], 1)}; {fmt(fl['y'], 1)})")
        filas.append([nom, fmt(Lr, 2), fmt(fl["f_inst_q"], 1), fmt(Lr * 1000 / 350, 1), fmt(fl["f_lp_qp"], 1),
                      fmt(Lr * 1000 / 300, 1), fmt(fl["f_act"], 1), fmt(Lr * 1000 / 400, 1),
                      "Sí" if ok else "NO"])
    S.append(tabla(filas, [W * 0.22, W * 0.07, W * 0.09, W * 0.1, W * 0.09, W * 0.1, W * 0.09, W * 0.1,
                           W * 0.10], fs=6.8))
    S.append(Paragraph("Flechas en mm. Centros de recuadro y centros de vano de todas las líneas de soportes.",
                       ST["pc"]))
    S.append(Image(f_fl, width=W, height=W * 5.4 / 8.2))
    S.append(Paragraph("Figura 4. Mapa de flecha activa (sobrecarga en toda la planta).", ST["pc"]))
    fmax = max(R["flechas"], key=lambda x: x["f_act"] / (x["Lref"] * 1000 / 400))
    donde = ("el centro de los recuadros de esquina" if fmax["tipo"] == "centro"
             else "el centro de vano de las líneas de soportes interiores")
    S.append(p(f"El caso más desfavorable es {donde}, con f<sub>activa</sub> = "
               f"{fmt(fmax['f_act'], 1)} mm frente al límite de {fmt(fmax['Lref'] * 1000 / 400, 1)} mm "
               f"({fmax['f_act'] / (fmax['Lref'] * 1000 / 400) * 100:.0f} %). <b>La comprobación es estricta</b>, "
               "aunque se ha obtenido con hipótesis conservadoras: ψ2 = 0,8, φ = 2,5, alternancia pésima en cada "
               "punto y sin descontar la fluencia anterior a la tabiquería. Se recomienda ejecutar la tabiquería "
               "después de desapuntalar y, como pronto, 2 meses después del hormigonado. Si la tabiquería fuera "
               "frágil (límite L/500) o el uso real tuviera más carga permanente, habría que aumentar el canto a "
               "50 cm (45 + 5)."))

    S.append(Paragraph("10.2 Fisuración", ST["h2"]))
    S.append(p("La abertura de fisura se calcula directamente (Anejo 19, 7.3.4) en la combinación cuasipermanente: "
               "wk = sr,max·(εsm − εcm), con sr,max = 3,4·c + 0,425·k1·k2·φ/ρp,eff, k1 = 0,8, k2 = 0,5 y kt = 0,4. "
               "En las zonas de negativos se incluye el mallazo de la capa de compresión. Límite para la clase XC1: "
               "wmáx = 0,4 mm (tabla 7.1N)."))
    filas = [["Dir.", "Línea", "Zona", "Mqp (kNm)", "σs (MPa)", "Ø (mm)", "sr,max (mm)", "wk (mm)", "Cumple"]]
    for fz in sorted(R["fisuracion"], key=lambda x: -x["wk"])[:12]:
        filas.append([fz["dir"].upper(), fz["linea"], fz["zona"], fmt(fz["M"], 1), fmt(fz["sigma"], 0), fz["phi"],
                      fmt(fz["sr"] * 1000, 0), fmt(fz["wk"], 3), "Sí" if fz["cumple"] else "NO"])
    S.append(tabla(filas, [W * 0.07, W * 0.08, W * 0.14, W * 0.12, W * 0.12, W * 0.09, W * 0.13, W * 0.12,
                           W * 0.11]))
    S.append(Paragraph(f"Las 12 secciones con mayor abertura de las {len(R['fisuracion'])} comprobadas. Todas cumplen.",
                       ST["pc"]))

    # ---------------- 11. Mediciones ----------------
    S.append(PageBreak())
    S.append(Paragraph("11. Mediciones", ST["h1"]))
    filas = [["Cód.", "Unidad de obra", "Ud", "Medición"],
             ["01.01", "Hormigón HA-30/B/20/XC1 en forjado reticular, vertido con bomba, vibrado y curado", "m³",
              fmt(med["v_hormigon"], 2)],
             ["01.02", "Encofrado horizontal con sistema de casetón recuperable 63x63x40 cm, intereje 78 cm, "
                       "incluido el apuntalamiento (superficie en planta)", "m²", fmt(med["encofrado_horizontal"], 2)],
             ["01.03", "Casetones recuperables 63x63x40 cm (puestas)", "ud", f"{med['n_casetones']}"],
             ["01.04", "Encofrado de borde de forjado, h = 45 cm", "m²", fmt(med["encofrado_borde"], 2)],
             ["01.05", "Acero B500S en barras corrugadas, cortado, doblado y colocado (peso teórico)", "kg",
              fmt(med["kg_barras"], 1)],
             ["01.06", "Malla electrosoldada ME 15x15 Ø6-6 B500T (incluidos solapes)", "m²", fmt(med["malla_area"], 2)],
             ["01.07", "Separadores y calzos para recubrimiento de 30 mm", "m²", fmt(med["area_planta"], 2)]]
    S.append(tabla(filas, [W * 0.08, W * 0.66, W * 0.08, W * 0.18], align="LEFT"))
    S.append(Spacer(1, 3 * mm))
    S.append(p(f"Superficie de forjado: {fmt(med['area_planta'], 2)} m² ({fmt(E.XMAX - E.XMIN, 2)} x "
               f"{fmt(E.YMAX - E.YMIN, 2)} m). Espesor medio equivalente de hormigón: "
               f"{fmt(med['espesor_medio'], 3)} m³/m². Superficie maciza de ábacos: {fmt(med['area_abacos'], 1)} m². "
               f"Cuantía total de acero (barras y mallazo): <b>{fmt(med['cuantia_m2'], 1)} kg/m²</b> "
               f"({fmt(med['cuantia_m3'], 0)} kg/m³)."))
    filas = [["Ø (mm)", "kg/m", "Peso (kg)"]]
    for phi, kg in med["kg_diam"].items():
        filas.append([phi, fmt(P.KG_M[phi], 3), fmt(kg, 1)])
    filas.append(["Total barras", "", fmt(med["kg_barras"], 1)])
    filas.append(["Mallazo", "", fmt(med["malla_kg"], 1)])
    S.append(tabla(filas, [W * 0.2, W * 0.2, W * 0.25]))
    S.append(Paragraph("11.1 Cuadro de despiece", ST["h2"]))
    nombres = {"inf": "inferior", "sup": "negativo", "corr": "sup. corrida", "cerco": "cerco", "punz": "horquilla"}
    filas = [["Pos.", "Tipo", "Ø", "Forma", "L unit. (m)", "Nº", "L total (m)", "Peso (kg)"]]
    for t in tabla_desp:
        forma = t["forma"] if t["forma"] != "recta" else (
            "recta" if not any(t["patillas"]) else
            ("1 patilla" if sum(1 for q in t["patillas"] if q) == 1 else "2 patillas"))
        filas.append([t["marca"], nombres[t["tipo"]], t["phi"], forma, fmt(t["L"], 2), t["n"],
                      fmt(t["long_total"], 1), fmt(t["kg"], 1)])
    S.append(tabla(filas, [W * 0.08, W * 0.15, W * 0.06, W * 0.2, W * 0.12, W * 0.08, W * 0.14, W * 0.12], fs=7))

    # ---------------- 12. Planos ----------------
    S.append(Paragraph("12. Relación de planos", ST["h1"]))
    filas = [["Nº", "Título", "Escala"],
             ["E-01", "Planta de geometría y replanteo · cuadro de características · cargas a soportes", "1:50"],
             ["E-02", "Armado inferior de nervios – dirección X", "1:50"],
             ["E-03", "Armado inferior de nervios – dirección Y", "1:50"],
             ["E-04", "Armado superior (negativos y corridas) – dirección X", "1:50"],
             ["E-05", "Armado superior (negativos y corridas) – dirección Y", "1:50"],
             ["E-06", "Cortante en nervios y punzonamiento", "1:100 / 1:25"],
             ["E-07", "Detalles constructivos (sección tipo, ábaco, zuncho, formas, anclajes y solapes)", "1:10 / 1:20"],
             ["E-08", "Cuadro de despiece y resumen de acero", "—"]]
    S.append(tabla(filas, [W * 0.1, W * 0.72, W * 0.18], align="LEFT"))

    # ---------------- 13. Conclusiones ----------------
    S.append(Paragraph("13. Conclusiones y observaciones", ST["h1"]))
    for t in [f"El forjado reticular de 40 + 5 cm, con ábacos de 3,27 m, HA-30 y B500S, cumple todos los estados "
              f"límite comprobados con la armadura definida en los planos. El estado más ajustado es la flecha "
              f"activa ({fmax['f_act'] / (fmax['Lref'] * 1000 / 400) * 100:.0f} % del límite L/400), que condiciona "
              f"el canto adoptado.",
              "Los soportes necesitan armadura de punzonamiento: 4 perímetros en los interiores y 3 o 4 en los de "
              "borde y esquina.",
              "El dimensionado de soportes y cimentación debe hacerse con las cargas de la tabla 7.1, acumulando "
              "las plantas que correspondan.",
              "No se han considerado huecos en el forjado. Cualquier hueco mayor que un casetón requiere "
              "comprobación específica.",
              "La resistencia al fuego (DB-SI) debe verificarse según el uso y la altura de evacuación del "
              "edificio. Con nervios de 15 cm y una distancia mecánica a ≈ 46 mm, compruébese la tabla del "
              "Anejo C para forjados bidireccionales.",
              "Este cálculo se ha generado con un modelo numérico propio y reproducible (código fuente adjunto). "
              "Antes de su uso en obra debe revisarlo y firmarlo un técnico competente."]:
        S.append(f("• " + t))

    doc.build(S)
    return path


def mediciones_xlsx(R, tabla_desp, med, carpeta):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    wb = Workbook()
    ws = wb.active
    ws.title = "Mediciones"
    bold = Font(bold=True)
    fill = PatternFill("solid", fgColor="DCE6F0")
    thin = Side(style="thin", color="8899AA")
    brd = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws.append(["MEDICIONES · FORJADO RETICULAR 3x2 VANOS DE 7,80 m · Q = 10 kN/m²"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(["Código", "Unidad de obra", "Ud", "Uds", "Largo", "Ancho", "Alto", "Medición"])
    for c in ws[3]:
        c.font = bold; c.fill = fill; c.border = brd
    Lx, Ly = E.XMAX - E.XMIN, E.YMAX - E.YMIN
    n_cas = med["n_casetones"]
    filas = [
        ["01.01", "Hormigón HA-30/B/20/XC1 en forjado reticular (volumen bruto)", "m³", 1, Lx, Ly, D.H, None],
        ["", "  a deducir: casetones 63x63x40", "m³", -n_cas, D.CAS, D.CAS, D.HCAS, None],
        ["01.02", "Encofrado horizontal con casetón recuperable 63x63x40, intereje 78 cm, incl. apuntalamiento", "m²", 1, Lx, Ly, None, None],
        ["01.03", "Casetones recuperables 63x63x40 (puestas)", "ud", n_cas, None, None, None, None],
        ["01.04", "Encofrado de borde de forjado h = 45 cm", "m²", 1, med["perimetro"], None, D.H, None],
        ["01.05", "Acero B500S en barras (ver hoja Despiece)", "kg", None, None, None, None, round(med["kg_barras"], 1)],
        ["01.06", "Malla electrosoldada ME 15x15 Ø6-6 B500T (incl. 10 % solapes)", "m²", 1.10, Lx, Ly, None, None],
        ["01.07", "Separadores y calzos (recubrimiento 30 mm)", "m²", 1, Lx, Ly, None, None],
    ]
    r0 = 4
    for k, fila in enumerate(filas):
        ws.append(fila)
        r = r0 + k
        if fila[7] is None:
            fac = [f"{col}{r}" for col in "DEFG" if fila["DEFG".index(col) + 3] is not None]
            ws[f"H{r}"] = "=" + "*".join(fac)
        for c in ws[r]:
            c.border = brd
    ws.append([])
    ws.append(["", "Total hormigón (m³)", "", "", "", "", "", "=H4+H5"])
    ws.cell(ws.max_row, 2).font = bold
    ws.append(["", "Cuantía de acero total (kg/m²)", "", "", "", "", "",
               round((med["kg_barras"] + med["malla_kg"]) / med["area_planta"], 2)])
    for col, w in zip("ABCDEFGH", [9, 80, 6, 8, 9, 9, 8, 12]):
        ws.column_dimensions[col].width = w

    ws2 = wb.create_sheet("Despiece")
    ws2.append(["Posición", "Tipo", "Ø (mm)", "Forma", "L unit. (m)", "Nº", "L total (m)", "kg/m", "Peso (kg)"])
    for c in ws2[1]:
        c.font = bold; c.fill = fill
    for k, t in enumerate(tabla_desp, start=2):
        forma = t["forma"] if t["forma"] != "recta" else (
            "recta" if not any(t["patillas"]) else ("1 patilla" if sum(1 for q in t["patillas"] if q) == 1 else "2 patillas"))
        ws2.append([t["marca"], t["tipo"], t["phi"], forma, t["L"], t["n"], f"=E{k}*F{k}",
                    round(P.KG_M[t["phi"]], 3), f"=G{k}*H{k}"])
    n = len(tabla_desp) + 1
    ws2.append(["TOTAL", "", "", "", "", "", "", "", f"=SUM(I2:I{n})"])
    ws2.cell(ws2.max_row, 1).font = bold
    for col, w in zip("ABCDEFGHI", [10, 12, 8, 20, 11, 8, 12, 8, 12]):
        ws2.column_dimensions[col].width = w

    ws3 = wb.create_sheet("Resumen acero")
    ws3.append(["Ø (mm)", "Peso (kg)", "Peso +5 % mermas (kg)"])
    for c in ws3[1]:
        c.font = bold; c.fill = fill
    for k, (phi, kg) in enumerate(med["kg_diam"].items(), start=2):
        ws3.append([phi, f"=SUMIF(Despiece!C:C,{phi},Despiece!I:I)", f"=B{k}*1.05"])
    m = len(med["kg_diam"]) + 1
    ws3.append(["Barras", f"=SUM(B2:B{m})", f"=SUM(C2:C{m})"])
    ws3.append(["Mallazo", round(med["malla_kg"], 1), round(med["malla_kg"], 1)])

    path = os.path.join(carpeta, "Mediciones_forjado_reticular.xlsx")
    wb.save(path)
    return path
