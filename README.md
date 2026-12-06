# Forjado reticular 3×2 vanos de 7,80 m – sobrecarga de uso 10 kN/m²

Cálculo completo de un forjado reticular según el **Código Estructural (RD 470/2021, Anejo 19)** y el **CTE DB-SE / DB-SE-AE**.

## Entregables (`salida/`)

| Archivo | Contenido |
|---|---|
| `Memoria_calculo_forjado_reticular.pdf` | Memoria de cálculo: hipótesis, modelo, ELU, ELS, mediciones y relación de planos |
| `Mediciones_forjado_reticular.xlsx` | Mediciones con fórmulas, despiece y resumen de acero por diámetro |
| `planos/Planos_forjado_reticular.pdf` | 8 láminas A1 (E-01 a E-08) |
| `planos/E-0X.dxf` | Las mismas láminas en DXF (modelo en metros, escala 1:50) |

## Solución adoptada

- Forjado reticular de **40 + 5 = 45 cm**, casetón recuperable de 63×63×40 cm, nervios de 15 cm e intereje de 0,78 m (10 interejes por vano, con un nervio sobre cada eje de soportes).
- Ábacos de 3,27 × 3,27 m y zuncho perimetral de 40 × 45 cm.
- HA-30/B/20/XC1, acero B500S y mallazo ME 15×15 Ø6 B500T. Recubrimiento de 30 mm.
- Soportes supuestos: 60×60 los interiores y 45×45 los de borde y esquina, con una altura de planta de 3,50 m.

## Método

Análisis con un emparrillado de 651 nudos y 1250 barras, con sección en T en los nervios y maciza en ábacos y zuncho. La alternancia de sobrecargas es exacta: envolvente de las 64 combinaciones de recuadros cargados. Se comprueba:

- flexión y longitud de los negativos con la regla del diagrama decalado;
- cortante en nervios;
- punzonamiento, con armadura en perímetros;
- flechas con rigidez fisurada y fluencia;
- abertura de fisura por cálculo directo.

## Reproducir

```bash
pip install numpy scipy matplotlib reportlab ezdxf openpyxl
python3 generar.py
```

Los datos de partida están en `forjado/datos.py`.

> Documento generado por cálculo automático. Antes de su uso en obra debe revisarlo y firmarlo un técnico competente.

---

# Steel Frame: modulación y cálculo (`steel_frame/`)

App web sin dependencias (abrir `steel_frame/index.html` en el navegador):

- **Modulación**: alzado a escala del panel con montantes, jambas, dinteles, montantes cortos, antepechos y bloqueos; despiece con cortes, metros y kg por perfil; placas y tornillería estimadas.
- **Cálculo** (EN 1993-1-3 / 1-5, CTE DB-SE-AE): montantes y jambas a compresión + viento (secciones eficaces, abolladura distorsional, pandeo por flexión, torsión y flexo-torsión), dinteles y viguetas de forjado (flexión, vuelco, cortante, abolladura del alma en apoyos, flecha, frecuencia propia). Botón para optimizar perfiles e informe copiable.
- **Edificio 3D**: planta de muros por ejes con sus huecos, de 1 a 4 plantas. Genera los muros de cada planta (encuentros de esquina y en T), los forjados y la cubierta con viguetas, y hace la bajada de cargas por ancho tributario. Comprueba montantes, jambas y dinteles de cada muro en cada planta y las viguetas de cada nivel. Visor 3D (three.js desde cdnjs) con color por pieza o por aprovechamiento, despiece del edificio y optimización de perfiles.
- **Perfiles**: catálogo C/U con propiedades brutas y eficaces, dibujo de la sección eficaz y perfiles propios.

`node steel_frame/test_engine.js` contrasta las propiedades de sección con las fórmulas cerradas.
