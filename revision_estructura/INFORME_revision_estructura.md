# Revisión de la estructura — `ESTRUCTURA_CC_2026-12-04_V3.dwg`

Fecha: 04/12/2026 · Normativa: Código Estructural (Anejo 19), CTE DB-SE, DB-SE-AE y DB-SI.

## 1. Alcance y método

El DWG es la salida de planos de CYPECAD: cimentación por losa, sótano, planta baja, planta alta, cubierta y castillete. Tiene 93 pilares y forjado reticular de 35 cm (30+5, intereje 76 cm, nervio de 16 cm, bloque de hormigón perdido). No se dispone de listados de cálculo, así que la revisión se ha hecho así:

1. **Lectura del DWG.** Se han extraído geometría y textos (cuadro de pilares, armado de forjados, tablas de escaleras, notas y cuadro de características).
2. **Cálculo propio independiente.** Emparrillado de nervios del forjado con alternancia de sobrecargas, flechas con fisuración y fluencia, punzonamiento y cortante. Se ha completado con un tanteo de axiles de pilares por áreas tributarias.

> **Escala de los planos.** Los planos de CYPE están dibujados a escala 1:1,5 respecto a metros: el intereje de 76 cm aparece como 0,507 unidades y los pilares de 40 cm como 0,267 unidades. **Las luces reales entre pilares son de 7,80 m.** Las cifras de la primera respuesta (luces de 5,2 m) eran erróneas y quedan sustituidas por este informe.

### Hipótesis de carga

| | Planta baja | Planta alta | Cubierta (no transitable) |
|---|---|---|---|
| Peso propio del reticular 35 (con bloque de hormigón) | ≈ 5,1 kN/m² | ≈ 5,1 kN/m² | ≈ 5,1 kN/m² |
| Cargas muertas | 2,5 kN/m² (pavimento 1,5 + tabiquería 1,0) | 2,5 kN/m² (+2,0 en zonas de relleno de 10 cm) | 2,5 kN/m² |
| Sobrecarga de uso | **10 kN/m²** | **5 kN/m²** | 1 kN/m² (G1) / nieve |
| Coeficientes ψ (categoría C) | 0,7 / 0,7 / 0,6 | 0,7 / 0,7 / 0,6 | — |

Materiales: HA-25 y B500S, según los planos. Resistencia al fuego exigida: R120 en sótano y R90 en el resto.

## 2. Resumen de fallos

| Nº | Elemento | Fallo | Gravedad |
|---|---|---|---|
| 1 | Forjado de planta baja (q = 10) | **Punzonamiento en la cara del pilar: vEd > vRd,max** en los pilares interiores de 40×40 y en los de 30×30 o 35×35 de la zona diagonal | **Alta**: no se resuelve con armadura de punzonamiento |
| 2 | Forjado de planta baja | **Flechas activas** del 134–150 % del límite L/400 en los paños junto a borde o muro; ≈ 100 % en paños interiores | **Alta** |
| 3 | Forjado de planta baja | Armadura positiva dibujada insuficiente: la suma por vano da ≈ 110–117 % de demanda; en los nervios junto a la línea de pilares, hasta ≈ 170 % | **Alta** |
| 4 | Pilares añadidos (P89–P93) | Añadidos después del primer cálculo; P89 nace sobre la planta baja con 16Ø20 y cercos cada 6 cm; P90–P93 sobre vigas de planta alta | **Alta**: hay que recalcular el conjunto |
| 5 | Planos de planta baja | El plano de replanteo indica base 1Ø16, pero los planos de armado indican base 1Ø20. Los planos no están actualizados de forma coherente | Media |
| 6 | Juntas de dilatación | Bloques de ≈ 50 × 50 m y ≈ 21 × 62 m, por encima de los 40 m del DB-SE-AE 3.4.1, sin evidencia de que se haya calculado la acción térmica | Media-alta |
| 7 | Escaleras | Sobrecarga de 3 kN/m², inferior a la de las zonas a las que sirven (5 y 10 kN/m²) | Media |
| 8 | Escaleras | Alturas incoherentes con las cotas de planta | Media |
| 9 | Fuego R120, techo del sótano | Recubrimiento sin definir: con 3,0 cm, a_m = 40 mm, menor que los 45 mm exigidos al nervio de 16 cm | Media |
| 10 | Pilares | P49 y P47 tienen un axil cercano al 85–87 % de su capacidad a compresión centrada; P16 lleva cercos cada 5 cm en toda la altura | Media |
| 11 | Vigas de cimentación 40×60 | Cercos Ø16 cada 5–8 cm: están al límite de compresión de bielas | Media |
| 12 | Cuadro de características | Elementos exteriores en HA-30 XS1 (ambiente marino), pero todos los planos indican HA-25 | Media |

## 3. Detalle

### 3.1 Punzonamiento en planta baja (fallo 1)

Comprobación en el perímetro del pilar u₀ (Anejo 19, 6.4.5(3)):

- vRd,max = 0,4·ν·fcd = 0,4 · 0,54 · 16,67 = **3,60 MPa**
- vEd = β·VEd / (u₀·d), con β = 1,15 y d ≈ 0,30 m

| Caso | VEd (kN) | vEd (MPa) | vEd / vRd,max |
|---|---|---|---|
| Modelo, primer pilar interior de 40×40, ábaco de 3,4 a 4,8 m | 1.920–2.050 | 4,60–4,92 | **128–137 %** |
| Área tributaria sin efecto de continuidad: P68 (30×30) | 1.328 | 4,24 | **118 %** |
| Ídem, P58 (30×30) | 1.280 | 4,09 | **114 %** |
| Ídem, P47 (30×30) | 1.153 | 3,68 | **102 %** |
| Ídem, P49 (35×35) y P40 (40×40) | ≈ 1.300–1.470 | 3,53–3,54 | 98 % (con continuidad, > 100 %) |
| Ídem, resto de pilares interiores de 40×40 (P30–P33, P36, P37, P39, P41, P44, P45, P54, P55, P62, P72) | 1.270–1.420 | 3,0–3,4 | 85–95 % (con continuidad ×1,1–1,25: **95–120 %**) |

Las crucetas o la armadura de punzonamiento no aumentan vRd,max. Soluciones posibles:

- aumentar la sección de los pilares interiores a ≥ 55×55 (ese pilar daría ≈ 3,4 MPa);
- aumentar el canto del forjado;
- poner capiteles o ábacos descolgados;
- subir el hormigón a HA-35 o HA-40.

(Con el límite de la EHE-08, 0,5·f1cd = 5,0 MPa, sí cumplirían. Conviene confirmar con qué norma se calculó en CYPE: el cuadro de características indica Código Estructural.)

En la planta alta (q = 5 kN/m²), el primer pilar interior da 3,41 MPa, el 95 % del límite: cumple, pero muy ajustado.

### 3.2 Flechas en planta baja (fallo 2)

El modelo considera un recuadro de 3×3 vanos de 7,80 m, con muros en el perímetro y ábacos de 3,4 a 4,8 m. La armadura del modelo es la estrictamente necesaria; la dibujada es menor, así que en la realidad la flecha sería mayor.

| Zona | f activa | Límite L/400 | f total | Límite L/300 |
|---|---|---|---|---|
| Eje entre pilares, paño junto a muro | 26–29 mm | 19,5 mm | 29–32 mm | 26 mm |
| Eje entre pilares, paño interior | 18,6–21,2 mm | 19,5 mm | 20–22 mm | 26 mm |
| Centro del recuadro (diagonal de 11 m), paño de borde | 28–31 mm | 27,6 mm | ≈ 32 mm | 37 mm |

Resultado: **no cumple con 35 cm** para 10 kN/m² y luces de 7,80 m. Con las mismas luces y la misma sobrecarga, un reticular de 45 cm queda justo en el límite (≈ 99 %).

En la planta alta, con 5 kN/m², los paños de borde también superan el límite (124–128 %).

### 3.3 Armadura positiva dibujada en planta baja (fallo 3)

Se ha reconstruido la armadura inferior de los nervios a partir de los grupos de refuerzo dibujados (R.I. con sus marcas de nervios iguales). Resultado en el vano tipo entre las filas de pilares P30–P33 y P39–P41:

- **Capacidad dibujada:** suma de MRd⁺ en los 10 nervios del vano = 459–495 kNm.
- **Demanda del modelo:** 538 kNm, es decir, un 109–117 % de la capacidad.

Reparto por nervio:
- Nervios a 0,6–1,3 m de la línea de pilares: el modelo pide 61–72 kNm; dibujados solo con la base 1Ø20, MRd ≈ 42 kNm.
- Nervios del centro del vano: piden ≈ 31–47 kNm frente a 42–56 kNm disponibles.

Para negativos y cortante en nervios:
- La lectura de los refuerzos superiores no es fiable por el solape de grupos en el dibujo, así que no se valora.
- En la salida de los ábacos, el cortante es VEd ≈ 50–85 kN por nervio frente a VRd,c ≈ 26–38 kN. Hacen falta cercos o espirales en prácticamente todos los nervios que llegan a los ábacos interiores. El DWG solo incluye el detalle genérico de CYPE; no se ve dónde se colocan.

### 3.4 Pilares añadidos después del cálculo (fallo 4)

Los pilares con numeración más alta, P89 a P93, son los añadidos. El DWG incluye además la nota "pilares que no estaban en tu estructura" con su superposición.

| Pilar | Situación | Observación |
|---|---|---|
| **P89** | Nace sobre la planta baja, apoyado en la viga P17–P29 | 40×40 con **16Ø20 (3,1 %)** y cercos Ø6 cada 6 cm en toda la altura. Está a 1,3 m de P29, que termina en planta alta |
| **P90** | Nace sobre la viga de borde de la junta de dilatación en planta alta | — |
| **P91** | Nace sobre la viga diagonal P76–P80 en planta alta | — |
| **P92 = P93** | Nacen sobre la viga de planta alta, a la altura de P82 | — |

Hay que confirmar que **el modelo completo se recalculó tras añadirlos**: forjados, vigas de apeo, punzonamiento y cimentación. La incoherencia de la base de armado de planta baja (1Ø16 en replanteo, 1Ø20 en armado) apunta a que no todos los planos proceden del mismo cálculo.

### 3.5 Juntas de dilatación (fallo 6)

La junta que hay (pilares dobles P9/P10, P22/P23… hasta P74/P75) divide el edificio en dos bloques:
- bloque izquierdo de ≈ 50 × 50 m;
- ala derecha de ≈ 21 × 62 m.

Los dos superan los 40 m del DB-SE-AE 3.4.1. Hay que calcular la acción térmica (y la retracción) o añadir juntas.

### 3.6 Escaleras (fallos 7 y 8)

- **Sobrecarga:** todas tienen 3 kN/m². Si sirven zonas de categoría C, deben llevar al menos la carga de la zona servida: 5 kN/m² (y 10 kN/m² si dan servicio a la planta baja de 10).
- **Alturas:** no cuadran con las cotas de planta (cimentación +11,10, planta baja +14,40, planta alta +18,75 / +18,85):
  - sótano–planta baja: la tabla dice 4,03 m y entre cotas hay 3,30 m;
  - planta baja–planta alta: la tabla dice 4,95 m, pero 25 × 0,17 = 4,25 m, y entre cotas hay 4,35–4,45 m;
  - planta alta–cubierta: 4,42 m.

### 3.7 Fuego (fallo 9)

Valores del DB-SI, Anejo C, y de la UNE-EN 1992-1-2 a la que remite:

- **Forjado reticular del techo del sótano (REI 120):** con nervio b = 160 mm se exige a_m ≥ 45 mm.
  - Con el recubrimiento geométrico de 3,0 cm que figura en las tablas de CYPE: a_m = 30 + 20/2 = 40 mm → **no cumple**.
  - Con los 4,5 cm del detalle de CYPE: a_m = 55 mm → cumple.
  - La nota del plano dice "recub = 5 cm (si enfoscar) RF 120". Hay que unificarlo.
  - Comprobar también el espesor mínimo de losa (h_s) por la función separadora (EI).
- **Pilares del sótano (R120):** b_min = 250 mm y a_m = 40 mm. Los pilares de 25×25 cumplen justo. En planta, R90 con nervios y pilares cumple.

### 3.8 Otros

- **Pilares (fallo 10):** cumplen las reglas de cercos (diámetro y separación) y la cuantía máxima.
  - P11 (sótano) tiene 0,37 %: cumple el mínimo del 0,2 % del Anejo 19.
  - P49 (35×35, 1,0 %) y P47 (30×30) tienen axiles de cálculo de 2.214 y 1.949 kN, el 87 % y el 86 % de su capacidad a compresión centrada. Con la excentricidad mínima y los momentos del forjado de 7,80 m, conviene comprobarlos a flexocompresión.
  - P16 (sótano), con cercos cada 5 cm en toda la altura, indica un cortante muy alto (pilar corto o empuje del terreno).
- **Vigas de cimentación 40×60 (fallo 11):** cercos Ø16 cada 5–8 cm. Están al límite de compresión oblicua; conviene ensancharlas.
- **Cuadro de características (fallo 12):** el HA-30-F-15-XS1 para elementos exteriores no se refleja en ningún plano.
- **Sección de P16:** pasa de 50×30 a 40×40 entre planta alta y cubierta. Hay que detallar el cambio de sección.

## 4. Datos pendientes para cerrar la revisión

1. Norma con la que se calculó en CYPE (Código Estructural o EHE-08) y si el cálculo es posterior a añadir P89–P93.
2. Cargas muertas reales por planta: pavimento, tabiquería, rellenos y fachada.
3. Emplazamiento: viento, nieve, sismo y distancia al mar (clase XS).
4. Estudio geotécnico, para la losa de 60 cm, las vigas de cimentación y los muros.
5. Cotas reales de planta y geometría definitiva de las escaleras.

## 5. Limitaciones

- La comprobación de flexión, cortante y flechas del forjado se ha hecho con un modelo regular de 3×3 vanos de 7,80 m, representativo de la planta baja. No es un modelo de la planta completa.
- La armadura dibujada se ha reconstruido de forma automática a partir del DWG. Los negativos no se han podido valorar de forma fiable.
- Los axiles de los pilares son estimaciones por áreas tributarias, sin momentos.
- Los fallos 1, 2 y 6 no dependen de la lectura de armaduras. Por sí solos justifican revisar el canto del forjado y la sección de los pilares interiores de la planta baja.

## Anexo: archivos

- `pb/`: modelo de emparrillado (variante del calculado en `forjado/`). Datos de planta baja: h = 0,35, HA-25, q = 10, pilares interiores de 40×40.
- `run.py`, `sum.py`: ejecución y resumen. Ejemplo: `MUROS=1 ABACO=1.98 QUSO=10 python3 run.py`.
- `herramientas/`: scripts de extracción del DWG, que necesitan el volcado JSON de LibreDWG.
- `planta_baja_CYPE.png`: planta baja extraída del DWG (coordenadas de dibujo; × 1,5 = metros).
