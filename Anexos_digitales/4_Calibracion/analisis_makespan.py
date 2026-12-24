# -*- coding: utf-8 -*-
"""
ANÁLISIS DEL MAKESPAN EN EL DISEÑO FACTORIAL DE LA CALIBRACIÓN
=============================================================================

Repite sobre el makespan (Cmax) el análisis que el documento hace sobre la tardanza
total, con las mismas 135 corridas del diseño factorial 3³ (no se corre nada nuevo):
  * ANOVA con efectos principales e interacciones dobles (como la Tabla 11).
  * Supuestos: Shapiro-Wilk sobre los residuos y Levene por factor.
  * Kruskal-Wallis por factor y ANOVA con rangos alineados (ART), que no suponen
    normalidad; el ART evalúa también las interacciones.
  * Posición de cada combinación según el makespan promedio.

Uso (desde la carpeta principal del proyecto):  python fase2/analisis_makespan.py
Salida en fase2/salida_calibracion/: anova_Cmax.csv, art_anova_Cmax.csv,
pruebas_Cmax.csv y resumen_combinaciones_Cmax.csv
"""
import os
import sys

import pandas as pd
from scipy import stats

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import calibracion_ag as CAL      # noqa: E402  (ANOVA balanceado del diseño)
import art_anova as ART           # noqa: E402

DIR = os.path.join(AQUI, 'salida_calibracion')
Y = 'Cmax'


def main():
    df = pd.read_csv(os.path.join(DIR, 'corridas_diseno.csv'))
    fac = list(CAL.FACTORES)

    tabla, mse, gl_err, residuos = CAL.anova_balanceado(df, fac, y=Y)
    tabla.to_csv(os.path.join(DIR, 'anova_Cmax.csv'), index=False, encoding='utf-8-sig')

    pruebas = [{'Prueba': 'Shapiro-Wilk (residuos)', 'Factor': '', 'Estadístico': stats.shapiro(residuos).statistic,
                'valor p': stats.shapiro(residuos).pvalue}]
    for f in fac:
        grupos = [g[Y].values for _, g in df.groupby(f)]
        lev, kw = stats.levene(*grupos), stats.kruskal(*grupos)
        pruebas.append({'Prueba': 'Levene', 'Factor': CAL.NOMBRE_FACTOR[f], 'Estadístico': lev.statistic,
                        'valor p': lev.pvalue})
        pruebas.append({'Prueba': 'Kruskal-Wallis', 'Factor': CAL.NOMBRE_FACTOR[f], 'Estadístico': kw.statistic,
                        'valor p': kw.pvalue})
    pruebas = pd.DataFrame(pruebas)
    pruebas.to_csv(os.path.join(DIR, 'pruebas_Cmax.csv'), index=False, encoding='utf-8-sig')

    art = ART.art_anova(df, Y)
    art.to_csv(os.path.join(DIR, 'art_anova_Cmax.csv'), index=False, encoding='utf-8-sig')

    res = (df.groupby(fac).agg(C_prom=(Y, 'mean'), C_desv=(Y, 'std'), T_prom=('suma_T', 'mean'))
           .reset_index().sort_values('C_prom').reset_index(drop=True))
    res.insert(0, 'Posición por Cmax', range(1, len(res) + 1))
    res.to_csv(os.path.join(DIR, 'resumen_combinaciones_Cmax.csv'), index=False, encoding='utf-8-sig')

    with pd.option_context('display.float_format', lambda v: f'{v:.4g}', 'display.width', 140):
        print('ANOVA del makespan (efectos principales e interacciones dobles)')
        print(tabla.to_string(index=False))
        print('\nSupuestos y Kruskal-Wallis')
        print(pruebas.to_string(index=False))
        print('\nART ANOVA del makespan')
        print(art.to_string(index=False))
        print('\nCombinaciones ordenadas por makespan promedio (10 primeras)')
        print(res.head(10).to_string(index=False))
        print('\nCorrelación entre tardanza y makespan de las corridas (Spearman):',
              stats.spearmanr(df['suma_T'], df[Y]))


if __name__ == '__main__':
    main()
