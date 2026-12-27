# t259.py
# [PACK259] Los widgets de otro PC que se quedaban en «la copia todavia no ha llegado»: dos equipos de verdad (este proceso es A, B es
# otro proceso) por un servidor MQTT minimo.
# 1) B se reinicia sin las imagenes de un widget de A: al volver, las pide otra vez y lo tiene entero (antes se quedaba asi para siempre).
# 2) El servidor pierde la ficha de un widget de A y B no la tiene: B se la pide a A, que se la vuelve a mandar.
# 3) En el mapa, el clic en un widget que aun no ha llegado dice que falta y lo pide en ese momento.
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(H, 't240.py'), encoding='utf-8').read().split("# ---- el equipo A: tres notas y una con imagen")[0]
_extra = r"""            elif c[0] == 'olvidar_imgs':
                rec = sy.estado(c[1], c[2])
                for s_ in sy._shas(rec):
                    try:
                        os.remove(sy.asset_ruta(s_))
                    except OSError:
                        pass
                sy.idx['replica'][c[1]][c[2]]['listo'] = False
                sy._guardar_ya()
                r = {'ok': True, 'n': len(sy._shas(rec))}
            elif c[0] == 'olvidar':
                sy.idx['replica'][c[1]].pop(c[2], None)
                sy._guardar_ya()
                r = {'ok': True}
            elif c[0] == 'salir':"""
assert _src.count("            elif c[0] == 'salir':") == 1
exec(_src.replace("            elif c[0] == 'salir':", _extra))

ok(wa.APP_PACK >= 259, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda t, *a, **k: None
while len(mgr.widgets) < 2:
    mgr.add_new_widget()
    esperar(lambda: False, 0.05)
ids = list(mgr.widgets)
img = QImage(120, 80, QImage.Format_ARGB32)
img.fill(QColor(200, 60, 90))
os.makedirs(os.path.join(wa.ROOT_DATA_DIR, 'images'), exist_ok=True)
img.save(os.path.join(wa.ROOT_DATA_DIR, 'images', 'foto_a.png'))
for k, wid in enumerate(ids):
    w = mgr.widgets[wid]
    td = json.loads(json.dumps(w.current_template_data))
    td['layer1']['content'] = 'A nota %d' % k
    if k == 1:
        td['layer2'] = dict(td['layer2'], type='png', content=wa.DATA_DIRNAME + '/images/foto_a.png')
    w.load_template_data(td)
    w._save_changes_to_manager()
mgr.save_global_state()
W_TXT, W_IMG = ids
link = mgr.disp_link()
CODIGO = wa.disp_codigo_nuevo()
link.unirse(CODIGO)
ok(esperar(link.conectado, 8), 'A en el grupo')
sy = mgr.disp_sync()
ok(esperar(lambda: all(int(sy.idx['propios'].get(w_, {}).get('v', 0)) >= 1 for w_ in ids), 15), 'A tiene la ficha de sus widgets')
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and len(s['widgets']) >= 2, 40)
ok(sb is not None, 'B se une al grupo')
YA, YB = link.yo, sb['yo']
sb = B.esperar(lambda s: all(s['replica'].get('%s/%s' % (YA, w_), {}).get('listo') for w_ in ids), 40)
ok(sb is not None and sb['replica']['%s/%s' % (YA, W_IMG)]['img_ok'], 'a B le llegan los widgets de A, con su imagen')

# ---- 1) B se reinicia sin las imagenes de un widget de A
r = B.cmd('olvidar_imgs %s %s' % (YA, W_IMG))
ok(r.get('ok') and r.get('n', 0) >= 1, 'B pierde las imagenes de un widget de A (como si se hubiera apagado mientras llegaban)')
B.parar()
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and s['replica'].get('%s/%s' % (YA, W_IMG), {}).get('listo') and s['replica']['%s/%s' % (YA, W_IMG)]['img_ok'], 45)
ok(sb is not None, 'al volver a encenderse, las pide otra vez y lo tiene entero (antes se quedaba asi para siempre)')

# ---- 2) el servidor pierde la ficha de un widget de A, y B no la tiene
r = B.cmd('olvidar %s %s' % (YA, W_TXT))
ok(r.get('ok'), 'B no tiene la ficha de un widget de A')
B.parar()
with br.lock:
    quitadas = [k_ for k_ in list(br.retained) if k_.endswith('/w/' + W_TXT)]
    for k_ in quitadas:
        br.retained.pop(k_, None)
ok(quitadas, 'y el servidor la ha perdido')
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'] and s['replica'].get('%s/%s' % (YA, W_TXT), {}).get('listo'), 60)
ok(sb is not None and sb['replica']['%s/%s' % (YA, W_TXT)]['texto'] == 'A nota 0', 'B se la pide a A, que se la vuelve a mandar (con su contenido)')

# ---- 3) en el mapa de A: el clic en un widget de B que aun no ha llegado dice que falta y lo pide ya
ok(esperar(lambda: (link.equipos.get(YB) or {}).get('mesa'), 15), 'A ve la mesa de B')
wb = next(w_ for w_ in (sy.idx['replica'].get(YB) or {}))
sy.idx['replica'][YB].pop(wb, None)
sy._t_reclamo = time.monotonic() + 3600            # (que no lo pida solo: lo pide el clic)
with br.lock:
    for k_ in [k_ for k_ in list(br.retained) if k_.endswith('/w/' + wb)]:
        br.retained.pop(k_, None)
win = mgr.show_mapa()
esperar(lambda: False, 0.3)
win.ver_equipo(YB)
msg = win._que_falta(wb)
ok('se le acaba de pedir' in msg, 'el aviso dice que falta y que se le ha pedido: %r' % msg)
ok(esperar(lambda: sy.replica_lista(YB, wb), 30), 'y llega enseguida')
ok('ya ha llegado' in win._que_falta(wb), 'despues, el aviso dice que ya esta')
win.close()
B.parar()
print('FIN OK')
