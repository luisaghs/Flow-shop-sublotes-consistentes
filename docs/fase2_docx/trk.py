# -*- coding: utf-8 -*-
"""Edición de document.xml con control de cambios (w:ins / w:del / w:rPrChange)."""
import copy
import re
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
MNS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
XML = 'http://www.w3.org/XML/1998/namespace'
w = lambda t: f'{{{W}}}{t}'
m = lambda t: f'{{{MNS}}}{t}'
AUTOR = 'Claude'
FECHA = '2026-12-24T12:00:00Z'
_ID = [90000]


def _nid():
    _ID[0] += 1
    return str(_ID[0])


def _marca(tag):
    e = etree.Element(w(tag))
    e.set(w('id'), _nid())
    e.set(w('author'), AUTOR)
    e.set(w('date'), FECHA)
    return e


def texto(p):
    return ''.join((t.text or '') for t in p.iter(w('t'), m('t')))


def _limpiar_rpr(rpr):
    if rpr is None:
        return etree.Element(w('rPr'))
    r = copy.deepcopy(rpr)
    for tag in ('highlight', 'rPrChange', 'ins', 'del', 'strike', 'dstrike'):
        for x in r.findall(w(tag)):
            r.remove(x)
    c = r.find(w('color'))
    if c is not None and c.get(w('val')) not in ('000000', 'auto'):
        r.remove(c)
    return r


def _set_prop(rpr, tag, val=None):
    orden = ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline',
             'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
             'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText',
             'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout', 'specVanish', 'oMath']
    viejo = rpr.find(w(tag))
    if viejo is not None:
        rpr.remove(viejo)
    nuevo = etree.Element(w(tag))
    if val is not None:
        nuevo.set(w('val'), val)
    k = orden.index(tag)
    for i, hijo in enumerate(rpr):
        nombre = etree.QName(hijo).localname
        if nombre in orden and orden.index(nombre) > k:
            rpr.insert(i, nuevo)
            return
    rpr.append(nuevo)


def _run(txt, rpr, ital=False, sub=False, sup=False, neg=False):
    r = etree.Element(w('r'))
    rp = copy.deepcopy(rpr)
    if ital:
        _set_prop(rp, 'i')
    if neg:
        _set_prop(rp, 'b')
    if sub:
        _set_prop(rp, 'vertAlign', 'subscript')
    if sup:
        _set_prop(rp, 'vertAlign', 'superscript')
    if len(rp):
        r.append(rp)
    t = etree.SubElement(r, w('t'))
    t.text = txt
    t.set(f'{{{XML}}}space', 'preserve')
    return r


def runs_marcado(marcado, rpr):
    out = []
    for trozo in re.split(r'(<(?:i|b|sub|sup)>.*?</(?:i|b|sub|sup)>)', marcado):
        if not trozo:
            continue
        mt = re.match(r'<(i|b|sub|sup)>(.*?)</\1>$', trozo)
        if mt:
            k, tx = mt.groups()
            out.append(_run(tx, rpr, ital=k == 'i', neg=k == 'b', sub=k == 'sub', sup=k == 'sup'))
        else:
            out.append(_run(trozo, rpr))
    return out


def _ins(runs):
    e = _marca('ins')
    for r in runs:
        e.append(r)
    return e


def _a_borrado(r):
    for t in r.findall(w('t')):
        t.tag = w('delText')
    for t in r.findall(w('instrText')):
        t.tag = w('delInstrText')
    e = _marca('del')
    r.addprevious(e)
    e.append(r)
    return e


def _runs_texto(p):
    out = []
    for r in p.findall(w('r')):
        hijos = [etree.QName(x).localname for x in r if etree.QName(x).localname != 'rPr']
        if hijos and all(h == 't' for h in hijos):
            out.append(r)
    return out


def _partir(r, a, b):
    txt = ''.join(t.text or '' for t in r.findall(w('t')))
    piezas = [(0, a), (a, b), (b, len(txt))]
    nuevos = []
    for (x, y) in piezas:
        if y > x:
            nr = copy.deepcopy(r)
            for t in nr.findall(w('t')):
                nr.remove(t)
            t = etree.SubElement(nr, w('t'))
            t.text = txt[x:y]
            t.set(f'{{{XML}}}space', 'preserve')
            nuevos.append(((x, y), nr))
    for _, nr in nuevos:
        r.addprevious(nr)
    r.getparent().remove(r)
    return next(nr for (xy, nr) in nuevos if xy == (a, b))


def texto_runs(p):
    return ''.join(''.join(t.text or '' for t in r.findall(w('t'))) for r in _runs_texto(p))


def reemplazar(p, viejo, nuevo, rpr=None, ocurrencia=1):
    runs = _runs_texto(p)
    textos = [''.join(t.text or '' for t in r.findall(w('t'))) for r in runs]
    total = ''.join(textos)
    pos = -1
    for _ in range(ocurrencia):
        pos = total.find(viejo, pos + 1)
    if pos < 0:
        raise ValueError(f'No se encontró «{viejo[:60]}» en «{total[:120]}»')
    fin = pos + len(viejo)
    afectados, base = [], 0
    for r, tx in zip(runs, textos):
        a, b = base, base + len(tx)
        if b > pos and a < fin:
            afectados.append((r, max(pos, a) - a, min(fin, b) - a))
        base = b
    plantilla = _limpiar_rpr(afectados[0][0].find(w('rPr')) if rpr is None else rpr)
    ultimo = None
    for r, a, b in afectados:
        medio = _partir(r, a, b)
        ultimo = _a_borrado(medio)
    if nuevo:
        ultimo.addnext(_ins(runs_marcado(nuevo, plantilla)))


def insertar_tras(p, ancla, nuevo):
    runs = _runs_texto(p)
    total, base = '', []
    for r in runs:
        t = ''.join(x.text or '' for x in r.findall(w('t')))
        base.append((r, len(total), len(total) + len(t)))
        total += t
    k = total.find(ancla)
    if k < 0:
        raise ValueError(ancla)
    fin = k + len(ancla)
    for r, a, b in base:
        if a < fin <= b:
            pieza = _partir(r, 0, fin - a) if fin - a < b - a else r
            pieza.addnext(_ins(runs_marcado(nuevo, _limpiar_rpr(pieza.find(w('rPr'))))))
            return
    raise ValueError('posición')


def nuevo_parrafo(ppr_de, marcado, rpr, estilo=None, sin_numeracion=False):
    p = etree.Element(w('p'))
    ppr = copy.deepcopy(ppr_de.find(w('pPr'))) if ppr_de is not None and ppr_de.find(w('pPr')) is not None \
        else etree.Element(w('pPr'))
    for x in ppr.findall(w('pPrChange')) + ppr.findall(w('rPr')) + ppr.findall(w('sectPr')):
        ppr.remove(x)
    if sin_numeracion:
        for x in ppr.findall(w('numPr')):
            ppr.remove(x)
    if estilo:
        for x in ppr.findall(w('pStyle')):
            ppr.remove(x)
        ps = etree.Element(w('pStyle'))
        ps.set(w('val'), estilo)
        ppr.insert(0, ps)
    rp = etree.SubElement(ppr, w('rPr'))
    rp.append(_marca('ins'))
    p.append(ppr)
    if marcado:
        p.append(_ins(runs_marcado(marcado, _limpiar_rpr(rpr))))
    return p


def insertar_despues(ref, parrafos):
    for q in parrafos:
        ref.addnext(q)
        ref = q
    return ref


def eliminar_parrafo(p):
    for r in list(p.iter(w('r'))):
        if r.getparent().tag in (w('ins'), w('del')):
            continue
        _a_borrado(r)
    ppr = p.find(w('pPr'))
    if ppr is None:
        ppr = etree.Element(w('pPr'))
        p.insert(0, ppr)
    rp = ppr.find(w('rPr'))
    if rp is None:
        rp = etree.SubElement(ppr, w('rPr'))
    rp.insert(0, _marca('del'))


def preparar(cuerpo):
    """Quita saltos de página renderizados y deja un elemento de contenido por run."""
    for x in list(cuerpo.iter(w('lastRenderedPageBreak'))):
        x.getparent().remove(x)
    for r in list(cuerpo.iter(w('r'))):
        hijos = [c for c in r if c.tag != w('rPr')]
        if len(hijos) > 1:
            rpr = r.find(w('rPr'))
            for c in hijos:
                nr = etree.Element(w('r'))
                if rpr is not None:
                    nr.append(copy.deepcopy(rpr))
                nr.append(c)
                r.addprevious(nr)
            r.getparent().remove(r)
