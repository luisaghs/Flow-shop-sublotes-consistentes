# -*- coding: utf-8 -*-
"""Aplica con control de cambios las correcciones de la revisión y los análisis nuevos."""
# Uso: descomprimir el Word del evaluador en una carpeta y ejecutar: python correcciones_evaluador.py <carpeta>
import copy
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lxml import etree
import pandas as pd
import trk
from trk import (w, m, texto, texto_runs, reemplazar, insertar_tras, nuevo_parrafo, insertar_despues,
                 runs_marcado, _ins, _marca, _limpiar_rpr, _runs_texto, _set_prop)

U = sys.argv[1]
# SIN_IC=1 genera la variante sin la columna de intervalos de confianza en la Tabla 18.
SIN_IC = os.environ.get('SIN_IC') == '1'
DOC = os.path.join(U, 'word', 'document.xml')
arbol = etree.parse(DOC)
cuerpo = arbol.getroot().find(w('body'))
P = list(cuerpo.iter(w('p')))
INDICES = ('TDC1', 'TDC2', 'TDC3', 'Tabladeilustraciones')
hechos, fallos = [], []


def estilo(p):
    s = p.find(w('pPr') + '/' + w('pStyle'))
    return s.get(w('val')) if s is not None else ''


def buscar(contiene, desde=0, estilo_=None):
    for p in P[desde:]:
        if estilo(p) in INDICES:
            continue
        if estilo_ is not None and estilo(p) != estilo_:
            continue
        if contiene in texto(p):
            return p
    raise ValueError(f'no encontrado: {contiene[:60]}')


def op(nombre, f, *a):
    try:
        f(*a)
        hechos.append(nombre)
    except Exception as e:      # se informa y se sigue con las demás
        fallos.append(f'{nombre}: {e}')


def cambio(contiene, viejo, nuevo):
    op(f'«{viejo[:45]}»', lambda: reemplazar(buscar(contiene), viejo, nuevo))


def agregar(contiene, ancla, nuevo):
    op(f'+ tras «{ancla[:40]}»', lambda: insertar_tras(buscar(contiene), ancla, nuevo))


def rpr_de(p):
    rs = _runs_texto(p)
    return _limpiar_rpr(rs[0].find(w('rPr')) if rs else None)


# =============================================================== introducción y marco teórico
cambio('Akhshabi', 'Dentro de los diversos entornos de manufactura, la configuración de taller de flujo (Flow Shop) es '
       'común en industrias donde los trabajos siguen la misma secuencia de procesamiento a través de una serie de '
       'máquinas ordenadas secuencialmente (Akhshabi et al. 2012 citado por López et al. 2015). ', '')
cambio('relacionando el alcance de uno o más objetivos (Haq et al., 2010)', '(Haq et al., 2010)',
       '(Noorul Haq et al., 2010)')
agregar('Mientras que los métodos heurísticos son procedimientos de búsqueda basados en reglas',
        'procedimientos de búsqueda basados en reglas.',
        ' Una heurística construye o mejora una solución con reglas propias del problema, como las reglas de '
        'despacho FIFO o EDD, sin garantizar que sea óptima. Una metaheurística, en cambio, es una estrategia general '
        'de búsqueda que guía a otras heurísticas para explorar el espacio de soluciones y salir de los óptimos '
        'locales; los algoritmos genéticos, el recocido simulado y la búsqueda tabú son ejemplos de ella.')

# =============================================================== capítulo 4: presentación y 4.1
agregar('El código, los datos y los resultados se encuentran en el', 'se encuentran en el',
        ' anexo digital (Anexo A).')
cambio('el tiempo se mide en hora laborables', 'hora laborables', 'horas laborables')
cambio('requiere de un tiempo de alistamiento de 4.98 minutos', '4.98 minutos', '4,98 minutos')
cambio('Tiempo de alistamiento en troquelado: 4.98 min', '4.98 min', '4,98 min')
cambio('4.98 min (0.083 h)', '4.98 min (0.083 h)', '4,98 min (0,083 h)')

# =============================================================== 4.2.2 algoritmo genético: regla MST
cambio('Evaluar reglas de despacho: FIFO, EDD, SPT, LPT y CR', 'LPT y CR', 'LPT, MST y CR')
cambio('docenas a partir de π(j)', '▹ecuación (18)', '▹ método del mayor residuo, mínimo 1 docena')
cambio('la mejor de cinco reglas de despacho', 'la mejor de cinco reglas', 'la mejor de seis reglas')


def fila_mst():
    cap = buscar('Tabla 5. Evaluación de desempeño de las reglas', estilo_='Descripcin')
    tbl = cap.getnext()
    while tbl.tag != w('tbl'):
        tbl = tbl.getnext()
    lpt = next(tr for tr in tbl.findall(w('tr')) if texto(tr.findall(w('tc'))[0]).strip() == 'LPT')
    nueva = copy.deepcopy(lpt)
    trpr = nueva.find(w('trPr'))
    if trpr is None:
        trpr = etree.Element(w('trPr'))
        nueva.insert(0, trpr)
    trpr.append(_marca('ins'))
    valores = ['MST', 'Menor holgura dj − Pj', '507,97', '234,96', '584,52', '3']
    for tc, v in zip(nueva.findall(w('tc')), valores):
        parrafos = tc.findall(w('p'))
        for q in parrafos[1:]:
            tc.remove(q)
        q = parrafos[0]
        rs = q.findall('.//' + w('r'))
        plantilla = _limpiar_rpr(rs[0].find(w('rPr')) if rs else None)
        for x in list(q):
            if x.tag != w('pPr'):
                q.remove(x)
        ppr = q.find(w('pPr'))
        if ppr is None:
            ppr = etree.SubElement(q, w('pPr'))
        rp = ppr.find(w('rPr'))
        if rp is None:
            rp = etree.SubElement(ppr, w('rPr'))
        rp.insert(0, _marca('ins'))
        q.append(_ins(runs_marcado(v, plantilla)))
    lpt.addnext(nueva)


op('fila MST en la Tabla 5', fila_mst)

# =============================================================== 4.2.3 validación
cambio('Cada instancia se resolvió de forma exacta mediante solver', 'mediante solver.',
       'con el solver de libre acceso HiGHS (Huangfu & Hall, 2018).')
agregar('Se construyeron seis instancias con los mismos tiempos', 'permitieran diferenciar entre métodos.',
        ' Las cantidades se redujeron a entre 5 y 8 docenas por orden porque la dificultad del modelo exacto depende '
        'del número de sublotes y de máquinas, que fija el número de variables binarias, y no de las docenas, que '
        'solo cambian la escala de los tiempos de proceso.')
cambio('Ninguna solución del modelo exacto presentó violaciones de las restricciones.',
       'presentó violaciones de las restricciones.',
       'presentó violaciones de las restricciones al revisarla con un verificador independiente, que comprueba cada '
       'restricción sobre la programación terminada.')

# =============================================================== 4.2.4 sublotes y calibración
agregar('También se evaluó', 'si la empresa puede manejar un mayor número de sublotes.',
        ' La Tabla 9 incluye también 20 sublotes por orden: con esa división la regla EDD llega a una tardanza nula, '
        'pero necesita el doble de sublotes que la programación propuesta y termina con un makespan mayor (601,5 h '
        'frente a 572,0 h).')
cambio('Todas las corridas tuvieron el mismo esfuerzo de cómputo', 'el mismo esfuerzo de cómputo,',
       'el mismo esfuerzo de cómputo (30.000 cromosomas evaluados por corrida),')
P_ART = 'Población, probabilidad de cruce y probabilidad de mutación tienen un efecto significativo sobre la tardanza total'
cambio(P_ART,
       'Sin embargo, no se cumplen todos los supuestos del ANOVA, donde los residuos no siguen una distribución normal '
       '(Shapiro-Wilk, p = 0,014) y las varianzas no son homogéneas entre los niveles de probabilidad de mutación '
       '(Levene, p < 0,05), por esto, el resultado se confirma con la prueba no paramétrica de Kruskal-Wallis, que '
       'identifica como significativos población y probabilidad de mutación. Por otro lado, la probabilidad de cruce '
       'resulta significativa en el ANOVA (p = 0,023), pero no en Kruskal-Wallis (p = 0,100), por lo que su efecto '
       'se considera débil.',
       'Sin embargo, no se cumplen todos los supuestos del ANOVA: los residuos no siguen una distribución normal '
       '(Shapiro-Wilk, p = 0,014) y las varianzas no son homogéneas entre los niveles de probabilidad de mutación '
       '(Levene, p < 0,05). Por esto, los resultados se verificaron con un ANOVA con transformación de rangos '
       'alineados (ART; Wobbrock et al., 2011), que no supone normalidad y, a diferencia de la prueba de '
       'Kruskal-Wallis, evalúa también las interacciones. El ART confirma el efecto de la población (p < 0,001), de '
       'la probabilidad de mutación (p < 0,001) y de la probabilidad de cruce (p = 0,012), esta última con el menor '
       'efecto de los tres, así como la interacción entre población y probabilidad de mutación (p < 0,001); las demás '
       'interacciones no son significativas.')
cambio(P_ART, 'Los resultados de las 27 combinaciones y las pruebas de Levene y Kruskal-Wallis se presentan en el '
       'Anexo C.', 'Los resultados de las 27 combinaciones, las pruebas por factor y el ART se presentan en el Anexo C.')


def parrafo_makespan():
    p = buscar(P_ART)
    q = nuevo_parrafo(p, 'Como el objetivo minimiza en segundo lugar el makespan, el mismo análisis se repitió sobre '
                      'esta variable con las 135 corridas. Sus residuos siguen una distribución normal (Shapiro-Wilk, '
                      'p = 0,45), pero las varianzas no son homogéneas entre los niveles de población (Levene, '
                      'p = 0,012), por lo que el resultado se verificó también con el ART. Población, probabilidad de '
                      'cruce y probabilidad de mutación tienen un efecto significativo sobre el makespan (p < 0,02), '
                      'así como la interacción entre población y mutación (p = 0,04). La combinación seleccionada es '
                      'también la de menor makespan promedio (597,3 h), de modo que ambos criterios coinciden en la '
                      'elección (Anexo C).', rpr_de(p))
    p.addnext(q)


op('párrafo del makespan', parrafo_makespan)
cambio('Se adoptan 100 generaciones sin mejora', 'La mejora es significativa de acuerdo con el objetivo del modelo, que '
       'busca minimizar primero la tardanza y luego el makespan.',
       'La diferencia en el makespan es significativa (Wilcoxon de una cola, pareada por semilla, p = 0,008), mientras '
       'que en la tardanza no lo es (p = 0,5); como el objetivo minimiza primero la tardanza y luego el makespan, se '
       'prefiere el criterio de 100 generaciones.')


def apartado_robustez():
    tras = buscar('Se adoptan 100 generaciones sin mejora')
    titulo = next(q for q in P if texto(q).strip() == 'Calibración de los parámetros' and estilo(q) == '')
    cuerpo = buscar(P_ART)
    rp = rpr_de(cuerpo)
    bloques = [
        nuevo_parrafo(titulo, 'Robustez de los parámetros calibrados', rpr_de(titulo)),
        nuevo_parrafo(cuerpo, 'La calibración se realizó con la cartera del caso de estudio, por lo que se verificó que '
                      'la combinación elegida no dependiera de ella. Para ello se generaron diez carteras nuevas de '
                      'diez órdenes con la misma planta (etapas, máquinas, tiempos estándar y alistamiento), sorteando '
                      'la referencia, la cantidad, la liberación y la fecha de entrega de cada orden dentro de los '
                      'rangos del caso de estudio. Cinco carteras tienen una dificultad similar a la del caso, en el '
                      'que la regla EDD deja cerca de 100 h de tardanza, y cinco son más exigentes, con cerca de 300 h.',
                      rp),
        nuevo_parrafo(cuerpo, 'En estas carteras se evaluaron las cinco mejores combinaciones de la Tabla 12 y, como '
                      'referencia, dos combinaciones intermedias del diseño factorial (puestos 14 y 21), con tres '
                      'réplicas por cartera, semillas distintas a las de la calibración (4001 a 4003) y el mismo '
                      'esfuerzo de cómputo (30.000 cromosomas por corrida).', rp),
        nuevo_parrafo(cuerpo, 'La Tabla C5 del Anexo C resume los resultados y las Tablas C6 y C7 los presentan por '
                      'cartera. Ninguna combinación obtuvo la menor tardanza en todas las carteras: el mejor resultado '
                      'se repartió entre seis de las siete, y la seleccionada no fue la mejor en ninguna. En promedio, '
                      'la tardanza total varió entre 134,8 y 150,8 h y el makespan entre 546,0 y 549,8 h; la '
                      'combinación seleccionada obtuvo 144,4 h y 547,8 h, es decir, 9,6 h más de tardanza y 1,9 h más '
                      'de makespan que la mejor. En las carteras de dificultad similar al caso de estudio su tardanza '
                      'promedio fue de 51,2 h, frente a 50,8 h de la mejor.', rp),
        nuevo_parrafo(cuerpo, 'Por lo tanto, la combinación seleccionada mantiene un desempeño cercano al de las demás '
                      'en carteras distintas a la del caso de estudio, aunque la ventaja que mostró en la calibración '
                      'no se repite en ellas.', rp),
    ]
    insertar_despues(tras, bloques)


op('apartado de robustez', apartado_robustez)

# =============================================================== 4.3 evaluación frente al sistema actual
if SIN_IC:
    cambio('Para cada indicador se reportan la media', 'la media, el intervalo de confianza del 95%, el mínimo y el '
           'máximo de las réplicas y el cambio porcentual frente al sistema actual.',
           'la media, el mínimo y el máximo de las réplicas y el cambio porcentual frente al sistema actual. No se '
           'reporta un intervalo de confianza basado en la distribución normal porque 26 de las 30 réplicas no '
           'tienen tardanza y los datos son muy asimétricos.')
else:
    cambio('Para cada indicador se reportan la media', 'Para cada indicador se reportan la media, el intervalo de '
           'confianza del 95%, el mínimo y el máximo de las réplicas y el cambio porcentual frente al sistema actual.',
           'Para cada indicador se reportan la media de las réplicas y su intervalo de confianza del 95 %, obtenido por '
           'bootstrap BCa con 10.000 remuestreos (Efron & Tibshirani, 1993), que no supone una distribución normal y '
           'respeta que la tardanza no puede ser negativa, junto con el mínimo y el máximo de las réplicas y el cambio '
           'porcentual frente al sistema actual.')
agregar('En 26 de las 30 réplicas el algoritmo genético', 'En 26 de las 30 réplicas',
        ' (87 %; IC 95 % exacto de Clopper-Pearson: 69 % – 96 %)')


def tabla18():
    cap = buscar('Tabla 18. Sistema actual frente a algoritmo genético', estilo_='Descripcin')
    tbl = cap.getnext()
    while tbl.tag != w('tbl'):
        tbl = tbl.getnext()
    if SIN_IC:
        nuevos = {'AG media ± IC 95%': 'AG media', '1,3 ± 1,3': '1,3', '515,7 ± 36,2': '515,7',
                  '591,6 ± 5,7': '591,6', '363,9 ± 3,6': '363,9', '78,2 ± 0,7': '78,2', '57,3 ± 3,2': '57,3',
                  '1,5 ± 1,9': '1,5'}
        n = 0
        for tc in tbl.iter(w('tc')):
            for q in tc.findall(w('p')):
                t = texto_runs(q).strip()
                if t in nuevos:
                    reemplazar(q, t[len(nuevos[t]):] if t.startswith(nuevos[t]) else t, '' if t.startswith(nuevos[t]) else nuevos[t])
                    n += 1
        if n != 9:
            raise ValueError(f'celdas cambiadas: {n}')
        return
    nuevos = {'AG media ± IC 95%': 'AG media (IC 95 % bootstrap BCa)',
              '1,3 ± 1,3': '1,3 (0,3 – 3,0)', '515,7 ± 36,2': '515,7 (482,6 – 550,1)',
              '591,6 ± 5,7': '591,6 (586,7 – 597,8)', '363,9 ± 3,6': '363,9 (360,4 – 367,1)',
              '78,2 ± 0,7': '78,2 (77,4 – 78,9)', '57,3 ± 3,2': '57,3 (54,3 – 60,4)',
              '1,5 ± 1,9': '1,5 (0,2 – 4,6)'}
    n = 0
    for tc in tbl.iter(w('tc')):
        for q in tc.findall(w('p')):
            t = texto_runs(q).strip()
            if t in nuevos:
                reemplazar(q, t, nuevos[t])
                n += 1
    if n != 9:
        raise ValueError(f'celdas cambiadas: {n}')


op('Tabla 18 (intervalos)', tabla18)
cambio('pero la diferencia es mínima pasando de', '(4.444,3 h a 4.468,1 h)', '(de 4.441,3 h a 4.468,1 h)')
cambio('el número de alistamientos es dependiente de la secuencia. Su ocupación sube',
       'Su ocupación sube de 75% a 78,2%.',
       'Su ocupación sube de 75 % a 78,2 % porque el mismo trabajo, 1.850,3 h de proceso en los dos sistemas, se '
       'completa en menos tiempo: el makespan baja de 617,1 a 591,6 h.')
cambio('Dividir más los lotes con una regla de despacho simple', 'reduce los trabajos tardíos en un 20%',
       'reduce los trabajos tardíos en 20 puntos porcentuales (de 40 % a 20 %)')
cambio('Dividir más los lotes con una regla de despacho simple',
       'lo que evidencia que la división en sublotes es el principal motor en la mejora.',
       'una reducción comparable a la que logra el algoritmo genético con la misma división del sistema actual '
       '(91,8 h): cada mecanismo por separado reduce la tardanza en cerca de 300 h, y solo su combinación la lleva a '
       '1,5 h.')
agregar('En la Tabla 20 se resume la comparación', 'reduce la tardanza para todos los casos.',
        ' Los valores del algoritmo con 5 y 7 partes son el promedio de 10 réplicas y los de 6 partes, de 30.')

# =============================================================== 5. análisis de resultados
cambio('se confirma que ninguno de los mecanismos logra reducir los trabajos tardíos',
       'ninguno de los mecanismos logra reducir los trabajos tardíos.',
       'ninguno de los dos mecanismos, por sí solo, elimina los trabajos tardíos, aunque ambos los reducen.')
cambio('ninguno de los dos mecanismos logra eliminar la tardanza por separado',
       'ninguno de los dos mecanismos logra eliminar la tardanza por separado.',
       'ninguno de los dos elimina la tardanza por separado con un máximo de 10 sublotes por orden. La regla EDD llega '
       'a una tardanza nula solo con 20 sublotes (Tabla 9), es decir, con el doble de sublotes que la programación '
       'propuesta y con un makespan mayor (601,5 h frente a 572,0 h).')
cambio('El modelo propuesto intercala más referencias en troquelado',
       'aumentando los tiempos de alistamiento cerca de 1,8 h y la ocupación de troquelado pasa de 75 % a 78,2 %, un '
       'precio bajo si se compara con el tiempo que se reduce de la tardanza, pero recae en la etapa con más carga.',
       'aumentando los tiempos de alistamiento en cerca de 1,8 h, un precio bajo si se compara con la reducción de la '
       'tardanza, pero que recae en la etapa con más carga. La ocupación de troquelado pasa de 75 % a 78,2 %, pero no '
       'por los alistamientos: las horas de proceso son las mismas y la etapa las completa en menos tiempo porque el '
       'makespan baja.')
cambio('La ventaja que ofrece el modelo propuesto no depende del número de partes',
       'con B = 6 el sistema actual tiene un 40% de órdenes tardías mientras que el algoritmo genético logra reducir '
       'esa cifra a 1,3 %.',
       'con la misma división del sistema actual, el algoritmo reduce las órdenes tardías de 70 % a 46 % con 5 '
       'partes, de 40 % a 21 % con 6 y de 40 % a 10 % con 7 (Tabla 20), y con 10 sublotes las lleva a 1,3 %.')
cambio('el porcentaje de órdenes tardías paso de 40% a cero con el modelo final',
       'paso de 40% a cero con el modelo final',
       'pasó de 40 % a 1,3 % en promedio, y a cero en 26 de las 30 réplicas y en la programación propuesta')

# =============================================================== 6. conclusión
cambio('logró eliminar el incumplimiento en las fechas de entrega',
       'logró eliminar el incumplimiento en las fechas de entrega en casi todas las instancias y escenarios en que se '
       'evaluó el AG.',
       'eliminó el incumplimiento de las fechas de entrega en el caso de estudio y lo redujo entre un 73 % y un 92 % '
       'en los escenarios de mayor exigencia.')
cambio('Los resultados permitieron demostrar que el elevado nivel', 'Los resultados permitieron demostrar que',
       'Los resultados indican que')
cambio('disminuyó la tasa de órdenes tardías del 40 % al 1.3%', 'al 1.3%', 'al 1,3 %')
cambio('Esta optimización implica un costo operativo en la etapa de troquelado',
       'puesto que se incrementó la tasa de utilización de la etapa, pasando de un 75 % a un 78,2 % donde la mayor '
       'interacción de referencias elevó el promedio de alistamiento de 36 a 57,3 cambios, sumando 1,8 horas '
       'adicionales por montaje de troquel,',
       'porque la mayor intercalación de referencias eleva los alistamientos de 36 a 57,3 cambios en promedio, que '
       'suman cerca de 1,8 horas adicionales,')


def limitaciones():
    biblio = buscar('BIBLIOGRAFÍA', estilo_='Ttulo1')
    conc = buscar('Finalmente, el análisis de las instancias generadas')
    h2 = next(p for p in P if estilo(p) == 'Ttulo2')
    rp = rpr_de(conc)
    bloques = [
        ('h', 'Limitaciones'),
        ('p', 'Los resultados deben leerse con las siguientes limitaciones. Primero, el caso de estudio es una sola '
              'cartera de diez órdenes: los parámetros del algoritmo se calibraron con ella y su robustez se comprobó '
              'en carteras generadas a partir de la planta, no en carteras reales de otros periodos. Segundo, los tiempos de '
              'proceso son determinísticos e iguales al tiempo estándar, sin fallas, mantenimientos ni ausentismo, y '
              'todas las máquinas están libres al inicio del horizonte.'),
        ('p', 'Tercero, el sistema actual se representó con un modelo (regla FIFO y órdenes divididas en seis partes '
              'iguales) construido a partir de la información disponible, porque la empresa no registra el avance de '
              'las órdenes en planta. Cuarto, la optimalidad del algoritmo solo pudo comprobarse en instancias '
              'reducidas, de hasta 15 sublotes y 8 máquinas, porque el modelo exacto no resuelve la instancia real. '
              'Por último, el número de sublotes se limitó a diez por razones logísticas, sin modelar el costo de '
              'transferir y controlar cada sublote.'),
        ('h', 'Trabajos futuros'),
        ('p', 'Como trabajo futuro se propone evaluar el modelo con carteras reales de otros periodos '
              'de la empresa y, si su perfil es más exigente que el del caso de estudio, recalibrar los parámetros del '
              'algoritmo, e incorporar tiempos de proceso variables, la '
              'disponibilidad inicial de las máquinas y la llegada de órdenes durante el horizonte, de modo que la '
              'programación pueda actualizarse en la planta. También se propone incluir en el objetivo el costo de '
              'manejar más sublotes, para decidir entre 10 y 15 sublotes por orden, y llevar la herramienta a la '
              'empresa con un registro del avance real de las órdenes que permita comparar lo programado con lo '
              'ejecutado.'),
    ]
    for tipo, txt in bloques:
        if tipo == 'h':
            q = nuevo_parrafo(h2, txt, rpr_de(h2))
        else:
            q = nuevo_parrafo(conc, txt, rp)
        biblio.addprevious(q)


op('sección de limitaciones y trabajos futuros', limitaciones)

# =============================================================== bibliografía (lista de Mendeley)
def referencia(antes_de, texto_ref, despues=False):
    ref = next(p for p in P if texto(p).startswith(antes_de) and any(a.tag == w('sdt') for a in p.iterancestors()))
    q = nuevo_parrafo(ref, texto_ref, rpr_de(ref))
    (ref.addnext if despues else ref.addprevious)(q)


if not SIN_IC:
    op('ref. Efron', referencia, 'Espitia', 'Efron, B., & Tibshirani, R. J. (1993). <i>An introduction to the bootstrap</i>. '
       'Chapman & Hall/CRC. https://doi.org/10.1201/9780429246593')
op('ref. Huangfu', referencia, 'Hopp', 'Huangfu, Q., & Hall, J. A. J. (2018). Parallelizing the dual revised simplex '
   'method. <i>Mathematical Programming Computation, 10</i>(1), 119–142. https://doi.org/10.1007/s12532-017-0130-5', True)
op('ref. Wilcoxon', referencia, 'Zhang, B., Pan, Q., Meng', 'Wilcoxon, F. (1945). Individual comparisons by ranking methods. '
   '<i>Biometrics Bulletin, 1</i>(6), 80–83. https://doi.org/10.2307/3001968')

op('ref. Wobbrock', referencia, 'Zhang, B., Pan, Q., Meng', 'Wobbrock, J. O., Findlater, L., Gergle, D., & Higgins, '
   'J. J. (2011). The aligned rank transform for nonparametric factorial analyses using only ANOVA procedures. '
   '<i>Proceedings of the SIGCHI Conference on Human Factors in Computing Systems</i>, 143–146. '
   'https://doi.org/10.1145/1978942.1978963')
# =============================================================== anexos
P = list(cuerpo.iter(w('p')))      # la lista cambió con las inserciones
cambio('Anexo B.Tiempos de procesamiento', 'Anexo B.Tiempos', 'Anexo B. Tiempos')


def anexo_a():
    t = buscar('Anexo A. Programación propuesta, validación', estilo_='Descripcin')
    ref = buscar('Los tiempos de procesamiento se obtuvieron mediante un estudio de tiempos')
    q = nuevo_parrafo(ref, 'Los datos, el código y los resultados completos del trabajo se encuentran en la carpeta '
                      'Anexos_digitales que acompaña este documento. La carpeta se organiza en siete secciones: '
                      '1_Datos (base de datos BD_HFS.xlsx), 2_Modelo (modelo y algoritmo genético en Python), '
                      '3_Verificacion, 4_Calibracion, 5_Validacion, 6_Solucion_propuesta y 7_Fase3_Comparacion. El '
                      'archivo LEEME.md de cada carpeta indica qué tabla del documento respalda cada archivo y cómo '
                      'ejecutar cada programa.', rpr_de(ref))
    t.addnext(q)


op('texto del Anexo A', anexo_a)


def renombrar_tabla_e(contiene, nuevo_num, titulo_viejo=None, titulo_nuevo=None):
    p = buscar(contiene, estilo_='Descripcin')
    reemplazar(p, 'Tabla D ', 'Tabla E ')
    f = p.find(w('fldSimple'))
    f.set(w('instr'), ' SEQ Tabla_E \\* ARABIC ')
    r0 = f.find(w('r'))
    nuevo_r = copy.deepcopy(r0)
    nuevo_r.find(w('t')).text = nuevo_num
    trk._a_borrado(r0)
    f.append(_ins([nuevo_r]))
    if titulo_viejo:
        reemplazar(p, titulo_viejo, titulo_nuevo)


op('Tabla E 1', renombrar_tabla_e, 'Réplicas del caso de estudio, algoritmo genético con 6 sublotes', '1',
   'algoritmo genético con 6 sublotes.', 'algoritmo genético con 10 sublotes y, en las dos últimas columnas, con 6 '
   'sublotes.')
op('Tabla E 2', renombrar_tabla_e, 'Réplicas de los escenarios de mayor exigencia', '2')


def tablas_anexo_c():
    cap2 = buscar('Pruebas de Levene y Kruskal-Wallis por factor', estilo_='Descripcin')
    tbl2 = cap2.getnext()
    while tbl2.tag != w('tbl'):
        tbl2 = tbl2.getnext()
    filas_t = [tr for tr in tbl2.findall(w('tr'))]

    def tabla(enc, filas):
        t = copy.deepcopy(tbl2)
        for tr in t.findall(w('tr')):
            t.remove(tr)
        n = len(enc)
        grid = t.find(w('tblGrid'))
        total = sum(int(g.get(w('w'))) for g in grid.findall(w('gridCol')))
        if n != len(grid.findall(w('gridCol'))):
            # primera columna más ancha, el resto repartido por igual
            primera = int(total * (0.24 if n > 4 else 0.40))
            anchos = [primera] + [(total - primera) // (n - 1)] * (n - 1)
            for g in grid.findall(w('gridCol')):
                grid.remove(g)
            for a_ in anchos:
                etree.SubElement(grid, w('gridCol')).set(w('w'), str(a_))
        else:
            anchos = [int(g.get(w('w'))) for g in grid.findall(w('gridCol'))]
        for k, valores in enumerate([enc] + filas):
            base = filas_t[0] if k == 0 else filas_t[min(k, len(filas_t) - 1)]
            tr = copy.deepcopy(base)
            celdas = tr.findall(w('tc'))
            while len(celdas) < n:                    # copia la última celda
                nueva = copy.deepcopy(celdas[-1])
                celdas[-1].addnext(nueva)
                celdas.append(nueva)
            for x in celdas[n:]:
                tr.remove(x)
            for tc, a_ in zip(tr.findall(w('tc')), anchos):
                tcw = tc.find(w('tcPr') + '/' + w('tcW'))
                if tcw is not None:
                    tcw.set(w('w'), str(a_))
                    tcw.set(w('type'), 'dxa')
            trpr = tr.find(w('trPr'))
            if trpr is None:
                trpr = etree.Element(w('trPr'))
                tr.insert(0, trpr)
            trpr.append(_marca('ins'))
            for tc, v in zip(tr.findall(w('tc')), valores):
                ps = tc.findall(w('p'))
                for q in ps[1:]:
                    tc.remove(q)
                q = ps[0]
                rs = q.findall('.//' + w('r'))
                plantilla = _limpiar_rpr(rs[0].find(w('rPr')) if rs else None)
                for x in list(q):
                    if x.tag != w('pPr'):
                        q.remove(x)
                ppr = q.find(w('pPr'))
                if ppr is None:
                    ppr = etree.SubElement(q, w('pPr'))
                rp = ppr.find(w('rPr'))
                if rp is None:
                    rp = etree.SubElement(ppr, w('rPr'))
                rp.insert(0, _marca('ins'))
                q.append(_ins(runs_marcado(v, plantilla)))
            t.append(tr)
        return t

    def leyenda(num, txt):
        p = copy.deepcopy(cap2)
        for x in list(p):
            if x.tag != w('pPr'):
                p.remove(x)
        ppr = p.find(w('pPr'))
        rp = ppr.find(w('rPr'))
        if rp is None:
            rp = etree.SubElement(ppr, w('rPr'))
        rp.insert(0, _marca('ins'))
        ins = _marca('ins')
        r1 = etree.SubElement(ins, w('r'))
        t1 = etree.SubElement(r1, w('t'))
        t1.text = 'Tabla C '
        t1.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        for tipo, val in (('begin', None), ('instr', ' SEQ Tabla_C \\* ARABIC '), ('separate', None),
                          ('t', num), ('end', None)):
            rr = etree.SubElement(ins, w('r'))
            if tipo == 'instr':
                it = etree.SubElement(rr, w('instrText'))
                it.text = val
                it.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            elif tipo == 't':
                etree.SubElement(rr, w('t')).text = val
            else:
                etree.SubElement(rr, w('fldChar')).set(w('fldCharType'), tipo)
        r3 = etree.SubElement(ins, w('r'))
        t3 = etree.SubElement(r3, w('t'))
        t3.text = '. ' + txt
        t3.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        p.append(ins)
        return p

    vacio = nuevo_parrafo(None, None, None)
    c3 = leyenda('3', 'ANOVA con transformación de rangos alineados (ART) de la tardanza total.')
    t3 = tabla(['Fuente de variación', 'gl', 'F', 'Valor p'],
               [['Población', '2', '22,18', '< 0,001'], ['Prob. de cruce', '2', '4,59', '0,012'],
                ['Prob. de mutación', '2', '32,38', '< 0,001'], ['Población × Prob. de cruce', '4', '2,08', '0,089'],
                ['Población × Prob. de mutación', '4', '5,26', '< 0,001'],
                ['Prob. de cruce × Prob. de mutación', '4', '1,76', '0,142'],
                ['Población × cruce × mutación', '8', '1,05', '0,406'],
                ['Error', '108', '', '']])
    vacio2 = nuevo_parrafo(None, None, None)
    c4 = leyenda('4', 'Análisis del makespan en el diseño factorial (valores p).')
    t4 = tabla(['Fuente de variación', 'ANOVA', 'ART', 'Kruskal-Wallis'],
               [['Población', '< 0,001', '< 0,001', '< 0,001'], ['Prob. de cruce', '0,017', '0,014', '0,100'],
                ['Prob. de mutación', '< 0,001', '< 0,001', '< 0,001'],
                ['Población × Prob. de cruce', '0,140', '0,078', '—'],
                ['Población × Prob. de mutación', '0,045', '0,038', '—'],
                ['Prob. de cruce × Prob. de mutación', '0,752', '0,646', '—']])
    ref = buscar('Los tiempos de procesamiento se obtuvieron mediante un estudio de tiempos')
    nota = nuevo_parrafo(ref, 'En el makespan los residuos del ANOVA siguen una distribución normal (Shapiro-Wilk, '
                         'p = 0,45) y las varianzas no son homogéneas entre los niveles de población (Levene, '
                         'p = 0,012). La combinación 150 / 0,9 / 0,5 es la de menor makespan promedio (597,3 h) entre '
                         'las 27.', rpr_de(ref))
    vacio3 = nuevo_parrafo(None, None, None)
    ruta_rob = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fase2', 'salida_robustez')

    def tabla_robustez(archivo):
        df = pd.read_csv(os.path.join(ruta_rob, archivo), encoding='utf-8-sig').set_index('Cartera')
        enc = ['Cartera'] + [c for c in df.columns]
        filas = []
        for k, fila in df.iterrows():
            m = fila.min()
            filas.append([k] + [('<b>{}</b>' if abs(v - m) < 1e-9 else '{}').format(f'{v:.1f}'.replace('.', ','))
                                for v in fila])
        return tabla(enc, filas)

    comb = pd.read_csv(os.path.join(ruta_rob, 'tabla_tardanza.csv'), encoding='utf-8-sig').columns[1:]
    puesto = dict(zip(comb, ['1', '2', '3', '4', '5', '14', '21']))
    tt = pd.read_csv(os.path.join(ruta_rob, 'tabla_tardanza.csv'), encoding='utf-8-sig').set_index('Cartera')
    tc = pd.read_csv(os.path.join(ruta_rob, 'tabla_makespan.csv'), encoding='utf-8-sig').set_index('Cartera')
    columnas = [tt.loc['Promedio similares'], tt.loc['Promedio exigentes'], tt.loc['Promedio general'],
                tc.loc['Promedio general']]
    filas_res = []
    for c in comb:
        celdas = []
        for col in columnas:
            v, m = col[c], col.min()
            txt = f'{v:.1f}'.replace('.', ',')
            celdas.append(f'<b>{txt}</b>' if abs(v - m) < 1e-9 else txt)
        etiqueta = c + (' (seleccionada)' if puesto[c] == '1' else '')
        filas_res.append([etiqueta, puesto[c]] + celdas)
    intro = nuevo_parrafo(ref, '<b>Robustez de los parámetros calibrados.</b> Las siete combinaciones se evaluaron en diez '
                          'carteras nuevas de diez órdenes que conservan la planta del caso de estudio (etapas, '
                          'máquinas, tiempos estándar y alistamiento). En cada cartera se sortearon la referencia de '
                          'cada orden entre las siete del catálogo, la cantidad entre 210 y 768 docenas, la liberación '
                          'en las tres primeras semanas y la ventana de entrega entre 266 y 554 h; las ventanas se '
                          'escalaron para que la regla EDD con 10 sublotes dejara cerca de 100 h de tardanza en las '
                          'carteras similares (K01 a K05), como en el caso de estudio, y cerca de 300 h en las '
                          'exigentes (K06 a K10). Cada valor es el promedio de tres réplicas (semillas 4001 a 4003, '
                          '30.000 cromosomas por corrida) y en negrita se marca el menor valor de cada columna o fila. '
                          'Las carteras y las 210 corridas se encuentran en el anexo digital (4_Calibracion).',
                          rpr_de(ref))
    c5 = leyenda('5', 'Resumen de la robustez de la calibración: promedios por combinación (P / pc / pm).')
    t5 = tabla(['Combinación', 'Puesto en calibración', 'ΣTj similares (h)', 'ΣTj exigentes (h)', 'ΣTj general (h)',
                'Cmax general (h)'], filas_res)
    vacio4 = nuevo_parrafo(None, None, None)
    c6 = leyenda('6', 'Tardanza total promedio (h) de cada combinación (P / pc / pm) por cartera.')
    t6 = tabla_robustez('tabla_tardanza.csv')
    vacio5 = nuevo_parrafo(None, None, None)
    c7 = leyenda('7', 'Makespan promedio (h) de cada combinación (P / pc / pm) por cartera.')
    t7 = tabla_robustez('tabla_makespan.csv')
    prev = tbl2
    vacio6 = nuevo_parrafo(None, None, None)
    for e in (vacio, c3, t3, vacio2, c4, t4, nota, vacio3, intro, c5, t5, vacio4, c6, t6, vacio5, c7, t7, vacio6):
        prev.addnext(e)
        prev = e


op('Tablas C3 a C7', tablas_anexo_c)

arbol.write(DOC, xml_declaration=True, encoding='UTF-8', standalone=True)
print('HECHOS', len(hechos))
for h in hechos:
    print('  ok', h)
print('FALLOS', len(fallos))
for f in fallos:
    print('  !!', f)
