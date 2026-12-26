# t255.py
# [PACK255] El arbol de Navidad de regalo y como ofrece Tim (al tercer clic, una sola vez, y no a quien ya lo tiene).
import sys, os, json, time, datetime, hashlib
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
R = os.environ['WA_REPO']
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd, webs = [], []
mgr._osd = lambda t, *a, **k: osd.append(t)
wa.tienda_abrir_web = lambda u=None: webs.append(u)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
it = wa.REGALOS['arbol']
ok(sha(R + '/defaults/regalos/arbol.wawidget') == it['sha256'] and sha(R + '/defaults/regalos/tim.png') == wa.REGALO_TIM_PNG[1], 'las huellas del codigo son las de los archivos')
d = datetime.date
ok(wa.regalo_temporada(d(2026, 12, 27)) and wa.regalo_temporada(d(2027, 1, 6)) and not wa.regalo_temporada(d(2027, 1, 7)) and not wa.regalo_temporada(d(2026, 11, 30)), 'la temporada')

# sin el archivo del programa: se baja (aqui, de mentira) y se comprueba la huella
os.environ.pop('WA_OFFLINE', None)
good = open(R + '/defaults/regalos/arbol.wawidget', 'rb').read()
ask = []
wa._tienda_get = lambda u, lim: ask.append(u) or b'otra cosa'
ok(wa.regalo_archivo(it['archivo'], it['sha256']) is None and ask, 'algo que no es el arbol no se acepta')
wa._tienda_get = lambda u, lim: ask.append(u) or good
p = wa.regalo_archivo(it['archivo'], it['sha256'])
ok(p and p.startswith(wa.TIENDA_DIR) and ask[-1] == wa.UPDATE_BASE + 'regalos/arbol.wawidget', 'se baja de la web')
n = len(ask); ok(wa.regalo_archivo(it['archivo'], it['sha256']) == p and len(ask) == n, 'la segunda vez ya no se baja')
os.environ['WA_OFFLINE'] = '1'

m = mgr._build_tienda_menu(None)
tx = [a.text() for a in m.actions()]
ok(any('rbol' in t for t in tx) and any('Conocer a Tim' in t for t in tx), 'en el menu de la tienda (%s)' % tx)
import shutil; os.makedirs(D + '/defaults', exist_ok=True); shutil.copytree(R + '/defaults/regalos', D + '/defaults/regalos')
w = mgr.regalo_poner('arbol'); settle(20)
win = mgr.widgets[w]
ok(w and win.isVisible() and win._l2_anim is not None and wa.anim_roles(win._l2_anim) == {'encima': 'rapidas', 'clic': 'ola', 'doble': 'todas'}, 'el arbol sale, animado')
ag = app.primaryScreen().availableGeometry()
ok(ag.contains(win.frameGeometry().center()), 'dentro de la pantalla (%s)' % win.frameGeometry())
i0 = win._l2_anim_idx; settle(40); ok(win._l2_anim_idx != i0, 'se mueve')
ok(mgr.regalo_poner('arbol') == w and 'ya estaba' in osd[-1], 'pedirlo otra vez no pone dos')
mgr.toggle_widget_enabled(w, force_state=False); settle(3); mgr.regalo_poner('arbol'); settle(3)
ok(mgr.global_state[w].get('enabled', True), 'si estaba oculto, lo ensena')

shot = os.environ.get('WA_SHOT')
if shot: win.grab().save(shot + '/arbol.png')
pet = win._pet
def clic():
    win.anim_runtime(att='quieto', idx=0); pet.state = 'idle'; pet.pending = None
    assert pet.clicked()
clic(); clic(); settle(5)
ok(wa.regalo_estado().get('clics') == 2 and not wa.regalo_estado().get('ofrecido'), 'dos clics: aun nada')
ok(win._l2_anim_att == 'ola', 'con el clic, una ola de luz')
mgr._tienda_ocupado = lambda: True
clic(); QTest.qWait(2100); settle()
ok(getattr(mgr, '_regalo_dlg', None) is None and not wa.regalo_estado().get('ofrecido'), 'si estas con otra cosa, espera al siguiente clic')
mgr._tienda_ocupado = lambda: False
clic(); QTest.qWait(2100); settle()
dlg = mgr._regalo_dlg
ok(dlg is not None and dlg.isVisible() and wa.regalo_estado().get('ofrecido'), 'luego sale la ventanita')
if shot: dlg.grab().save(shot + '/ventanita.png')
dlg.b_no.click(); settle(10)
ok(mgr._regalo_dlg is None and not webs, '«Ahora no» la cierra')
for _ in range(4): clic()
QTest.qWait(2100); settle()
ok(mgr._regalo_dlg is None, 'y no vuelve a salir')
wa.regalo_guardar({'clics': 5}); dlg = mgr.regalo_ofrecer(); dlg.b_tim.click(); settle(10)
ok(webs == [wa.REGALO_TIM_URL], '«Conocer a Tim» abre su pagina')
wa.regalo_guardar({'clics': 5}); wa.tienda_compras_guardar({'tim': {'codigo': 'x'}})
clic(); QTest.qWait(2100); settle()
ok(mgr._regalo_dlg is None and mgr.regalo_ofrecer() is None, 'a quien ya tiene Tim, no')
mgr.global_state[w]['template_data']['regalo'].pop('version')
w2 = mgr.regalo_poner('arbol'); settle(10)
ok(w2 and w2 != w and w not in mgr.global_state and mgr.global_state[w2]['template_data']['regalo']['version'] == 2, 'el arbol de antes se cambia por el nuevo')
m = mgr._build_tienda_menu(None)
ok(not any('Conocer a Tim' in a.text() for a in m.actions()), 'ni en el menu')
print('FIN OK')
