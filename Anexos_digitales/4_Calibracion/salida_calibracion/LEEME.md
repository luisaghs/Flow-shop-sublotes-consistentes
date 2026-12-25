# Resultados de la calibración del algoritmo genético

Todos los archivos de esta carpeta los genera el código; ninguno se edita a mano.

| Paso | Comando (desde la carpeta Anexos_digitales) | Tiempo aproximado |
|---|---|---|
| 0. Reglas de despacho según el número de sublotes (Tabla 9) | `python 4_Calibracion/reglas_por_sublotes.py 2_Modelo/final_sc_hfsagls_S2_4.py 1_Datos/BD_HFS.xlsx` | segundos |
| 1. Diseño factorial 3³ × 5 réplicas (135 corridas) | `python 4_Calibracion/calibracion_ag.py diseno 2_Modelo/final_sc_hfsagls_S2_4.py 1_Datos/BD_HFS.xlsx --instancia real` | 1 h con 4 procesos (3,9 h en uno solo) |
| 2. Criterio de parada (50 y 100 generaciones sin mejora, 20 corridas) | `python 4_Calibracion/calibracion_ag.py parada 2_Modelo/final_sc_hfsagls_S2_4.py 1_Datos/BD_HFS.xlsx --instancia real --config 150,0.9,0.5` | 35 min con 4 procesos (2 h en uno solo) |
| 3. Análisis (ANOVA, pruebas, figuras, informe) | `python 4_Calibracion/calibracion_ag.py analizar` | segundos |
| 4. ANOVA en Excel con fórmulas | `python 4_Calibracion/anova_excel.py` | segundos |
| 5. ANOVA con rangos alineados (ART), no paramétrico con interacciones | `python 4_Calibracion/art_anova.py` | segundos |
| 6. Análisis del makespan (ANOVA, supuestos, Kruskal-Wallis y ART) | `python 4_Calibracion/analisis_makespan.py` | segundos |
| 7. Robustez en diez carteras nuevas (7 combinaciones × 10 carteras × 3 réplicas = 210 corridas; resultados en `salida_robustez/`) | `python 4_Calibracion/robustez_calibracion.py generar 2_Modelo/final_sc_hfsagls_S2_4.py 1_Datos/BD_HFS.xlsx`, luego `correr` con los mismos argumentos y `analizar` | 1 h con 4 procesos |

Los pasos 1 y 2 ejecutan el análisis al terminar. Cada corrida usa una semilla fija
(diseño: 1001 a 1005; parada: 1101 a 1110), por lo que al repetirlas se obtienen los
mismos resultados; solo cambia el tiempo de cómputo.

## Resultados (respaldan el documento)

| Archivo | Contenido |
|---|---|
| `reglas_por_sublotes.csv` | Tardanza total, órdenes tardías, tardanza máxima y makespan de FIFO, EDD, CR, SPT y LPT con 1, 2, 5, 10, 15 y 20 sublotes iguales por orden (Tabla 9). |
| `corridas_diseno.csv` | Las 135 corridas del diseño factorial: parámetros, semilla, ΣTj, Cmax, órdenes tardías, generaciones y tiempo. |
| `resumen_combinaciones.csv` | Promedio y desviación de las 5 réplicas de cada una de las 27 combinaciones. |
| `anova.csv` | Tabla ANOVA de la tardanza total (efectos principales e interacciones dobles). |
| `anova_calibracion_excel.xlsx` | El mismo ANOVA calculado con fórmulas de Excel a partir de las 135 corridas. |
| `art_anova.csv` | ANOVA con transformación de rangos alineados (Wobbrock et al., 2011): F y valor p de cada factor, de cada interacción doble y de la triple, sin suponer normalidad. |
| `anova_Cmax.csv`, `pruebas_Cmax.csv`, `art_anova_Cmax.csv`, `resumen_combinaciones_Cmax.csv` | El mismo análisis sobre el makespan: ANOVA, Shapiro-Wilk, Levene, Kruskal-Wallis, ART y la posición de cada combinación por makespan. |
| `efectos_principales.png` | Gráfico de medias de cada factor con intervalos LSD al 95 %. |
| `interacciones.png` | Gráficos de las interacciones dobles. |
| `corridas_parada.csv` | Las 20 corridas del experimento del criterio de parada. |
| `resumen_parada.csv` | Promedios de cada criterio de parada. |
| `informe_calibracion.md` | Informe completo: tablas, ANOVA, Shapiro-Wilk, Levene, Kruskal-Wallis, Wilcoxon y decisiones. |
| `decisiones.json` | Las decisiones en formato de datos (las lee el generador del documento). |
