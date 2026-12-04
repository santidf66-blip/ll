"""Genera memoria, mediciones y planos del forjado reticular.

Uso:  python3 generar.py   (salidas en ./salida)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from forjado import calculo as C, despiece as P, planos as PL, memoria as M


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
    os.makedirs(out, exist_ok=True)
    R = C.ejecutar()
    grupos = P.despiece(R)
    tabla = P.marcas(grupos)
    med = P.mediciones(R, grupos, tabla)
    mem = M.memoria(R, grupos, tabla, med, out)
    xls = M.mediciones_xlsx(R, tabla, med, out)
    pdf, dxfs = PL.generar(R, grupos, tabla, med, os.path.join(out, "planos"))
    print("Memoria:", mem)
    print("Mediciones:", xls)
    print("Planos:", pdf)
    for d in dxfs:
        print("  ", d)


if __name__ == "__main__":
    main()
