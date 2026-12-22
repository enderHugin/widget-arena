# t248.py
# [PACK248] Linux / X11 (Xfce): las notas ya no se quedan "siempre encima" sin estarlo (el mapa de widgets a pantalla completa se las
# llevaba a su capa, porque Xfce las trataba como "transitorias de todo el grupo"), y los cables y la corona ya no salen por encima de las
# ventanas de otros programas: se ponen justo debajo / justo encima de sus notas, y una nota tapada no saca nada al pasar el raton.
# 1) La logica (sin X11). 2) En un X11 de verdad (Xvfb + xfwm4, si estan): el escenario escena248_x11.py.
import sys, os, time, shutil, subprocess, tempfile, re
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint
mgr = wa.WidgetManager(app, None)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(5)


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


settle()
ok(wa.APP_PACK >= 248, 'APP_PACK %s' % wa.APP_PACK)

# ---- 1) la logica
# "justo encima / justo debajo de": que se pide al gestor de ventanas (pila de abajo arriba)
pedidos = []
real_apilar, real_pila = wa._x11_apilar, wa._x11_pila
wa._x11_apilar = lambda xid, hermana, modo: pedidos.append((xid, hermana, modo)) or True
L = [1, 2, 3, 9, 4, 5]                          # 9: la ventana a colocar
ok(wa._x11_colocar(9, 4, False, L) is True and pedidos == [], 'justo debajo de la 4 ya esta: no se pide nada')
ok(wa._x11_colocar(9, 3, True, L) is True and pedidos == [], 'justo encima de la 3 ya esta: no se pide nada')
ok(wa._x11_colocar(9, 5, False, L) is False and pedidos == [(9, 4, 0)],
   'justo debajo de la 5: se pide "justo ENCIMA de la que tiene debajo" (vale tambien con las transitorias del grupo de Xfce)')
del pedidos[:]
wa._X11_INTENTOS.clear()
ok(wa._x11_colocar(9, 1, False, L) is False and pedidos == [(9, 1, 1)], 'si es la de mas abajo, "justo debajo de" ella')
del pedidos[:]
wa._X11_INTENTOS.clear()
ok(wa._x11_colocar(9, 5, True, L) is False and pedidos == [(9, 5, 0)], 'justo encima de la 5')
wa._x11_colocar(9, 5, True, L)
del pedidos[:]
wa._x11_colocar(9, 5, True, L)
ok(pedidos == [(9, 0, 1), (9, 5, 0)], 'si el gestor no hace caso (la ultima que subio), abajo primero y luego a su sitio: %s' % pedidos)
ok(wa._x11_colocar(9, 4, False, [1, 9, 7, 4], entre={7}) is True, 'entre las dos solo hay otra ventana de cables: ya esta')
ok(wa._x11_colocar(9, 4, False, [1, 2, 3]) is False, 'una ventana que el gestor aun no tiene: se espera (sin pedir nada)')
wa._x11_apilar = real_apilar
wa._X11_INTENTOS.clear()

# la nota bajo el raton: sin notas en ese sitio no se pregunta nada al sistema
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()
p = dict(wa.BASE_NOTE_DEFAULTS)
p['corners'] = list(p['corners'])
Pa = mgr.create_base_note(dict(p))
Hi = mgr.create_base_note(dict(p))
mgr.set_parent_link(child_id=Hi, parent_id=Pa)
settle(10)
mgr.widgets[Pa].move(100, 100)
mgr.widgets[Hi].move(600, 300)
settle(5)
preguntas = []
real_root = mgr._native_root_at_cursor
mgr._native_root_at_cursor = lambda: preguntas.append(1) or None
ok(mgr._note_hit_at(QPoint(1300, 20)) is None and preguntas == [], 'donde no hay ninguna nota no se pregunta al sistema que ventana hay')
_c = mgr.widgets[Pa].geometry().center()
_h = mgr._note_hit_at(_c)
ok(_h is not None and len(preguntas) == 1, 'sobre una nota, si')
mgr._native_root_at_cursor = lambda: 0
ok(mgr._note_hit_at(mgr.widgets[Pa].geometry().center()) is None, 'si encima hay otra ventana (0), la nota tapada no cuenta')
mgr._native_root_at_cursor = real_root
ok(real_root() is None, 'fuera de X11 (aqui, offscreen) no cambia nada')

# en X11, la ventana de cables no cambia de banderas segun la banda (Qt crearia otra ventana nativa, y volveria el grupo)
wa._es_x11 = lambda: True
mgr.widgets[Pa].always_on_top = True
mgr.show_cables_for(Pa, faint=False)
settle(5)
ovs = [o for o in mgr.connector_overlay.overlays.values() if o.isVisible()]
ok(ovs and not any(o.windowFlags() & Qt.WindowStaysOnTopHint for o in ovs), 'X11: cables de una nota "siempre encima" sin cambiar las banderas de Qt')
mgr._fade_out_cables()
mgr.connector_overlay.hide()
# en X11, arrastrar una "siempre encima" con hijos normales: sus hijos suben al soltar, no mientras se pulsa
llamadas = []
mgr._tree_raise_normals = lambda w, order=None: llamadas.append(w.widget_id) or 0
wp = mgr.widgets[Pa]
wp._is_window_dragging = True
wp._dragging_children_windows = None
wp.offset = QPoint(0, 0)
wp._drag_pending = (wp.pos() + QPoint(5, 5), Qt.NoModifier)
wp._drag_apply_pending()
ok(llamadas == [] and mgr._orden_al_soltar and mgr._orden_win is wp, 'X11: los hijos normales no suben a mitad del arrastre (le quitaban el foco a la nota): al soltar')
wp._is_window_dragging = False
mgr._orden_al_soltar = False

# ---- 2) en un X11 de verdad
need = ('Xvfb', 'xfwm4', 'dbus-run-session', 'xprop', 'xdotool')
if not all(shutil.which(x) for x in need):
    print('     (sin %s en este equipo: solo la logica)' % ', '.join(x for x in need if not shutil.which(x)))
    print('FIN OK')
    raise SystemExit(0)
disp = ':%d' % (150 + os.getpid() % 50)
xv = subprocess.Popen(['Xvfb', disp, '-screen', '0', '1366x768x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
env = dict(os.environ, DISPLAY=disp)
env.pop('QT_QPA_PLATFORM', None)
wm = subprocess.Popen(['dbus-run-session', '--', 'xfwm4', '--compositor=off'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2.5)
try:
    datos = tempfile.mkdtemp(prefix='wa_t248_')
    d2 = tempfile.mkdtemp(prefix='wa_t248_app_')
    for f in os.listdir(D):
        if f.endswith('.py'):
            shutil.copy(os.path.join(D, f), d2)
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'escena248_x11.py'), d2],
                       env=dict(env, WIDGET_ARENA_DATA=datos), capture_output=True, text=True, timeout=240)
    out = r.stdout
    print('     ' + '\n     '.join(l for l in out.splitlines() if l.startswith('RES')))
    ok('RES fin' in out, 'el escenario X11 ha corrido' + ('' if 'RES fin' in out else ': ' + (out + r.stderr)[-1500:]))
    ok('RES ajena True' in out, 'hay otra ventana tapando las notas')
    ok('RES tapadas_raton nada' in out, 'el raton por donde hay notas tapadas: ni cables ni corona por encima de la otra ventana')
    m = re.search(r'^RES clic_visible cables_debajo (\w+) corona_encima_de_R (\w+) encima_de_ajena (\S+)$', out, re.M)
    ok(m and m.group(1) == 'True', 'clic en una nota de la familia: los cables, justo debajo de las notas tapadas que unen')
    ok(m and m.group(2) == 'True', 'y la corona, justo encima de su nota (no encima de todo)')
    ok(m and m.group(3) == 'nada', 'nada de eso por encima de la otra ventana')
    m = re.search(r'^RES arrastre_aot movido (-?\d+),(-?\d+) cables_tras_soltar (\w+)$', out, re.M)
    ok(m and (int(m.group(1)), int(m.group(2))) == (50, 30), 'arrastrar un "siempre encima" con un hijo normal llega hasta el final (%s)' % (m.group(0) if m else '?'))
    ok(m and m.group(3) == 'False', 'y sus cables se van al soltar')
    m = re.search(r'^RES mapa pantalla_completa (\w+) notas_sobre_el_mapa (\S+) tras_cerrarlo_encima_de_ajena (\S+)$', out, re.M)
    ok(m and m.group(1) == 'True', 'el mapa (modo sencillo) ha estado a pantalla completa')
    ok(m and set(m.group(2).split(',')) <= {'nada', 'P'}, 'con el mapa a la vista, las notas normales no lo tapan (%s)' % (m.group(2) if m else '?'))
    ok(m and m.group(3) == 'nada', 'y al cerrarlo ninguna nota se queda por encima de las demas ventanas (%s)' % (m.group(3) if m else '?'))
finally:
    wm.terminate()
    xv.terminate()
print('FIN OK')
