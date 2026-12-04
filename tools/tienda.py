#!/usr/bin/env python3
# tienda.py
# -*- coding: utf-8 -*-
"""Preparar widgets para venderlos (Pack 225). Usa el mismo codigo que el programa (el bloque TIENDA-NUCLEO de widget_arena.py), sin Qt.

    python tools/tienda.py claves     --carpeta DIR [--id valivan-2]
        Crea una clave privada nueva en DIR (no pisa ninguna) y dice la publica, que es la que va en TIENDA_CLAVES del programa.
    python tools/tienda.py codigos    --carpeta DIR --producto tim --cuantos 500
        Anade codigos nuevos al registro DIR/codigos_tim.json y los deja en DIR/codigos_tim_lote_N.csv (uno por linea) para la tienda.
    python tools/tienda.py empaquetar --carpeta DIR --producto tim --widget tim.wawidget --salida tim-tienda.wawidget
                                      [--nombre Tim] [--autor Valivan] [--url https://...] [--licencia "..."] [--clave DIR/clave_privada_ID.txt]
        Firma y cifra el widget con TODOS los codigos del registro (los vendidos siguen valiendo). Es el archivo que se sube a la tienda.
    python tools/tienda.py comprobar  ARCHIVO [CODIGO]
        Comprueba la firma con las claves publicas del programa y, si se da, que el codigo lo abre.

La carpeta DIR es privada: guarda la clave privada y la lista de codigos. Nunca dentro del repositorio.
"""
import argparse
import ast
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
APP = os.path.join(REPO, 'widget_arena.py')


def nucleo(app=APP):
    """Carga el bloque TIENDA-NUCLEO del programa (solo biblioteca estandar) y las claves publicas."""
    src = open(app, encoding='utf-8').read()
    a = src.index('# ==== [TIENDA-NUCLEO] inicio')
    b = src.index('# ==== [TIENDA-NUCLEO] fin')
    ns = {'__name__': 'tienda_nucleo'}
    exec(compile(src[a:b], app + ':TIENDA-NUCLEO', 'exec'), ns)
    m = re.search(r'^TIENDA_CLAVES = (\{[^\n]*\})', src, re.M)
    ns['TIENDA_CLAVES'] = ast.literal_eval(m.group(1)) if m else {}
    return ns


def _privada_ok(d):
    d = os.path.realpath(d)
    if d == os.path.realpath(REPO) or d.startswith(os.path.realpath(REPO) + os.sep):
        sys.exit("La carpeta privada no puede estar dentro del repositorio: %s" % d)
    os.makedirs(d, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def leer_clave(path):
    """(id, semilla de 32 bytes) de un archivo clave_privada_ID.txt."""
    kid = re.sub(r'^clave_privada_|\.txt$', '', os.path.basename(path))
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            seed = bytes.fromhex(line)
            if len(seed) != 32:
                break
            return kid, seed
    sys.exit("No entiendo la clave privada de %s" % path)


def cmd_claves(a, N):
    d = _privada_ok(a.carpeta)
    p = os.path.join(d, 'clave_privada_%s.txt' % a.id)
    if os.path.exists(p):
        sys.exit("Ya existe %s: no se pisa." % p)
    import secrets
    seed = secrets.token_bytes(32)
    pub = N['ed25519_publica'](seed).hex()
    with open(p, 'w', encoding='utf-8') as f:
        f.write("# Widget Arena - clave PRIVADA de la tienda (id: %s)\n" % a.id)
        f.write("# Con ella se firman los widgets que se venden. NO la subas al repositorio, no la mandes a nadie y guarda una copia\n")
        f.write("# en un sitio seguro (si se pierde, no se pueden anadir codigos a los widgets ya vendidos sin publicar una clave nueva).\n")
        f.write("# Clave publica (esta si va en el programa): %s\n%s\n" % (pub, seed.hex()))
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    print("Clave privada: %s" % p)
    print("Clave publica (en TIENDA_CLAVES del programa): '%s': '%s'" % (a.id, pub))


def _registro(d, producto):
    p = os.path.join(d, 'codigos_%s.json' % producto)
    if os.path.exists(p):
        with open(p, encoding='utf-8') as f:
            return p, json.load(f)
    return p, {'producto': producto, 'codigos': []}


def cmd_codigos(a, N):
    d = _privada_ok(a.carpeta)
    p, reg = _registro(d, a.producto)
    have = {c['codigo'] for c in reg['codigos']}
    lote = 1 + max([c.get('lote', 0) for c in reg['codigos']] or [0])
    now = datetime.datetime.now().isoformat(timespec='seconds')
    new = []
    while len(new) < a.cuantos:
        c = N['tienda_codigo_nuevo']()
        if c not in have:
            have.add(c)
            new.append(c)
    reg['codigos'] += [{'codigo': c, 'lote': lote, 'creado': now} for c in new]
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(reg, f, indent=1)
    os.replace(p + '.tmp', p)
    csv = os.path.join(d, 'codigos_%s_lote_%d.csv' % (a.producto, lote))
    with open(csv, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(N['tienda_codigo_bonito'](a.producto, c) + '\n' for c in new))
    print("%d codigos nuevos (lote %d) en %s; en total %d. Vuelve a empaquetar el widget para que valgan." % (len(new), lote, csv, len(reg['codigos'])))


def _aviso(nombre):
    """Un widget sencillo (una nota amarilla con un texto) para las versiones del programa que no saben abrir los de la tienda.
    Va en el formato de los datos de un .wawidget (numeros como numeros): asi lo abre cualquier version."""
    txt = ("\u00ab%s\u00bb es un widget de la tienda.<br><br>Actualiza Widget Arena (men\u00fa de la bandeja \u203a Buscar actualizaciones) "
           "para abrirlo." % nombre.replace('&', '&amp;').replace('<', '&lt;'))
    return {"geometry": {"x": 125, "y": 125},
            "layer1": {"type": "text", "content": '<p style="color:#1f2737;" align="center">%s</p>' % txt, "background": "transparent",
                       "font_family": "Inter", "font_size": 14, "color": "#1f2737", "rotation": 0, "image_effects": {},
                       "geometry": {"x": 15, "y": 15, "w": 230, "h": 230}, "scaled_contents": False},
            "layer2": {"type": "text", "content": "", "background": "#fef08a", "font_family": "Inter", "font_size": 24, "color": "#1f2737",
                       "rotation": 0, "image_effects": {}, "geometry": {"x": 5, "y": 5, "w": 250, "h": 250}, "scaled_contents": True}}


def cmd_empaquetar(a, N):
    d = _privada_ok(a.carpeta)
    keyf = a.clave
    if not keyf:
        ks = sorted(f for f in os.listdir(d) if f.startswith('clave_privada_') and f.endswith('.txt'))
        if len(ks) != 1:
            sys.exit("Indica la clave con --clave (en %s hay %d)" % (d, len(ks)))
        keyf = os.path.join(d, ks[0])
    kid, seed = leer_clave(keyf)
    pub = N['ed25519_publica'](seed).hex()
    if N['TIENDA_CLAVES'].get(kid) != pub:
        sys.exit("La clave '%s' no es una de las que conoce el programa (TIENDA_CLAVES): el widget no se podria abrir." % kid)
    _p, reg = _registro(d, a.producto)
    cods = [c['codigo'] for c in reg['codigos']]
    if not cods:
        sys.exit("No hay codigos de '%s': crea alguno con 'codigos'." % a.producto)
    nombre = a.nombre or a.producto.capitalize()
    info = {'producto': a.producto, 'nombre': nombre, 'autor': a.autor, 'url': a.url, 'licencia': a.licencia, 'version': a.version,
            'unico': bool(getattr(a, 'unico', False))}          # [PACK228] un personaje: uno por set
    with open(a.widget, 'rb') as f:
        out = N['tienda_empaquetar'](f.read(), info, cods, seed, kid, _aviso(nombre))
    with open(a.salida, 'wb') as f:
        f.write(out)
    man, enc = N['tienda_leer'](a.salida, N['TIENDA_CLAVES'])
    assert N['tienda_abrir'](man, enc, cods[0]) is not None
    print("%s: %s (%d codigos, %.1f MB)" % (a.salida, nombre, len(cods), len(out) / 1048576.0))


def cmd_comprobar(a, N):
    try:
        man, enc = N['tienda_leer'](a.archivo, N['TIENDA_CLAVES'])
    except N['TiendaError'] as e:
        sys.exit("NO: %s" % e)
    print("Firma buena (clave %s): %s de %s, %d codigos, version %s" % (man['clave'], man['nombre'], man.get('autor'), len(man['codigos']), man.get('version')))
    if a.codigo:
        c, why = N['tienda_forma'](a.codigo, man['producto'])
        if c is None:
            sys.exit("El codigo esta mal escrito (%s)" % why)
        print("El codigo lo abre" if N['tienda_abrir'](man, enc, c) else "Ese codigo NO lo abre")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Preparar widgets para venderlos")
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('claves')
    s.add_argument('--carpeta', required=True)
    s.add_argument('--id', default='valivan-1')
    s = sub.add_parser('codigos')
    s.add_argument('--carpeta', required=True)
    s.add_argument('--producto', required=True)
    s.add_argument('--cuantos', type=int, default=500)
    s = sub.add_parser('empaquetar')
    s.add_argument('--carpeta', required=True)
    s.add_argument('--producto', required=True)
    s.add_argument('--widget', required=True)
    s.add_argument('--salida', required=True)
    s.add_argument('--nombre', default='')
    s.add_argument('--autor', default='')
    s.add_argument('--url', default='')
    s.add_argument('--licencia', default='')
    s.add_argument('--version', default='1')
    s.add_argument('--clave', default='')
    s.add_argument('--unico', action='store_true', help='un personaje: solo puede haber uno en cada set')
    s = sub.add_parser('comprobar')
    s.add_argument('archivo')
    s.add_argument('codigo', nargs='?')
    s.add_argument('--app', default=APP)
    a = ap.parse_args(argv)
    N = nucleo(getattr(a, 'app', APP))
    {'claves': cmd_claves, 'codigos': cmd_codigos, 'empaquetar': cmd_empaquetar, 'comprobar': cmd_comprobar}[a.cmd](a, N)


if __name__ == '__main__':
    main()
