# t280.py
# [PACK280] El calendario LED viene con el programa: pagina, dos modelos con marco, y no pisa lo del usuario.
import sys, os, json, hashlib
D = sys.argv[1]
exec(open(D + '/head.py').read())


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


pag = os.path.join(wa.HTML_DIR, wa._WA_CAL_REL)
mk = os.path.join(wa.DATA_DIR, '.calendar_seed_done')
tps = [os.path.join(wa.TEMPLATES_DIR, n + '.json') for n in ('Calendario LED (mes)', 'Calendario LED (d\u00eda)')]
mgr = wa.WidgetManager(app, None)
ok(os.path.isfile(pag) and 'calendario_led.html' in open(pag, encoding='utf-8').read(200), 'la pagina esta en html/')
for tp, modo in zip(tps, '01'):
    d = json.load(open(tp, encoding='utf-8'))
    im = d['layer1']['content']
    ok(d['layer2']['type'] == 'web' and d['layer2']['content'].endswith('calendario_led.html') and d['layer2']['web_state']['ls']['calMode'] == modo, os.path.basename(tp) + ': pagina y modo')
    ok(d['layer1']['type'] == 'png' and d.get('frame_shape') and os.path.isfile(wa._abs_path(im) if hasattr(wa, '_abs_path') else os.path.join(wa.ROOT_DATA_DIR, im.split('/', 1)[1])), '  con su marco: ' + im)
rt = os.path.join(wa.TEMPLATES_DIR, 'Reloj LED.json'); d = json.load(open(rt, encoding='utf-8'))
ok(d['frame_shape']['color'] == '#303030' and d['layer1']['image_effects']['hue'] == 218 and d['layer2']['type'] == 'web', 'el reloj, con el marco oscuro')
d['frame_shape']['color'] = '#ff0000'; json.dump(d, open(rt, 'w', encoding='utf-8')); os.remove(os.path.join(wa.DATA_DIR, '.html_frame2_done')); mgr._marco_reloj()
ok(json.load(open(rt, encoding='utf-8'))['frame_shape']['color'] == '#ff0000', 'un marco cambiado por el usuario no se toca')
# borrado: no vuelve
os.remove(tps[0]); mgr._seed_calendar(); ok(not os.path.exists(tps[0]), 'si lo borras, no vuelve')
# una pagina cambiada por el usuario no se toca; la antigua conocida, si
open(pag, 'w').write('mia'); os.remove(mk); mgr._seed_calendar(); ok(open(pag).read() == 'mia', 'tu pagina no se pisa')
wa._WA_CAL_VIEJO = hashlib.sha256(b'mia').hexdigest(); os.remove(mk); mgr._seed_calendar()
ok('calendario_led.html' in open(pag, encoding='utf-8').read(200) and open(pag + '.anterior').read() == 'mia', 'la version antigua se cambia y queda copia')
print('FIN OK'); sys.stdout.flush(); os._exit(0)
