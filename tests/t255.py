# t255.py
# [PACK255] El arbol de Navidad de regalo. [PACK257] Tim se asoma por detras y se va; un clic en el abre la tienda. Sonidos de los
# personajes. "Instalar el arbol" (--regalo arbol): el arbol solo en el escritorio, sin preguntas.
import sys, os, json, time, datetime, hashlib, shutil, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtCore import QPoint
R = os.environ['WA_REPO']
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
it = wa.REGALOS['arbol']
ok(sha(R + '/defaults/regalos/arbol.wawidget') == it['sha256'], 'la huella del codigo es la del archivo')
wavs = {f: sha(R + '/defaults/sonidos/' + f) for f in os.listdir(R + '/defaults/sonidos') if f.endswith('.wav')}
ok(wavs == wa.SONIDOS_WEB, 'y las de los sonidos')
d = datetime.date
ok(wa.regalo_temporada(d(2026, 12, 27)) and wa.regalo_temporada(d(2027, 1, 6)) and not wa.regalo_temporada(d(2027, 1, 7)) and not wa.regalo_temporada(d(2026, 11, 30)), 'la temporada')

# ---- el instalador de regalo: --regalo arbol
ok(wa.wa_regalo_args(['x', '--regalo', 'arbol']) == ['arbol'] == wa.wa_regalo_args(['x', '--regalo=arbol']) and wa.wa_regalo_args(['x', '--regalo', 'otro']) == [], '--regalo arbol')
av = sys.argv; sys.argv = ['x', '--regalo', 'arbol', '--otra']; ok(wa._restart_args() == ['--otra'], 'al reiniciar no se vuelve a pedir'); sys.argv = av
os.makedirs(wa.PROFILES_DIR, exist_ok=True)
demo = {'w_demo': {'template_data': {'geometry': {'x': 90, 'y': 90}, 'layer1': {'type': 'text', 'content': 'demo'}}, 'enabled': True}, 'current_profile': 'Bienvenida'}
json.dump(demo, open(wa.GLOBAL_STATE_FILE, 'w')); json.dump(demo, open(os.path.join(wa.PROFILES_DIR, 'Bienvenida.json'), 'w'))
wa.FIRST_RUN = True
ok(wa.tienda_primer_arranque(['arbol']), 'primer arranque con el regalo: como el de Tim')
mgr = wa.WidgetManager(app, None)
settle()
osd, webs, suena = [], [], []
mgr._osd = lambda t, *a, **k: osd.append(t)
wa.tienda_abrir_web = lambda u=None: webs.append(u)
sonar0 = wa.sonar
wa.sonar = lambda q, p, bucle=False: suena.append((q, p, bucle))
ok(not mgr.widgets and mgr.ui_simple(), 'sin las notas de demostracion y en modo sencillo')

# ---- el archivo: del programa o de la web, con la huella buena
os.environ.pop('WA_OFFLINE', None)
good, ask = open(R + '/defaults/regalos/arbol.wawidget', 'rb').read(), []
wa._tienda_get = lambda u, lim: ask.append(u) or b'otra cosa'
ok(wa.regalo_archivo(it['archivo'], it['sha256']) is None and ask, 'algo que no es el arbol no se acepta')
def web(u, lim):
    ask.append(u); n = u.rsplit('/', 1)[1]
    return good if n.endswith('.wawidget') else open(R + '/defaults/sonidos/' + n, 'rb').read()
wa._tienda_get = web
p = wa.regalo_archivo(it['archivo'], it['sha256'])
ok(p and p.startswith(wa.TIENDA_DIR) and ask[-1] == wa.UPDATE_BASE + 'regalos/arbol.wawidget', 'se baja de la web')
h = wa.sonidos_traer('tim'); h.join(20)
ok(len(wa.sonidos_de('tim', 'clic')) == 3 and len(wa.sonidos_de('tim', 'andar')) == 4 and wa.sonidos_traer('tim') is None, 'los sonidos, tambien, y una sola vez')
os.environ['WA_OFFLINE'] = '1'
os.makedirs(wa.DATA_DIR + '/sonidos', exist_ok=True); shutil.copy(R + '/defaults/sonidos/tim-salir.wav', wa.DATA_DIR + '/sonidos/tim-clic.wav')
ok([os.path.dirname(x) for x in wa.sonidos_de('tim', 'clic')] == [os.path.join(wa.DATA_DIR, 'sonidos')], 'el tuyo manda sobre el del programa')
os.remove(wa.DATA_DIR + '/sonidos/tim-clic.wav')
sonar0('tim', 'clic'); sonar0('nadie', 'clic'); settle(5)
ok(True, 'hacer sonar no rompe nada (ni sin tarjeta de sonido)')

# ---- el arbol
wa.REGALO_ARRANQUE = True
w = mgr.regalo_poner('arbol'); settle(20)
win = mgr.widgets[w]; pet = win._pet
ok('Valivan te regala' in osd[-1], 'dice de quien es')
ok(win.isVisible() and wa.anim_roles(win._l2_anim) == {'encima': 'rapidas', 'clic': 'ola', 'doble': 'todas'}, 'el arbol sale, con sus luces')
ok(app.primaryScreen().availableGeometry().contains(win.frameGeometry().center()), 'dentro de la pantalla')
i0 = win._l2_anim_idx; settle(40); ok(win._l2_anim_idx != i0, 'se mueven')
ok(mgr.regalo_poner('arbol') == w and 'ya estaba' in osd[-1], 'pedirlo otra vez no pone dos')

# ---- el primer dia, solo; al dia siguiente, Tim
rg = win.current_template_data['regalo']; hoy = time.mktime((2026, 12, 28, 18, 0, 0, 0, 0, -1))
ok(abs(mgr.global_state[w]['template_data']['regalo'].get('desde', 0) - time.time()) < 60, 'se apunta cuando se puso')
T = lambda d, h: wa.regalo_toca_tim({'regalo': {'id': 'arbol', 'desde': d}}, h)
ok(not T(hoy, hoy + 3600) and not T(hoy + 5.5 * 3600, hoy + 7 * 3600) and T(hoy, hoy + 16 * 3600) and wa.regalo_toca_tim({'regalo': {'id': 'arbol'}}), 'Tim, al dia siguiente (y no a los diez minutos si se puso de noche)')
pet._tim_t = 0; pet._poll(); m = mgr._build_tienda_menu(None)
ok(win._l2_anim_att != 'asoma' and not any('Tim' in a.text() for a in m.actions()), 'el primer dia no sale ni se le nombra')
for x in (win.current_template_data, mgr.global_state[w]['template_data']): x['regalo']['desde'] = 0

# ---- Tim se asoma y se va
class Cur:
    p = QPoint(-500, -500)
    @staticmethod
    def pos(): return QPoint(Cur.p)
wa.QCursor = Cur
app.setQuitOnLastWindowClosed(False)
pet.t.stop(); win._l2_anim_paused = False
def poll(): pet._poll()
now = time.monotonic()
pet._tim_t = None; pet.last_cur = None; poll()
ok(win._l2_anim_att == 'quieto' and 5 < pet._tim_t - now < 9, 'la primera vez, a los pocos segundos')
pet.to_idle(); pet._tim_t = now - 1; poll()
ok(win._l2_anim_att == 'asoma' and pet._tim_t - now > 45 and suena == [('tim', 'asoma', False)], 'se asoma (y la primera vez se le oye)')
sitio = win.mapToGlobal(QPoint(int(win.width() * .74), int(win.height() * .76))); arriba = win.mapToGlobal(QPoint(int(win.width() * .42), int(win.height() * .5)))
win.anim_runtime(idx=0); ok(not pet._tim_fuera(sitio), 'aun escondido, no cuenta')
win.anim_runtime(idx=16); win._update_window_mask_now()
ok(pet._tim_fuera(sitio) and not pet._tim_fuera(arriba) and win._hit_at(win.mapFromGlobal(sitio)), 'asomado, se le puede hacer clic')
shot = os.environ.get('WA_SHOT')
if shot: win.grab().save(shot + '/asoma.png')
Cur.p = arriba; webs.clear(); pet.clicked(); ok(not webs, 'un clic en el arbol no abre nada')
pet.pending = None
Cur.p = sitio; suena.clear(); pet.clicked(); pet.clicked()
ok(webs == [wa.REGALO_TIM_URL] and suena == [('tim', 'tienda', False)], 'un clic en Tim: a la tienda, una sola vez aunque sea doble')
win.anim_runtime(idx=30); poll(); ok(win._l2_anim_idx == 10, 'con el raton encima, espera')
Cur.p = QPoint(-500, -500); win.anim_runtime(idx=39); pet.react_until = 0; poll(); poll()
ok(win._l2_anim_att == 'quieto', 'y se va')
win.anim_runtime(idx=0); win._update_window_mask_now(); ok(not win._hit_at(win.mapFromGlobal(sitio)), 'cuando no esta, ahi se pulsa lo de debajo')

# ---- sonido apagado, y quien ya tiene a Tim
mgr.anim_set(w, sound=False); ok(pet.suena('clic') is None, 'sin sonido')
mgr.anim_set(w, sound=True)
wa.tienda_compras_guardar({'tim': {'codigo': 'x'}})
pet._tim_t = time.monotonic() - 1; pet.to_idle(); poll()
ok(win._l2_anim_att == 'quieto', 'si ya tienes a Tim, no se asoma')
m = mgr._build_tienda_menu(None); ok(not any('Conocer a Tim' in a.text() for a in m.actions()), 'ni sale en el menu')

# ---- los papeles de Tim suenan
td = mgr.global_state[w]['template_data']; td['tienda'] = {'producto': 'tim', 'nombre': 'Tim'}; win.current_template_data = td
suena.clear(); pet.state = 'idle'; pet.pending = None; win.anim_runtime(att='quieto', idx=0); pet.clicked('clic'); pet.state = 'idle'; win.anim_runtime(att='quieto', idx=0); pet.clicked('doble'); pet.suena('andar')
ok([x[:2] for x in suena] == [('tim', 'clic'), ('tim', 'doble'), ('tim', 'andar')], 'clic, doble clic y pasitos (%s)' % suena)
td.pop('tienda')
# [PACK264] un arbol de una version anterior se cambia solo, en su sitio y con sus opciones
n_, i_ = [x for x in win._l2_anim['att'] if x['name'] == 'asoma'][0]['count'], win._l2_anim
ok(n_ == 40 and [x['count'] for x in i_['att'] if x['name'] in ('ola', 'todas')] == [20, 30], 'el arbol que se tuerce')
td['regalo']['version'] = 3; td['regalo']['desde'] = 77; td['geometry'].update(x=211, y=133); td['layer2']['anim']['sound'] = False; mgr.global_state[w]['template_data'] = td
no, wa.regalo_archivo = wa.regalo_archivo, lambda *a, **k: None
ok(mgr.regalo_poner('arbol') == w and w in mgr.global_state, 'sin conexion no se pierde el que hay')
wa.regalo_archivo = no
ok(mgr.regalos_al_dia(), 'hay uno que cambiar'); settle(80)
w2 = [k for k, v in mgr.global_state.items() if isinstance(v, dict) and wa.regalo_de(v.get('template_data'))]; ok(len(w2) == 1, 'solo queda uno'); w2 = w2[0]
g2 = mgr.global_state[w2]['template_data']; ok((g2['geometry']['x'], g2['geometry']['y'], g2['layer2']['anim'].get('sound')) == (211, 133, False), 'en su sitio y sin sonido, como estaba'); ok(g2['regalo']['desde'] == 77 and g2['regalo']['autor'] == 'Valivan', 'y sin volver a contar los dias')
ok(not mgr.regalos_al_dia(), 'y ya no hay nada que cambiar')
ok(w2 and w2 != w and w not in mgr.global_state and mgr.global_state[w2]['template_data']['regalo']['version'] == it['version'], 'el arbol de antes se cambia por el nuevo')
print('FIN OK')
