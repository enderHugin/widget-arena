# t241.py
# [PACK241] Todo mas sencillo: enlazar con un codigo corto (8 letras, 10 minutos) entre dos Widget Arena de verdad (dos procesos)
# y "Ver mi otro ordenador" (pantalla completa, lupa, Esc para salir; lo demas en Mas opciones). En la bandeja, las dos entradas.
import sys, os, json, time, shutil, subprocess, threading, queue, socket
D = sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__))
os.environ['WA_SINCRO_ESCANEO'] = '400'
os.environ['WA_SINCRO_QUIETO'] = '0.5'
os.environ['WA_SINCRO_SUBIDA'] = '150'
os.environ['WA_CITA_ESPERA'] = '4'
exec(open(os.path.join(H, 't237.py')).read().split("exec(open(D + '/head.py').read())")[0].split("SHOTS = os.environ.get('WA_SHOTS')", 1)[1])   # MiniBroker
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def esperar(cond, seg=20.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        try:
            if cond():
                return True
        except Exception:
            pass
        QTest.qWait(30)
    return bool(cond())


# ---- 1) el codigo corto
c = wa.disp_cita_nueva()
ok(len(c) == 8 and wa.disp_cita_forma(c) == c, 'un codigo corto: 8 letras o numeros')
ok(wa.disp_cita_forma(' ' + wa.disp_cita_bonita(c).lower() + ' ') == c, 'se acepta con espacios y en minusculas (%s)' % wa.disp_cita_bonita(c))
ok(wa.disp_cita_forma('ABCD') is None and wa.disp_cita_forma('ABCD-EFGU') is None, 'mal escrito no vale (corto, o con la U)')
k1, k2 = wa.DispCitaClaves(c), wa.DispCitaClaves(wa.disp_cita_nueva())
ok(k1.tema != k2.tema and c not in k1.tema and k1.tema == wa.DispCitaClaves(c).tema, 'el tema sale del codigo y no lo deja ver')

br = MiniBroker()
os.environ['WA_DISP_SERVIDOR'] = '127.0.0.1:%d' % br.port
D2 = D + '_b'
os.makedirs(D2, exist_ok=True)
for f in ('widget_arena.py', 'herramientas.py', 'pyi_update.py', 'head.py'):
    if os.path.exists(os.path.join(D, f)):
        shutil.copy(os.path.join(D, f), D2)
B_SCRIPT = r'''
import sys, os, json, threading, queue
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import QTimer
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
res = []
link.cita_hecha.connect(lambda b, t: res.append([b, t]))
q = queue.Queue()
def leer():
    for line in sys.stdin:
        q.put(line.strip())
threading.Thread(target=leer, daemon=True).start()
def tick():
    while not q.empty():
        c = q.get().split(' ', 1)
        r = {}
        try:
            if c[0] == 'estado':
                sy = mgr.disp_sync()
                r = {'yo': link.yo, 'enlazado': link.enlazado(), 'codigo': link.cfg.get('codigo'), 'conectado': link.conectado(),
                     'cita': res[-1] if res else None, 'replica': sum(len(v) for v in sy.idx['replica'].values()) if sy else 0}
            elif c[0] == 'cita':
                r = {'ok': link.usar_cita(c[1])}
            elif c[0] == 'salir':
                mgr.safe_quit(); r = {'ok': True}
        except Exception as ex:
            import traceback; r = {'error': repr(ex), 'tb': traceback.format_exc()[-500:]}
        print('R ' + json.dumps(r), flush=True)
t = QTimer(); t.timeout.connect(tick); t.start(50)
app.exec()
'''
open(os.path.join(D2, 'b_script.py'), 'w').write(B_SCRIPT)
env = dict(os.environ)
env.update({'WIDGET_ARENA_DATA': os.path.join(D2, 'datos'), 'WIDGET_ARENA_CACHE_DIR': os.path.join(D2, 'cache'), 'QT_QPA_PLATFORM': 'offscreen'})
P = subprocess.Popen([sys.executable, '-u', os.path.join(D2, 'b_script.py'), D2], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, env=env, text=True, bufsize=1)
QB = queue.Queue()
threading.Thread(target=lambda: [QB.put(json.loads(l[2:])) for l in P.stdout if l.startswith('R ')], daemon=True).start()


def bcmd(c, seg=30):
    P.stdin.write(c + '\n')
    P.stdin.flush()
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        try:
            return QB.get(timeout=0.05)
        except queue.Empty:
            pass
    raise AssertionError('B no contesta a %s' % c)


def besperar(cond, seg=30):
    t = time.monotonic()
    last = None
    while time.monotonic() - t < seg:
        last = bcmd('estado')
        if cond(last):
            return last
        esperar(lambda: False, 0.3)
    print('   (B dice: %s)' % json.dumps(last)[:500])
    return None


# ---- 2) A ofrece un codigo corto (sin estar enlazado: se crea su grupo)
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda t, *a, **k: None
while len(mgr.widgets) < 3:
    mgr.add_new_widget()
    esperar(lambda: False, 0.05)
link = mgr.disp_link()
ok(not link.enlazado(), 'A no esta enlazado con nadie')
dlg = mgr.show_enlazar()
codigo_corto = link.cita_ofrecida()
ok(codigo_corto and dlg.l_cod.text() == wa.disp_cita_bonita(codigo_corto), 'la ventana de enlazar ensena un codigo corto: %s' % dlg.l_cod.text())
ok(link.enlazado(), 'y A ya tiene su grupo')
ok(esperar(lambda: any(k_.startswith('wa/v1/cita/') for k_ in br.retained), 8), 'el codigo esta esperando en el servidor')
cita_k = next(k_ for k_ in br.retained if k_.startswith('wa/v1/cita/'))
ok(link.cfg['codigo'].encode() not in br.retained[cita_k], 'cifrado: el servidor no ve el codigo largo del grupo')
esperar(lambda: False, 2.0)
ok(not any('/w/' in k_ for k_ in br.retained), 'sin otro equipo, A no manda sus widgets a nadie')

# ---- 3) B escribe mal un codigo: se le dice
sb = besperar(lambda s: s['yo'], 40)
ok(sb is not None and not sb['enlazado'], 'B arranca, sin enlazar')
bcmd('cita ZZZZ ZZZZ')
sb = besperar(lambda s: s['cita'] is not None, 20)
ok(sb is not None and sb['cita'][0] is False and 'No encuentro' in sb['cita'][1], 'un codigo que no existe: "%s..."' % (sb['cita'][1][:40] if sb else ''))
r = bcmd('cita XY')
ok(r.get('ok') is False, 'uno mal escrito se rechaza al momento')

# ---- 4) B escribe el bueno (en minusculas y con espacio): se enlazan
bcmd('cita ' + wa.disp_cita_bonita(codigo_corto).lower())
sb = besperar(lambda s: s['enlazado'] and s['codigo'] == link.cfg['codigo'], 30)
ok(sb is not None, 'B escribe el codigo de A y queda en su grupo')
ok(sb['cita'][0] is True and 'Enlazado' in sb['cita'][1], 'a B se le dice: "%s"' % sb['cita'][1])
ok(esperar(lambda: 'Enlazado' in dlg.l_msg.text(), 15), 'y en la ventana de A: "%s"' % dlg.l_msg.text())
ok(dlg.b_ver.isVisible(), 'con un boton para ver el otro ordenador')
ok(esperar(lambda: not any(k_.startswith('wa/v1/cita/') for k_ in br.retained), 5), 'el codigo corto se borra del servidor (ya no hace falta)')
ok(link.cita_ofrecida() is None, 'y ya no vale')
sb = besperar(lambda s: s['replica'] >= 3, 40)
ok(sb is not None, 'ahora si: a B le llegan los widgets de A (%d)' % (sb or {}).get('replica', 0))
dlg.close()

# ---- 5) un codigo corto caduca
os.environ['WA_CITA_SEGUNDOS'] = '2'
c2 = link.ofrecer_cita()
ok(esperar(lambda: any(k_.startswith('wa/v1/cita/') for k_ in br.retained), 5), 'otro codigo corto, esperando')
ok(esperar(lambda: link.cita_ofrecida() is None and not any(k_.startswith('wa/v1/cita/') for k_ in br.retained), 6), 'a su tiempo caduca y se borra del servidor')
os.environ.pop('WA_CITA_SEGUNDOS')

# ---- 6) Ver mi otro ordenador
ok(esperar(lambda: any((link.equipos[e].get('mesa') for e in link.equipos)), 15), 'A ya tiene la mesa de B')
mgr.ver_otro_ordenador()                         # [PACK251] espera a lo de tus ordenadores; con uno solo, lo abre
ok(esperar(lambda: getattr(mgr, '_mapa_win', None) is not None and mgr._mapa_win.isVisible() and mgr._mapa_win.sencillo, 8), 'Ver mi otro ordenador abre el mapa sencillo')
win = mgr._mapa_win
esperar(lambda: False, 0.5)
ok(win is not None and win.sencillo and win.equipo == sb['yo'], 'Ver mi otro ordenador abre el de B')
ok(win.isFullScreen() and not win._bar1.isVisible() and not win._bar2.isVisible() and not win.estado.isVisible(), 'a pantalla completa y sin botones')
ok(win.lienzo.lupa, 'con la lupa: mover el raton recorre')
ok(win.lienzo.aviso is not None and 'Esc' in win.lienzo.aviso[0], 'y al abrir lo explica: "%s"' % win.lienzo.aviso[0])
ok(win.windowTitle().startswith('Ver '), 'titulo: %s' % win.windowTitle())
wb = win.lienzo._orden[0]
win.lienzo.entrar(wb)
esperar(lambda: win.lienzo.dentro is not None and win.lienzo.dentro['e'] == 1.0, 3)
QTest.keyClick(win.lienzo, Qt.Key_Escape)
ok(win.isVisible() and (win.lienzo.dentro is None or win.lienzo.dentro['obj'] == 0.0), 'Esc dentro de un widget: sale del widget')
esperar(lambda: win.lienzo.dentro is None, 3)
QTest.keyClick(win.lienzo, Qt.Key_Escape)
ok(esperar(lambda: not win.isVisible(), 3), 'Esc otra vez: sale de todo')
win = mgr.show_mapa()
esperar(lambda: False, 0.3)
ok(not win.sencillo and win._bar2.isVisible() and not win.isFullScreen(), 'el mapa de siempre sigue con todos sus botones')
win.modo_sencillo(True)
ok(win.sencillo and win.isFullScreen(), 'y se puede pasar al sencillo')
win.modo_sencillo(False)
ok(not win.sencillo and win._bar1.isVisible(), 'y volver')
win.close()

# ---- 7) la bandeja
mgr.build_tray_menu()
txts = [a.text() for a in mgr.tray_icon.contextMenu().actions()] if getattr(mgr, 'tray_icon', None) and mgr.tray_icon.contextMenu() else []
txts = [t_.replace('&', '').split('\t')[0] for t_ in txts]
ok(not txts or ('Ver mi otro ordenador' in txts and 'Enlazar con otro ordenador...' in txts), 'en la bandeja: Ver mi otro ordenador y Enlazar con otro ordenador (%d entradas)' % len(txts))
try:
    bcmd('salir', 10)
except AssertionError:
    pass
try:
    P.wait(10)
except subprocess.TimeoutExpired:
    P.kill()
print('FIN OK')
