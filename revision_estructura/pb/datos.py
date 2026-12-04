"""Datos de partida del forjado reticular (unidades: m, kN, MPa salvo indicación)."""
import numpy as np, os
ABACO_ENV=float(os.environ.get("ABACO","1.60"))
Q_ENV=float(os.environ.get("QUSO","10"))

# --- Geometría en planta ---------------------------------------------------
NX, NY = 3, 3                # vanos en X y en Y
L = 7.80                     # luz entre ejes (ambas direcciones)
XS = np.arange(NX + 1) * L   # ejes de soportes en X (0 .. 23.40)
YS = np.arange(NY + 1) * L   # ejes de soportes en Y (0 .. 15.60)
VUELO = 0.325                # borde de forjado medido desde eje de soportes de fachada
H_PLANTA = 3.90              # altura libre entre plantas (pilares sup. e inf.)

# --- Sección del forjado ----------------------------------------------------
H = 0.35                     # canto total (40 + 5)
HC = 0.05                    # capa de compresión
HCAS = H - HC                # altura casetón (0.40)
INTEREJE = 0.78              # 7.80 / 10 -> nervios sobre ejes de soportes
BN = 0.16                    # ancho de nervio
CAS = INTEREJE - BN          # lado del casetón (0.63)
N_INT = int(round(L / INTEREJE))   # 10 interejes por vano
ABACO = ABACO_ENV                # semilado del ábaco desde el eje del soporte (2 casetones)
ZUNCHO = VUELO + BN / 2      # ancho zuncho perimetral (0.40)

# --- Soportes (b x b) -------------------------------------------------------
B_INT = 0.40                 # soportes interiores
B_BOR = 0.35                 # soportes de borde y esquina

def ancho_soporte(i, j):
    interior = 0 < i < NX and 0 < j < NY
    return B_INT if interior else B_BOR

def tipo_soporte(i, j):
    bx = i in (0, NX); by = j in (0, NY)
    if bx and by: return "esquina"
    if bx or by: return "borde"
    return "interior"

def nombre_soporte(i, j):
    return f"P{j * (NX + 1) + i + 1}"

# --- Acciones (CTE DB-SE-AE) ------------------------------------------------
GAMMA_HA = 25.0              # kN/m3
G_PAV = 1.50                 # pavimento + solera de regularización
G_TAB = 1.00                 # tabiquería
G_INST = 0.00                # falso techo + instalaciones colgadas
G2 = G_PAV + G_TAB + G_INST  # carga muerta
Q = Q_ENV                     # sobrecarga de uso (dato)
PSI0, PSI1, PSI2 = 0.7, 0.7, 0.6   # CTE DB-SE Tabla 4.2 (zonas de almacén, hipótesis del lado de la seguridad)
GG, GQ = 1.35, 1.50          # coeficientes parciales ELU

# --- Materiales (Código Estructural, Anejo 19) ------------------------------
FCK = 25.0; GC = 1.5; FCD = FCK / GC
FYK = 500.0; GS = 1.15; FYD = FYK / GS
FCM = FCK + 8
FCTM = 0.30 * FCK ** (2 / 3)
FCTK = 0.7 * FCTM
FCTD = FCTK / GC
ECM = 22000 * (FCM / 10) ** 0.3
ES = 200000.0
NU = 0.2
GMOD = ECM / (2 * (1 + NU))
REC = 0.030                  # recubrimiento nominal (XC1, cmin=15 + Δc=10 -> 25; se adopta 30 por fuego)
# cantos útiles adoptados (capas cruzadas)
D_INF = {"x": 0.310, "y": 0.290}
D_SUP = {"x": 0.310, "y": 0.290}

RHO_PUNZ = 0.0075            # cuantía mínima de armadura superior en la banda de punzonamiento
FACTOR_TORSION_ELU = 0.20    # rigidez a torsión reducida (fisuración) en el análisis ELU
