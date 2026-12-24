# -*- coding: utf-8 -*-
"""
ROBUSTEZ DE LA CALIBRACIÓN EN CARTERAS DE ÓRDENES NUEVAS (FUERA DE MUESTRA)
=============================================================================

La calibración (calibracion_ag.py) eligió los parámetros con la cartera del caso
de estudio. Para comprobar que la elección no depende de esa cartera, este
programa evalúa siete combinaciones de parámetros en diez carteras nuevas que no
se usaron para calibrar:

  * Planta: la del caso de estudio (etapas, máquinas, tiempos estándar por
    referencia y alistamiento de 4,98 min), leída de BD_HFS.xlsx.
  * Carteras: 10 órdenes cada una. Referencia sorteada entre las 7 del catálogo,
    cantidad entera uniforme entre 210 y 768 docenas (rango del caso), liberación
    al inicio de un día de las tres primeras semanas (la primera orden en 0) y
    ventana de entrega d_j − r_j uniforme entre 266 y 554 h (rango del caso).
  * Dificultad: las ventanas se escalan con un factor común hasta que la regla
    EDD con 10 sublotes deja la tardanza objetivo: ≈ 99 h en las carteras
    «similares» (la que deja EDD en el caso de estudio) y ≈ 300 h en las
    «exigentes». Las fechas se redondean al final de un día laboral.
  * Combinaciones: las 5 mejores de la calibración y dos intermedias (puestos 14
    y 21 de 27) como control.
  * Corridas: 3 réplicas por cartera (semillas 4001–4003, nuevas) con el mismo
    esfuerzo de la calibración: 30.000 cromosomas por corrida (generaciones =
    30.000 / población, sin parada anticipada) y la misma semilla de población
    (la mejor regla de despacho).

Análisis: en cada bloque (cartera × semilla) se ordenan las 7 combinaciones por
(ΣTj, Cmax); prueba de Friedman sobre los puestos, puesto medio de cada
combinación, desviación relativa del objetivo Z = 1000·ΣTj + Cmax respecto del
mejor valor hallado en la cartera, y comparación pareada (Wilcoxon, Holm) de la
combinación elegida frente a las demás.

Uso:
  python robustez_calibracion.py generar  ruta/modelo.py ruta/BD_HFS.xlsx
  python robustez_calibracion.py correr   ruta/modelo.py ruta/BD_HFS.xlsx [--procesos 4]
  python robustez_calibracion.py analizar

Cada corrida se guarda al terminar en salida_robustez/corridas.csv; si se
interrumpe, al repetir «correr» continúa con las que faltan.
"""
import os
import io
import sys
import json
import time
import random
import argparse
import contextlib
import importlib.util
import multiprocessing as mp

import numpy as np
import pandas as pd

try:
    from scipy import stats
except ImportError:
    stats = None

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida_robustez')
PRESUPUESTO = 30000
SEMILLAS = [4001, 4002, 4003]
N_ORDENES = 10
DOCENAS = (210, 768)
VENTANA = (266.0, 554.0)
DIAS_LIBERACION = 15                   # tres semanas laborales
NIVELES = {'similar': 99.0, 'exigente': 300.0}
CARTERAS_POR_NIVEL = 5
SEMILLA_CARTERAS = 5000
B_REGLA = 10

COMBINACIONES = [            # (población, cruce, mutación, puesto en la calibración)
    (150, 0.9, 0.5, 1), (100, 0.9, 0.3, 2), (150, 0.9, 0.1, 3), (150, 0.9, 0.3, 4),
    (150, 0.8, 0.3, 5), (100, 0.8, 0.3, 14), (50, 0.9, 0.3, 21),
]
ELEGIDA = (150, 0.9, 0.5)

# ---------------------------------------------------------------------------
# Modelo y carteras
# ---------------------------------------------------------------------------

def cargar_modelo(ruta_modelo, ruta_bd):
    spec = importlib.util.spec_from_file_location('modelo_ag', ruta_modelo)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    with contextlib.redirect_stdout(io.StringIO()):
        M.cargar_datos(ruta_bd)
    return M


def poner_cartera(M, cartera):
    """Reemplaza las órdenes del modelo por las de la cartera (la planta no cambia)."""
    M.TRABAJOS.clear()
    for d in (M.PRODUCTO, M.DEMANDA, M.RELEASE, M.DUE_DATE, M.FECHA_ENTREGA):
        d.clear()
    for o in cartera:
        j = o['orden']
        M.TRABAJOS.append(j)
        M.PRODUCTO[j] = o['referencia']
        M.DEMANDA[j] = float(o['docenas'])
        M.RELEASE[j] = float(o['r'])
        M.DUE_DATE[j] = float(o['d'])
        M.FECHA_ENTREGA[j] = None


def _tardanza_edd(M):
    M.NUM_SUBLOTES = B_REGLA
    seq = M.secuencias_reglas()['EDD']
    C, _ = M.simular_hfs(M.individuo_regla_ls(seq))
    return M.calcular_indicadores(C)['suma_Ti']


def _fin_de_dia(acum, h):
    """Final del día laboral más cercano a h (horas acumuladas)."""
    return min(acum, key=lambda a: abs(a - h))


def generar_cartera(M, rng, objetivo):
    referencias = sorted({p for (p, _) in M.TIEMPO_MIN_DOCENA})
    acum = [a for (_, a) in M.CALENDARIO]
    inicios = [0.0] + acum[:DIAS_LIBERACION - 1]
    r = sorted([0.0] + [rng.choice(inicios) for _ in range(N_ORDENES - 1)])
    base = []
    for k in range(N_ORDENES):
        base.append({'orden': f'J{k + 1:02d}', 'referencia': rng.choice(referencias),
                     'docenas': rng.randint(*DOCENAS), 'r': r[k],
                     'ventana': rng.uniform(*VENTANA)})

    def con_factor(f):
        return [{**o, 'd': _fin_de_dia(acum, o['r'] + f * o['ventana'])} for o in base]

    def tard(f):
        poner_cartera(M, con_factor(f))
        return _tardanza_edd(M)

    # Búsqueda del factor por bisección (la tardanza baja al alargar las ventanas)
    lo, hi = 0.3, 2.5
    if tard(hi) > objetivo or tard(lo) < objetivo:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if tard(mid) > objetivo:
            lo = mid
        else:
            hi = mid
    mejor = min((lo, hi), key=lambda f: abs(tard(f) - objetivo))
    cartera = con_factor(mejor)
    t = tard(mejor)
    if abs(t - objetivo) > 0.25 * objetivo:
        return None
    return cartera, mejor, t


def generar(rm, rb):
    os.makedirs(DIR, exist_ok=True)
    M = cargar_modelo(rm, rb)
    filas, resumen = [], []
    k = 0
    for nivel, objetivo in NIVELES.items():
        hechas, intento = 0, 0
        while hechas < CARTERAS_POR_NIVEL:
            rng = random.Random(SEMILLA_CARTERAS + 100 * list(NIVELES).index(nivel) + intento)
            intento += 1
            res = generar_cartera(M, rng, objetivo)
            if res is None:
                continue
            cartera, factor, t = res
            k += 1
            hechas += 1
            nombre = f'K{k:02d}'
            for o in cartera:
                filas.append({'cartera': nombre, 'nivel': nivel, **{c: o[c] for c in
                              ('orden', 'referencia', 'docenas', 'r', 'd')}})
            poner_cartera(M, cartera)
            reglas = {x['regla']: x['suma_Ti'] for x in M.evaluar_reglas()}
            resumen.append({'cartera': nombre, 'nivel': nivel, 'semilla_generador': rng_semilla(nivel, intento),
                            'factor_ventana': round(factor, 4),
                            'docenas_total': sum(o['docenas'] for o in cartera),
                            **{f'T_{r}': round(v, 2) for r, v in reglas.items()}})
            print(f"{nombre} ({nivel}): factor {factor:.3f}, EDD ΣT = {t:.1f} h, "
                  f"docenas = {sum(o['docenas'] for o in cartera)}", flush=True)
    pd.DataFrame(filas).to_csv(os.path.join(DIR, 'carteras.csv'), index=False, encoding='utf-8-sig')
    pd.DataFrame(resumen).to_csv(os.path.join(DIR, 'carteras_resumen.csv'), index=False,
                                 encoding='utf-8-sig')


def rng_semilla(nivel, intento):
    return SEMILLA_CARTERAS + 100 * list(NIVELES).index(nivel) + intento - 1


def leer_carteras():
    df = pd.read_csv(os.path.join(DIR, 'carteras.csv'))
    return {c: g.drop(columns=['cartera', 'nivel']).to_dict('records') for c, g in df.groupby('cartera')}, \
        df.groupby('cartera')['nivel'].first().to_dict()

# ---------------------------------------------------------------------------
# Corridas
# ---------------------------------------------------------------------------

_M = None
_CARTERAS = None


def _init(rm, rb):
    global _M, _CARTERAS
    _M = cargar_modelo(rm, rb)
    _CARTERAS, _ = leer_carteras()


def _correr(tarea):
    cartera, (pob, pc, pm), semilla = tarea
    poner_cartera(_M, _CARTERAS[cartera])
    _M.NUM_SUBLOTES = B_REGLA
    semilla_ind = _M.individuo_regla_ls(_M.mejor_de(_M.evaluar_reglas())['secuencia'])
    _M.GA_PARAMS.update({'poblacion': pob, 'prob_cruce': pc, 'prob_mutacion': pm,
                         'generaciones': max(1, PRESUPUESTO // pob), 'sin_mejora': 10 ** 9,
                         'semilla': semilla})
    t0 = time.time()
    mejor, hist = _M.algoritmo_genetico(verbose=False, individuo_semilla=semilla_ind)
    seg = time.time() - t0
    ind = _M.calcular_indicadores(_M.simular_hfs(mejor)[0])
    return {'cartera': cartera, 'poblacion': pob, 'prob_cruce': pc, 'prob_mutacion': pm,
            'semilla': semilla, 'suma_T': ind['suma_Ti'], 'Cmax': ind['Cmax'],
            'tardias': ind['num_tardy'], 'generaciones': len(hist), 'segundos': seg}


def tareas_pendientes(ruta):
    carteras, _ = leer_carteras()
    tareas = [(c, comb[:3], s) for c in sorted(carteras) for comb in COMBINACIONES for s in SEMILLAS]
    if os.path.isfile(ruta):
        prev = pd.read_csv(ruta)
        hechas = {(r.cartera, (int(r.poblacion), float(r.prob_cruce), float(r.prob_mutacion)), int(r.semilla))
                  for r in prev.itertuples()}
        tareas = [t for t in tareas if (t[0], (int(t[1][0]), float(t[1][1]), float(t[1][2])), t[2]) not in hechas]
    return tareas


def correr(rm, rb, procesos, limite=None):
    ruta = os.path.join(DIR, 'corridas.csv')
    tareas = tareas_pendientes(ruta)
    if limite:
        tareas = tareas[:limite]
    print(f"Corridas pendientes: {len(tareas)} | procesos: {procesos}", flush=True)
    if not tareas:
        return
    t0 = time.time()
    with mp.Pool(procesos, initializer=_init, initargs=(rm, rb)) as pool:
        for k, res in enumerate(pool.imap_unordered(_correr, tareas), start=1):
            pd.DataFrame([res]).to_csv(ruta, mode='a', index=False, header=not os.path.isfile(ruta))
            falta = (time.time() - t0) / k * (len(tareas) - k)
            print(f"[{k:>3}/{len(tareas)}] {res['cartera']} {res['poblacion']}/{res['prob_cruce']}/"
                  f"{res['prob_mutacion']} s={res['semilla']} → ΣT={res['suma_T']:.1f} "
                  f"Cmax={res['Cmax']:.1f} ({res['segundos']:.0f} s) | faltan ≈ {falta / 60:.0f} min",
                  flush=True)

# ---------------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------------

def _etq(p, c, m):
    return f"{int(p)} / {str(c).replace('.', ',')} / {str(m).replace('.', ',')}"


def _f(x, d=1):
    return '—' if pd.isna(x) else f"{x:,.{d}f}".replace(',', '§').replace('.', ',').replace('§', '.')


def _p(p):
    return '< 0,001' if p < 0.001 else _f(p, 3)


def analizar():
    df = pd.read_csv(os.path.join(DIR, 'corridas.csv'))
    _, nivel = leer_carteras()
    df['nivel'] = df['cartera'].map(nivel)
    df['comb'] = [_etq(*t) for t in zip(df.poblacion, df.prob_cruce, df.prob_mutacion)]
    orden_cal = {_etq(*c[:3]): c[3] for c in COMBINACIONES}
    df['Z'] = 1000.0 * df['suma_T'] + df['Cmax']
    df['Zmin'] = df.groupby('cartera')['Z'].transform('min')
    df['RPD'] = 100.0 * (df['Z'] - df['Zmin']) / df['Zmin']
    df['bloque'] = df['cartera'] + '_' + df['semilla'].astype(str)
    df['puesto'] = df.groupby('bloque')['Z'].rank(method='average')
    completos = df.groupby('bloque')['comb'].transform('nunique') == len(COMBINACIONES)
    d = df[completos]

    res = d.groupby('comb').agg(puesto_cal=('comb', lambda s: orden_cal[s.iloc[0]]),
                                puesto_medio=('puesto', 'mean'), RPD_medio=('RPD', 'mean'),
                                T_similar=('suma_T', lambda s: s[d.loc[s.index, 'nivel'] == 'similar'].mean()),
                                T_exigente=('suma_T', lambda s: s[d.loc[s.index, 'nivel'] == 'exigente'].mean()),
                                Cmax=('Cmax', 'mean'),
                                primeros=('puesto', lambda s: int((s <= 1.0).sum()))).reset_index()
    res = res.sort_values('puesto_medio')
    res['puesto_prueba'] = range(1, len(res) + 1)
    res.to_csv(os.path.join(DIR, 'resumen_robustez.csv'), index=False, encoding='utf-8-sig')

    tabla = d.pivot_table(index='bloque', columns='comb', values='puesto')
    fr = stats.friedmanchisquare(*[tabla[c] for c in tabla.columns])
    rho = stats.spearmanr(res['puesto_cal'], res['puesto_prueba'])
    elegida = _etq(*ELEGIDA)
    pz = d.pivot_table(index='bloque', columns='comb', values='Z')
    comps = []
    for c in pz.columns:
        if c == elegida:
            continue
        dif = pz[elegida] - pz[c]
        p = stats.wilcoxon(dif, zero_method='zsplit').pvalue if (dif != 0).any() else 1.0
        comps.append({'comb': c, 'mejor_elegida': int((dif < 0).sum()), 'empates': int((dif == 0).sum()),
                      'peor_elegida': int((dif > 0).sum()), 'p': p})
    comps = pd.DataFrame(comps).sort_values('p').reset_index(drop=True)
    m = len(comps)
    ajust, prev = [], 0.0
    for k, p in enumerate(comps['p']):              # Holm
        prev = max(prev, min(1.0, (m - k) * p))
        ajust.append(prev)
    comps['p_holm'] = ajust
    comps.to_csv(os.path.join(DIR, 'comparaciones_elegida.csv'), index=False, encoding='utf-8-sig')
    resumen_c = pd.read_csv(os.path.join(DIR, 'carteras_resumen.csv'))

    L = ['# Robustez de la calibración en carteras nuevas', '',
         f'Corridas analizadas: {len(d)} ({d.bloque.nunique()} bloques cartera × semilla, '
         f'{len(COMBINACIONES)} combinaciones). Esfuerzo: {PRESUPUESTO} cromosomas por corrida.', '',
         '## Carteras', '',
         '| Cartera | Nivel | Docenas | Factor de ventana | ΣTj EDD (h) | ΣTj FIFO (h) |', '|---|---|---|---|---|---|']
    for r in resumen_c.itertuples():
        L.append(f'| {r.cartera} | {r.nivel} | {_f(r.docenas_total, 0)} | {_f(r.factor_ventana, 3)} | '
                 f'{_f(r.T_EDD)} | {_f(r.T_FIFO)} |')
    L += ['', '## Resultado por combinación', '',
          '| Combinación (P / pc / pm) | Puesto en la calibración | Puesto medio en la prueba | '
          'Puesto en la prueba | Veces primera | ΣTj similares (h) | ΣTj exigentes (h) | Cmax (h) | '
          'RPD de Z (%) |',
          '|---|---|---|---|---|---|---|---|---|']
    for r in res.itertuples():
        L.append(f'| {r.comb} | {r.puesto_cal} | {_f(r.puesto_medio, 2)} | {r.puesto_prueba} | {r.primeros} | '
                 f'{_f(r.T_similar)} | {_f(r.T_exigente)} | {_f(r.Cmax)} | {_f(r.RPD_medio, 2)} |')
    L += ['', f'- Friedman sobre los puestos: χ² = {_f(fr.statistic, 2)}, p = {_p(fr.pvalue)}.',
          f'- Spearman entre el puesto de la calibración y el de la prueba: ρ = {_f(rho.statistic, 2)}, '
          f'p = {_p(rho.pvalue)}.', '',
          f'## {elegida} frente a las demás (Wilcoxon pareado por bloque sobre Z, Holm)', '',
          '| Combinación | Elegida mejor | Empates | Elegida peor | p | p (Holm) |', '|---|---|---|---|---|---|']
    for r in comps.itertuples():
        L.append(f'| {r.comb} | {r.mejor_elegida} | {r.empates} | {r.peor_elegida} | {_p(r.p)} | {_p(r.p_holm)} |')
    open(os.path.join(DIR, 'informe_robustez.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('accion', choices=['generar', 'correr', 'analizar'])
    ap.add_argument('modelo', nargs='?')
    ap.add_argument('bd', nargs='?')
    ap.add_argument('--procesos', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--limite', type=int)
    a = ap.parse_args()
    if a.accion == 'generar':
        generar(a.modelo, a.bd)
    elif a.accion == 'correr':
        correr(a.modelo, a.bd, a.procesos, a.limite)
    else:
        analizar()


if __name__ == '__main__':
    main()
