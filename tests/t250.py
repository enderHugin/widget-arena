# t250.py
# [PACK250] El clic derecho de un widget de otro PC, con todas sus opciones, como si estuvieras alli: lo que cambia el widget va por la
# sincronizacion (sobre su copia, con los dialogos de aqui) y lo que cambia su sitio o la familia se le pide a su PC con una orden
# (si esta apagado, la hace al encenderse). 1) el menu sobre la copia (sin otro PC); 2) la casa hace cada orden; 3) de verdad, con
# otro Widget Arena (otro proceso) por un servidor MQTT minimo.
import sys, os, json, time, copy, re
D = sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__))
os.environ['WA_SINCRO_ESCANEO'] = '400'
os.environ['WA_SINCRO_QUIETO'] = '0.5'
os.environ['WA_SINCRO_SUBIDA'] = '150'
# el servidor minimo y el equipo B de t240 (con dos ordenes mas para B: crear una familia y contar como estan sus widgets)
_t240 = open(os.path.join(H, 't240.py')).read().split("# ---- el equipo A")[0]
_t240 = _t240.replace("""            elif c[0] == 'salir':""", """            elif c[0] == 'familia':
                bd = dict(wa.BASE_NOTE_DEFAULTS); bd['corners'] = list(bd['corners'])
                pp = mgr.create_base_note(dict(bd)); hh = mgr.create_base_note(dict(bd))
                mgr.set_parent_link(child_id=hh, parent_id=pp)
                mgr.widgets[pp].move(300, 300); mgr.widgets[hh].move(700, 400)
                mgr._sync_windows_to_state(); mgr.save_global_state()
                r = {'padre': pp, 'hija': hh}
            elif c[0] == 'info2':
                r = {w: {'aot': bool(mgr.widgets[w].always_on_top), 'visible': mgr.widgets[w].isVisible(),
                         'padre': mgr.global_state[w].get('parent_id'), 'pos': [mgr.widgets[w].pos().x(), mgr.widgets[w].pos().y()]}
                     for w in mgr.widgets}
            elif c[0] == 'salir':""")
assert "'info2'" in _t240
exec(_t240)
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF
from PySide6.QtWidgets import QMessageBox, QInputDialog


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(10)


ok(wa.APP_PACK >= 250, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
settle()
avisos = []
mgr._osd = lambda t, *a, **k: avisos.append(t)


def caminar(m, pre, out):
    for act in m.actions():
        if act.isSeparator():
            continue
        t = act.text().split('\t')[0].replace('&', '')
        if act.menu() is not None:
            caminar(act.menu(), pre + [t], out)
        else:
            out['/'.join(pre + [t])] = act


def buscar(acts, patron):
    k = [p for p in acts if re.search(patron, p)]
    assert k, 'no esta en el menu: %s' % patron
    return acts[k[0]]


# ---- 1) el menu sobre la copia de un widget de otro PC (sin otro PC: las ordenes se apuntan)
bd = dict(wa.BASE_NOTE_DEFAULTS)
bd['corners'] = list(bd['corners'])
locales = [mgr.create_base_note(dict(bd)) for _ in range(2)]
settle(10)
antes_local = {k: json.dumps(v, sort_keys=True, default=str) for k, v in mgr.global_state.items() if isinstance(v, dict) and 'template_data' in v}
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True}],
        'widgets': [{'id': 'pb', 'nombre': 'Madre de B', 'r': [100, 100, 250, 250], 'p': 0, 'z': 0, 'top': False},
                    {'id': 'hb', 'nombre': 'Hija de B', 'r': [600, 300, 250, 250], 'p': 0, 'z': 1, 'padre': 'pb'},
                    {'id': 'xb', 'nombre': 'Suelta de B', 'r': [1100, 300, 250, 250], 'p': 0, 'z': 2}]}
win = wa.MapaWidgetsWindow(mgr)
win.show()
settle(5)
win.equipo = 'casa-b'
win.lienzo.set_datos(mesa, lambda wid: None, encuadrar=True)
ordenes = []
win.mandar_orden = lambda casa, op, wid, datos: ordenes.append((casa, op, wid, datos)) or True
cambios = []
st = copy.deepcopy(mgr.global_state[locales[0]])
esp = wa.EspejoWindow(mgr, 'casa-b', 'pb', st, lambda w: cambios.append(1), lambda: None, al_menu=win._menu_espejo, al_mover=win._espejo_movido)
esp.show()
settle(5)
win._espejo = esp


def menu():
    h = wa._GestorHuesped(mgr, win, 'casa-b', 'pb', esp, win._estados_casa(esp))
    esp._huesped = h
    acts = {}
    caminar(wa.WidgetManager.build_widget_context_menu(h, 'pb'), [], acts)
    return acts


acts = menu()
ok(len(acts) > 60, 'el menu de siempre, con todas sus opciones (%d)' % len(acts))
ok(any(re.search(r'Plegar hijos \(1\)', p) for p in acts), 'con su familia de alli (1 hija: "Plegar hijos")')
enl = [p for p in acts if 'Enlazar con otro widget' in p]
ok(enl and all(('de B' in p) for p in enl), 'para enlazar, los widgets de su PC, no los de aqui: %s' % [p.split('/')[-1] for p in enl][:3])
ok(not any(mgr._get_widget_display_name(w) in p for p in enl for w in locales), 'ninguno de aqui')


def hacer(patron, esperado):
    del ordenes[:]
    buscar(menu(), patron).trigger()
    settle(3)
    ok(ordenes and ordenes[-1][1:3] == esperado[:2] and all(ordenes[-1][3].get(k) == v for k, v in (esperado[2] if len(esperado) > 2 else {}).items()),
       '%s -> se pide a su PC: %s' % (patron.replace('\\', ''), ordenes[-1][1:] if ordenes else 'nada'))


hacer(r'^Siempre encima$', ('encima', 'pb', {'on': True}))
hacer(r'^Ocultar', ('mostrar', 'pb', {'on': False}))
hacer(r'Plegar hijos', ('plegar', 'pb'))
hacer(r'Convertir en hijo de\.\.\..*/Suelta de B', ('enlazar', 'pb', {'padre': 'xb'}))
hacer(r'Convertir en padre de\.\.\..*/Suelta de B', ('enlazar', 'xb', {'padre': 'pb'}))
hacer(r'^Clonar/Este widget', ('clonar', 'pb', {'independiente': False}))
hacer(r'Clonar/Con sus descendientes', ('clonar_arbol', 'pb'))
hacer(r'Relaciones/Crear hijo', ('hijo', 'pb'))
hacer(r'Nueva flecha hacia\.\.\./Suelta de B', ('flecha', 'pb', {'a': 'xb'}))
hacer(r'predeterminado/Para los widgets nuevos', ('predeterminado', 'pb', {'n': 1}))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
hacer(r'^Eliminar/Este widget', ('eliminar', 'pb'))
QMessageBox.exec = lambda self, *a: QMessageBox.Yes
del ordenes[:]
buscar(menu(), r'^Eliminar/Con sus descendientes').trigger()
settle(3)
ok([o[1:3] for o in ordenes] == [('eliminar', 'hb'), ('eliminar', 'pb')], 'eliminar con sus descendientes (confirmado aqui): primero la hija, luego ella (%s)' % [o[1:3] for o in ordenes])
_tsd = wa.TimerSetDialog
wa.TimerSetDialog.exec = lambda self, *a: True
wa.TimerSetDialog.get_target_datetime = lambda self: wa.datetime.datetime(2030, 1, 2, 3, 4, 5)
wa.TimerSetDialog.get_message = lambda self: 'aviso'
del ordenes[:]
buscar(menu(), r'Establecer temporizador').trigger()
settle(3)
ok(ordenes and ordenes[-1][1] == 'temporizador' and abs(ordenes[-1][3]['t'] - wa.datetime.datetime(2030, 1, 2, 3, 4, 5).timestamp()) < 1
   and ordenes[-1][3]['msg'] == 'aviso', 'el temporizador: el dialogo aqui, el temporizador alli (a esa hora)')
# lo que cambia el widget: en su copia, y por la sincronizacion
del ordenes[:]
n0 = len(cambios)
buscar(menu(), r'Recorte de la capa.*/Elipse').trigger()
settle(5)
ok(not ordenes and (esp.current_template_data.get('layer2') or {}).get('clip', {}).get('mode') == 2 and len(cambios) > n0,
   'cambiar su aspecto (recorte en elipse): en su copia, que avisa para sincronizar; sin orden')
QInputDialog.getText = staticmethod(lambda *a, **k: ('Nombre nuevo', True))
n0 = len(cambios)
buscar(menu(), r'^Renombrar').trigger()
settle(5)
ok(esp.estado_actual().get('custom_name') == 'Nombre nuevo' and len(cambios) > n0, 'renombrarlo: el nombre nuevo va en su contenido (sincronizacion)')
del avisos[:]
buscar(menu(), r'Ver en el navegador de widgets').trigger()
settle(3)
ok(any('Desde aqu' in a for a in avisos) and not ordenes, 'lo que solo se puede hacer delante de su PC lo dice (%s)' % (avisos[-1] if avisos else ''))
despues_local = {k: json.dumps(v, sort_keys=True, default=str) for k, v in mgr.global_state.items() if isinstance(v, dict) and 'template_data' in v}
ok(despues_local == antes_local and 'pb' not in mgr.global_state and 'pb' not in mgr.widgets, 'los widgets de aqui, intactos')
# moverla es moverla alli
del ordenes[:]
win.lienzo.set_lupa(True)
esp._pos_fija = esp.pos()
win._espejo_movido(esp, 40, 25)
ok(ordenes and ordenes[-1][1:] == ('mover', 'pb', {'dx': 40, 'dy': 25}), 'arrastrar la copia: se mueve alli (con su familia)')
from PySide6.QtGui import QMouseEvent
from PySide6.QtCore import QEvent
del ordenes[:]
esp._pos_fija = esp.pos()
esp.move(esp.pos() + QPoint(15, 10))
esp._is_window_dragging = True                  # [PACK253] (arrastrada de verdad: solo eso la mueve en su PC)
settle(2)
c_ = QPointF(esp.width() / 2.0, esp.height() / 2.0)
esp.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, c_, esp.mapToGlobal(c_), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
settle(3)
ok(ordenes and ordenes[-1][1:] == ('mover', 'pb', {'dx': 15, 'dy': 10}) and esp._pos_fija == esp.pos(), 'al soltarla donde se ha llevado, se queda ahi y se pide moverla alli')
esp.close()
win._espejo = None
win.close()

# ---- 2) la casa hace cada orden
P = mgr.create_base_note(dict(bd))
C = mgr.create_base_note(dict(bd))
X = mgr.create_base_note(dict(bd))
mgr.set_parent_link(child_id=C, parent_id=P)
settle(10)
mgr.widgets[P].move(200, 200)
mgr.widgets[C].move(600, 300)
mgr.widgets[X].move(900, 500)
settle(3)


def orden(op, wid, **a):
    return wa._casa_ejecutar(mgr, {'op': op, 'w': wid, 'a': a})


ok(orden('mostrar', P, on=False) == 'hecho' and not mgr.widgets[P].isVisible(), 'ocultar')
orden('mostrar', P, on=True)
ok(mgr.widgets[P].isVisible(), 'mostrar')
orden('encima', P, on=True)
ok(mgr.widgets[P].always_on_top, 'siempre encima')
orden('encima', P, on=False)
orden('plegar', P)
ok(mgr.global_state[P].get('collapsed') and not mgr.widgets[C].isVisible(), 'plegar sus hijos')
orden('plegar', P)
ok(mgr.widgets[C].isVisible(), 'y desplegarlos')
orden('independiente', C, on=True)
ok(mgr.global_state[C].get('pos_independent'), 'independizar la posicion de un hijo')
orden('independiente', C, on=False)
orden('desvincular', C)
ok(not mgr.global_state[C].get('parent_id'), 'desvincular de su padre')
orden('enlazar', C, padre=P)
ok(mgr.global_state[C].get('parent_id') == P, 'enlazar con otro widget')
p0, c0, x0 = mgr.widgets[P].pos(), mgr.widgets[C].pos(), mgr.widgets[X].pos()
orden('mover', P, dx=40, dy=30)
settle(3)
ok(mgr.widgets[P].pos() - p0 == QPoint(40, 30) and mgr.widgets[C].pos() - c0 == QPoint(40, 30) and mgr.widgets[X].pos() == x0,
   'moverlo: el y la familia que le sigue, nada mas')
ok(mgr.global_state[P]['template_data']['geometry']['x'] == mgr.widgets[P].pos().x(), 'y queda guardado')
n = len(mgr.widgets)
orden('clonar', P)
ok(len(mgr.widgets) == n + 1, 'clonar')
n = len(mgr.widgets)
orden('hijo', P)
ok(len(mgr.widgets) == n + 1 and len(mgr.get_children(P)) == 2, 'crear un hijo')
orden('flecha', P, a=X, etiqueta='va')
ok(any(ar.get('to') == X for s_, ar in mgr.arrows_of(P)), 'una flecha hacia otro widget')
orden('sin_flechas', P)
ok(not mgr.arrows_of(P), 'quitarle todas las flechas')
orden('temporizador', X, t=time.time() + 3600, msg='hola')
ok(mgr.widgets[X].timer_active, 'poner un temporizador')
orden('sin_temporizador', X)
ok(not mgr.widgets[X].timer_active, 'y quitarlo')
mgr.copy_tree(P)
d_ = mgr._clip_tree_data()
n = len(mgr.widgets)
r = orden('pegar_arbol', P, datos=d_)
ok(len(mgr.widgets) == n + len(mgr.get_descendants(P)) + 1, 'pegar un arbol que llega en la orden (%s)' % r)
ok(orden('eliminar', X) == 'hecho' and X not in mgr.widgets, 'eliminar')
ok(orden('eliminar', X) != 'hecho', 'una orden para un widget que ya no esta no hace nada')
ok(orden('formatear', P).startswith('orden desconocida'), 'una orden desconocida no hace nada')
sy0 = mgr.disp_sync()

# ---- 3) de verdad: A mira a B (otro proceso) y le pide cosas por el servidor
link = mgr.disp_link()
CODIGO = wa.disp_codigo_nuevo()
link.unirse(CODIGO)
ok(esperar(link.conectado, 8), 'A en el grupo')
B = EquipoB()
sb = B.esperar(lambda s: s['conectado'], 40)
ok(sb is not None, 'B (otro proceso) en el grupo')
YB = sb['yo']
fam = B.cmd('familia')
PB, CB = fam['padre'], fam['hija']
sy = mgr.disp_sync()
ok(esperar(lambda: PB in [w_['id'] for w_ in ((link.equipos.get(YB) or {}).get('mesa') or {}).get('widgets', [])], 30), 'a A le llega la mesa de B, con su familia')
ok(esperar(lambda: sy.replica_lista(YB, PB) and sy.replica_lista(YB, CB), 30), 'y las copias de sus widgets')
ok(esperar(lambda: link.equipo_en_linea(YB) and int(((link.equipos.get(YB) or {}).get('info') or {}).get('pack') or 0) >= 250, 15), 'B tiene el Pack 250')
win = wa.MapaWidgetsWindow(mgr)
win.show()
win.ver_equipo(YB)
settle(10)
win._abrir_espejo(PB, QRectF(50, 50, 250, 250))
esp = win._espejo
ok(esp is not None, 'A abre la copia de la madre de B')
h = wa._GestorHuesped(mgr, win, YB, PB, esp, win._estados_casa(esp))
esp._huesped = h
acts = {}
caminar(wa.WidgetManager.build_widget_context_menu(h, PB), [], acts)
buscar(acts, r'^Siempre encima$').trigger()
sb2 = None
t0 = time.monotonic()
while time.monotonic() - t0 < 20:
    sb2 = B.cmd('info2')
    if sb2.get(PB, {}).get('aot'):
        break
    esperar(lambda: False, 0.3)
ok(sb2.get(PB, {}).get('aot'), 'A elige "Siempre encima" en su menu y en B la madre pasa a estar siempre encima')
pos0 = (sb2[PB]['pos'], sb2[CB]['pos'])
win._espejo_movido(esp, 30, 20)
t0 = time.monotonic()
while time.monotonic() - t0 < 20:
    sb2 = B.cmd('info2')
    if sb2[PB]['pos'] != pos0[0]:
        break
    esperar(lambda: False, 0.3)
ok(sb2[PB]['pos'] == [pos0[0][0] + 30, pos0[0][1] + 20] and sb2[CB]['pos'] == [pos0[1][0] + 30, pos0[1][1] + 20],
   'A arrastra la copia y en B se mueven la madre y su hija')
ok(esperar(lambda: not any('/o/' in k_ for k_ in br.retained), 10), 'B borra del servidor las ordenes hechas')
win._cerrar_espejo()
# B apagado: la orden espera en el servidor y B la hace al encenderse
B.parar()
ok(esperar(lambda: not link.equipo_en_linea(YB), 10), 'B se apaga')
del avisos[:]
ok(win.mandar_orden(YB, 'eliminar', CB, {}), 'A pide eliminar la hija de B con B apagado')
ok(any('al encenderse' in a for a in avisos), 'y A dice que B lo hara al encenderse (%s)' % (avisos[-1] if avisos else ''))
ok(esperar(lambda: any('/o/' in k_ for k_ in br.retained), 8), 'la orden espera en el servidor')
B = EquipoB()
sb2 = None
t0 = time.monotonic()
while time.monotonic() - t0 < 40:
    try:
        sb2 = B.cmd('info2', 5)
    except AssertionError:
        sb2 = None
    if sb2 and CB not in sb2 and PB in sb2:
        break
    esperar(lambda: False, 0.4)
ok(sb2 and CB not in sb2 and PB in sb2, 'al encenderse, B elimina la hija (y la madre sigue)')
ok(esperar(lambda: not any('/o/' in k_ for k_ in br.retained), 10), 'y borra la orden del servidor')
B.parar()
win.close()
print('FIN OK')
