import sys, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(120, exit=True)
from PySide6.QtCore import Qt, QPoint, QPointF, QEvent
from PySide6.QtGui import QMouseEvent, QWheelEvent
mgr = wa.WidgetManager(app, None)
_g = mgr.arrow_style_general(); _g['mode'] = 'always'; mgr.set_arrow_style_general(_g)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); wid3 = mgr.add_new_widget(); settle()
A, B, C = mgr.widgets[wid], mgr.widgets[wid2], mgr.widgets[wid3]
for w in (A, B, C): w.show()
A.move(50, 50); B.move(500, 300); C.move(200, 650); settle()
AS = Qt.AltModifier | Qt.ShiftModifier
def centre(w): return w.mapToGlobal(w.rect().center())
def press(src, mods=AS):
    p0 = centre(src); app.sendEvent(src, QMouseEvent(QEvent.MouseButtonPress, QPointF(src.mapFromGlobal(p0)), QPointF(p0), Qt.LeftButton, Qt.LeftButton, mods)); settle(2)
def move(src, gp, mods=AS):
    app.sendEvent(src, QMouseEvent(QEvent.MouseMove, QPointF(src.mapFromGlobal(gp)), QPointF(gp), Qt.NoButton, Qt.LeftButton, mods)); settle(2)
def release(src, gp, mods=AS):
    app.sendEvent(src, QMouseEvent(QEvent.MouseButtonRelease, QPointF(src.mapFromGlobal(gp)), QPointF(gp), Qt.LeftButton, Qt.NoButton, mods)); settle(3)
def wheel(target, dy=0, dx=0):
    gp = centre(target)
    ev = QWheelEvent(QPointF(target.mapFromGlobal(gp)), QPointF(gp), QPoint(0, 0), QPoint(dx, dy), Qt.LeftButton, AS, Qt.NoScrollPhase, False)
    app.sendEvent(target, ev); settle(2)
def ghost(): return [i for i in mgr.arrow_items() if i['id'] == '_ghost']
def arrow(s, d): return [a for x, a in mgr.arrows_all() if x == s and a['to'] == d]
types = mgr.arrow_types(); ids = [t['id'] for t in types]
ok(ids[:3] == ['afilada', 'rayas', 'puntos'] and len(types) == 7, 'tipos de ejemplo (%d)' % len(types))
ok(mgr.arrow_wheel_seq() == [None, 'afilada', 'rayas', 'puntos', 'doble', 'cable', 'resaltada'], 'la rueda: apariencia general + los marcados (Recta y fina no)')
# ---- gesto con rueda
press(A); move(A, centre(B))
ok(ghost() and ghost()[0]['type'] == '', 'empieza con la apariencia general')
wheel(B, dy=-120); ok(ghost()[0]['type'] == 'afilada', 'rueda hacia abajo: siguiente tipo (Afilada)')
ok(ghost()[0]['style']['w_end'] == 230, 'la flecha provisional ya tiene ese aspecto')
wheel(A, dy=-120); ok(ghost()[0]['type'] == 'rayas', 'sea cual sea el widget bajo el cursor (Rayas)')
wheel(B, dx=-120); ok(ghost()[0]['type'] == 'puntos', 'con Alt la rueda llega horizontal: tambien vale (Puntos)')
wheel(B, dy=120); ok(ghost()[0]['type'] == 'rayas', 'rueda hacia arriba: anterior')
wheel(B, dy=-40); wheel(B, dy=-40); ok(ghost()[0]['type'] == 'rayas', 'ruedas finas: acumula hasta un paso')
wheel(B, dy=-40); ok(ghost()[0]['type'] == 'puntos', '... y al completarlo avanza')
p_b = B.pos(); release(A, centre(B))
a = arrow(wid, wid2); ok(a and a[0].get('type') == 'puntos', 'al soltar se crea con ese tipo')
ok(B.pos() == p_b and A.pos() == QPoint(50, 50), 'ni el origen ni el destino se mueven')
it = [i for i in mgr.arrow_items() if i['id'] == a[0]['id']][0]
ok(it['style']['dash'] == 'dot' and it['style']['head'] == 'circle', 'y se pinta con el aspecto del tipo')
ok(app.eventFilter is not None and not ghost(), 'la provisional desaparece')
wheel(B, dy=-120); ok(arrow(wid, wid2)[0]['type'] == 'puntos', 'fuera del arrastre la rueda no cambia nada')
# recuerda el ultimo tipo
press(A); move(A, centre(C)); ok(ghost()[0]['type'] == 'puntos', 'el siguiente arrastre empieza con el ultimo tipo usado')
wheel(C, dy=120); wheel(C, dy=120); wheel(C, dy=120); ok(ghost()[0]['type'] == '', 'vuelta a la apariencia general')
release(A, centre(C)); a2 = arrow(wid, wid3); ok(a2 and not a2[0].get('type'), 'flecha A->C sin tipo')
# mismo sentido con otro tipo: cambia el tipo
press(A); move(A, centre(B)); wheel(B, dy=-120); release(A, centre(B))
ok(arrow(wid, wid2)[0].get('type') == 'afilada' and len(arrow(wid, wid2)) == 1, 'repetir el arrastre con otro tipo cambia el tipo (sin duplicar)')
# ---- arrastre inverso: borra
press(B); move(B, centre(A))
g = ghost(); ok(g and g[0]['label'].endswith('borrar') and g[0]['style']['color'] == '#ff5a5a', 'al reves sobre una flecha existente: la provisional avisa (roja, «borrar»)')
release(B, centre(A))
ok(not arrow(wid, wid2) and not arrow(wid2, wid), 'soltar al reves borra la flecha A->B (y no crea B->A)')
ok(arrow(wid, wid3), 'las demas siguen')
press(B); move(B, centre(A)); ok(not ghost()[0]['label'], 'ya sin flecha: la provisional es normal'); release(B, centre(A))
ok(arrow(wid2, wid), 'y ahora B->A se crea normalmente')
# ---- estilo efectivo: general + tipo + retoques
x = arrow(wid2, wid)[0]
mgr.arrow_set_type(wid2, x['id'], 'resaltada'); mgr.arrow_set(wid2, x['id'], style={'color': '#00ff00'})
e = mgr.arrow_effective_style(arrow(wid2, wid)[0])
ok(e['glow'] == 70 and e['color'] == '#00ff00' and e['curve'] == mgr.arrow_style_general()['curve'], 'general + tipo + retoques de la flecha')
mgr.arrow_invert(wid2, x['id']); y = arrow(wid, wid2)[0]
ok(y.get('type') == 'resaltada' and y['style'].get('color') == '#00ff00', 'invertir conserva tipo y retoques')
# ---- editar un tipo cambia todas sus flechas; borrar un tipo conserva el aspecto
ts = mgr.arrow_types(); [t for t in ts if t['id'] == 'resaltada'][0]['style']['glow'] = 20; mgr.set_arrow_types(ts)
ok(mgr.arrow_effective_style(arrow(wid, wid2)[0])['glow'] == 20, 'cambiar un tipo cambia sus flechas')
ts = [t for t in mgr.arrow_types() if t['id'] != 'resaltada']; mgr.set_arrow_types(ts, removed=['resaltada'])
y = arrow(wid, wid2)[0]; e2 = mgr.arrow_effective_style(y)
ok(not y.get('type') and e2['glow'] == 20 and e2['color'] == '#00ff00', 'borrar el tipo: la flecha queda sin tipo pero con el mismo aspecto')
ok('resaltada' not in mgr.arrow_wheel_seq(), 'y sale de la rueda')
# ---- menu del widget
def acts(menu, out=None, path=''):
    out = [] if out is None else out
    for a_ in menu.actions():
        if a_.isSeparator(): continue
        t = a_.text().replace('&', '')
        out.append((path + t, a_))
        if a_.menu() is not None: acts(a_.menu(), out, path + t + '/')
    return out
WM = mgr.build_widget_context_menu(wid, full=False); P = acts(WM); paths = [p for p, _ in P]
sub = [p for p in paths if p.startswith('Aspecto de las flechas/→')]
ok(any(p.endswith('/Rayas') for p in sub) and any('sin tipo' in p for p in sub) and any(p.endswith('Retocar solo esta flecha...') for p in sub), 'menu: cada flecha con sus tipos y «Retocar solo esta flecha»')
ok('Aspecto de las flechas/Tipos de flecha (navegador y editor)...' in paths, 'y el navegador de tipos')
chk = [a_ for p, a_ in P if p.startswith('Aspecto de las flechas/→') and a_.isCheckable() and a_.isChecked() and not a_.text().startswith('Color:')]
ok(len(chk) == 2 and all('sin tipo' in c_.text() for c_ in chk), 'marca el tipo actual de cada flecha (sin tipo)')
ray = [a_ for p, a_ in P if p.startswith('Aspecto de las flechas/→') and p.endswith('/Rayas')][0]; ray.trigger(); settle(3)
ok(any(a_.get('type') == 'rayas' for s_, a_ in mgr.arrows_of(wid)), 'elegir un tipo en el menu lo aplica')
tray = [p for p, _ in acts(mgr.tray_icon.contextMenu())]
ok('Ajustes/Apariencia/Flechas: tipos (navegador y editor)...' in tray, 'bandeja: Ajustes > Apariencia > Flechas: tipos')
# ---- navegador
dlg = wa.ArrowTypesDialog(mgr)
n0 = dlg.lst.count(); ok(n0 == len(mgr.arrow_types()) and not dlg.lst.item(0).icon().isNull(), 'el navegador lista los tipos con miniatura (%d)' % n0)
dlg._new(); ok(dlg.lst.count() == n0 + 1 and dlg.types[-1]['name'] == 'Tipo nuevo', 'Nuevo')
dlg._rename('Mi flecha'); ok(dlg.types[-1]['name'] == 'Mi flecha' and dlg.lst.item(n0).text() == 'Mi flecha', 'renombrar')
dlg._move(-1); ok(dlg.types[-2]['name'] == 'Mi flecha', 'subir')
dlg._dup(); ok(dlg.types[-2]['name'] == 'Mi flecha (copia)', 'duplicar')
dlg.lst.setCurrentRow(0); dlg.lst.item(0).setCheckState(Qt.Unchecked); ok(dlg.types[0]['wheel'] is False and not dlg.chk_wheel.isChecked(), 'quitarlo de la rueda')
dlg._examples(); ok('resaltada' in [t['id'] for t in dlg.types], 'añadir los de ejemplo que falten')
_ans = [wa.QMessageBox.No]
wa.QMessageBox.question = staticmethod(lambda *a, **k: _ans[0])
used = [i for i, t in enumerate(dlg.types) if dlg.usage.get(t['id'])]
if used:
    dlg.lst.setCurrentRow(used[0]); n_ = len(dlg.types); dlg._del(); ok(len(dlg.types) == n_, 'borrar un tipo en uso pide confirmacion (y «No» lo conserva)')
_ans[0] = wa.QMessageBox.Yes
dlg.lst.setCurrentRow(1); rid = dlg.types[1]['id']; dlg._del(); ok(rid in dlg.removed and rid not in [t['id'] for t in dlg.types], 'borrar')
mgr.set_arrow_types(dlg.types, dlg.removed)
seq = mgr.arrow_wheel_seq(); ok(dlg.types[0]['id'] not in seq and any(mgr.arrow_type_name(t) == 'Mi flecha' for t in seq if t), 'al aceptar: la rueda sigue la lista editada')
ok(not wa.arrow_type_pixmap(dict(wa.ARROW_DEFAULTS)).toImage().isNull(), 'miniatura')
ok(any(k == 'Rueda' for k, t in wa._gesture_rows('AS')) and any('BORRA' in t for k, t in wa._gesture_rows('AS')), 'la ayuda de gestos explica la rueda y el arrastre inverso')
print('FIN OK')
