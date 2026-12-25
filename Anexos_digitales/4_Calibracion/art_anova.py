# -*- coding: utf-8 -*-
"""
ANOVA CON TRANSFORMACIÓN DE RANGOS ALINEADOS (ART ANOVA) DEL DISEÑO FACTORIAL
=============================================================================

Prueba no paramétrica de los efectos principales Y de las interacciones del diseño
factorial 3³ de la calibración (Wobbrock, Findlater, Gergle y Higgins, 2011). Se usa
porque los residuos del ANOVA no son normales; a diferencia de las pruebas por factor,
evalúa también las interacciones.

Procedimiento, para cada efecto (factor, interacción doble o triple):
  1. Residuo de cada corrida: tardanza menos la media de su celda (combinación).
  2. Respuesta alineada: residuo + estimación del efecto (con las medias marginales).
  3. Rangos de la respuesta alineada (empates con el rango promedio).
  4. ANOVA factorial completo sobre esos rangos; solo se lee la fila del efecto.
Comprobación: en la respuesta alineada para un efecto, los demás efectos deben ser
prácticamente cero; el programa lo verifica.

Uso (desde la carpeta principal del proyecto):
  python fase2/art_anova.py [respuesta]          respuesta: suma_T (defecto) o Cmax
Salida: fase2/salida_calibracion/art_anova.csv (o art_anova_Cmax.csv)
"""
import os
import sys
import itertools

import numpy as np
import pandas as pd
from scipy import stats

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida_calibracion')
FACTORES = ['poblacion', 'prob_cruce', 'prob_mutacion']
NOMBRE = {'poblacion': 'Población', 'prob_cruce': 'Prob. de cruce', 'prob_mutacion': 'Prob. de mutación'}


def efectos(df, y):
    """Estimación de cada efecto en cada corrida (diseño balanceado, por medias)."""
    mu = df[y].mean()
    m = {}
    for k in range(1, len(FACTORES) + 1):
        for comb in itertools.combinations(FACTORES, k):
            m[comb] = df.groupby(list(comb))[y].transform('mean')
    est = {}
    for k in range(1, len(FACTORES) + 1):
        for comb in itertools.combinations(FACTORES, k):
            # inclusión-exclusión: efecto = Σ (−1)^(k−|s|) · media marginal de s
            e = pd.Series(0.0, index=df.index)
            for r in range(0, k + 1):
                for sub in itertools.combinations(comb, r):
                    signo = (-1) ** (k - r)
                    e += signo * (m[sub] if sub else mu)
            est[comb] = e
    return est, df[y] - m[tuple(FACTORES)]


def anova_completo(df, y):
    """ANOVA factorial completo y balanceado: SC, gl de cada efecto y del error."""
    est, resid = efectos(df, y)
    filas = {comb: ((e ** 2).sum(), int(np.prod([df[f].nunique() - 1 for f in comb])))
             for comb, e in est.items()}
    sc_err = (resid ** 2).sum()
    gl_err = len(df) - int(np.prod([df[f].nunique() for f in FACTORES]))
    return filas, sc_err, gl_err


def nombre(comb):
    return ' × '.join(NOMBRE[f] for f in comb)


def art_anova(df, y):
    est, resid = efectos(df, y)
    salida = []
    for comb, e in est.items():
        alineada = resid + e
        # comprobación: en la respuesta alineada, los demás efectos deben ser ~0
        d2 = df.assign(_a=alineada)
        otros, _, _ = anova_completo(d2, '_a')
        resto = max(sc for c, (sc, _) in otros.items() if c != comb)
        assert resto < 1e-6 * max(1.0, (alineada ** 2).sum()), f'alineación incorrecta en {comb}'
        d2['_r'] = alineada.rank(method='average')
        filas, sc_err, gl_err = anova_completo(d2, '_r')
        sc, gl = filas[comb]
        F = (sc / gl) / (sc_err / gl_err)
        p = stats.f.sf(F, gl, gl_err)
        salida.append({'Efecto': nombre(comb), 'gl': gl, 'gl error': gl_err, 'F': F, 'valor p': p})
    return pd.DataFrame(salida)


def main(y='suma_T'):
    df = pd.read_csv(os.path.join(DIR, 'corridas_diseno.csv'))
    if df.groupby(FACTORES).size().nunique() != 1:
        raise ValueError('El diseño no está balanceado.')
    tabla = art_anova(df, y)
    ruta = os.path.join(DIR, 'art_anova.csv' if y == 'suma_T' else f'art_anova_{y}.csv')
    tabla.to_csv(ruta, index=False, encoding='utf-8-sig')
    with pd.option_context('display.float_format', lambda v: f'{v:.4g}'):
        print(f'ART ANOVA sobre {y} ({len(df)} corridas)')
        print(tabla.to_string(index=False))
    print('Guardado en', ruta)
    return tabla


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'suma_T')
