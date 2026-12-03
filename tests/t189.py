import sys, os, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtCore import Qt, QPoint, QPointF, QEvent
from PySide6.QtGui import QMouseEvent
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
a = mgr.widgets[wid]; a.show(); settle()
wid2 = mgr.add_new_widget(); b = mgr.widgets[wid2]; b.show()
wid3 = mgr.add_new_widget(); c = mgr.widgets[wid3]; c.show(); settle()
a.move(50, 50); b.move(500, 300); c.move(200, 650); settle()
CT, AL, SH, ME, NO = Qt.ControlModifier, Qt.AltModifier, Qt.ShiftModifier, Qt.MetaModifier, Qt.NoModifier
def ev(win, t, gp, mods, buttons=None):
    lp = QPointF(win.mapFromGlobal(gp))
    btn = Qt.LeftButton
    bs = Qt.LeftButton if t != QEvent.MouseButtonRelease else Qt.NoButton
    return QMouseEvent(t, lp, QPointF(gp), btn, bs, mods)
def centre(w): return w.mapToGlobal(w.rect().center())
def drag(src, dst_pt, mods, steps=4):
    p0 = centre(src)
    app.sendEvent(src, ev(src, QEvent.MouseButtonPress, p0, mods)); settle(2)
    for i in range(1, steps + 1):
        p = QPoint(p0.x() + (dst_pt.x() - p0.x()) * i // steps, p0.y() + (dst_pt.y() - p0.y()) * i // steps)
        e = QMouseEvent(QEvent.MouseMove, QPointF(src.mapFromGlobal(p)), QPointF(p), Qt.NoButton, Qt.LeftButton, mods)
        app.sendEvent(src, e); settle(2)
    return p0
ok(mgr.arrow_gesture_key() == 'AS', 'por defecto: Alt + Mayus')
ok(wa._ARROW_GESTURE_KEY[0] == 'AS', 'la ayuda de gestos conoce la combinacion')
# arrastre sin soltar: flecha provisional
pos0 = a.pos()
tb = centre(b)
drag(a, tb, AL | SH)
ghosts = [i for i in mgr.arrow_items() if i['id'] == '_ghost']
ok(len(ghosts) == 1 and ghosts[0]['src'] == wid and ghosts[0]['dst'] == wid2, 'mientras arrastras se ve la flecha provisional hacia el widget de debajo')
ok(not mgr.arrows_all(), 'y todavia no esta creada')
ok(a.pos() == pos0, 'el widget de origen no se mueve')
app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, tb, AL | SH)); settle()
ok(any(s == wid and x['to'] == wid2 for s, x in mgr.arrows_all()), 'soltar sobre otro widget crea la flecha')
ok(not [i for i in mgr.arrow_items() if i['id'] == '_ghost'], 'y la provisional desaparece')
ok(a.pos() == pos0, 'el origen sigue en su sitio tras soltar')
# soltar en el vacio: nada
n0 = len(mgr.arrows_all())
empty = QPoint(900, 700)
ok(mgr.widget_id_at(empty) is None, '(punto vacio de la pantalla)')
drag(a, empty, AL | SH); g2 = [i for i in mgr.arrow_items() if i['id'] == '_ghost']
ok(len(g2) == 1 and g2[0]['dst'] == '', 'sobre el vacio la provisional sigue al cursor')
app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, empty, AL | SH)); settle()
ok(len(mgr.arrows_all()) == n0, 'soltar en el vacio no crea nada')
# repetir: no duplica
drag(a, tb, AL | SH); app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, tb, AL | SH)); settle()
ok(len(mgr.arrows_all()) == n0, 'repetir la misma flecha no la duplica')
# otro destino
drag(a, centre(c), AL | SH); app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, centre(c), AL | SH)); settle()
ok(any(s == wid and x['to'] == wid3 for s, x in mgr.arrows_all()), 'A -> C tambien')
# soltar sobre si mismo: nada
n1 = len(mgr.arrows_all())
drag(a, centre(a) + QPoint(5, 5), AL | SH, 2); app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, centre(a), AL | SH)); settle()
ok(len(mgr.arrows_all()) == n1, 'soltar sobre el mismo widget no crea flecha a si mismo')
# sin las teclas: mueve el widget como siempre (Mayus solo) y no crea flechas
n2 = len(mgr.arrows_all()); p0 = a.pos()
drag(a, centre(a) + QPoint(60, 40), SH); app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, centre(a) + QPoint(60, 40), SH)); settle()
ok(a.pos() != p0 and len(mgr.arrows_all()) == n2, 'Mayus solo sigue moviendo el widget y no crea flechas')
a.move(50, 50); settle()
# ajuste: otra combinacion
mgr.set_arrow_gesture({'on': True, 'mods': ['meta', 'shift']}); settle()
ok(mgr.arrow_gesture_key() == 'SW' and wa._ARROW_GESTURE_KEY[0] == 'SW', 'combinacion cambiada a Mayus + Win')
ok(not mgr.arrow_gesture_matches(AL | SH) and mgr.arrow_gesture_matches(SH | ME), 'solo vale la nueva')
mgr.set_arrow_gesture({'on': True, 'mods': ['ctrl']}); ok(mgr.arrow_gesture_key() is None, 'una combinacion ya ocupada (Ctrl) se rechaza')
mgr.set_arrow_gesture({'on': True, 'mods': []}); ok(mgr.arrow_gesture_key() is None, 'sin teclas tambien')
mgr.set_arrow_gesture({'on': False, 'mods': ['alt', 'shift']}); ok(mgr.arrow_gesture_key() is None and not mgr.arrow_gesture_matches(AL | SH), 'desactivado')
mgr.set_arrow_gesture({'on': True, 'mods': ['alt', 'shift']}); ok(mgr.arrow_gesture_key() == 'AS', 'y vuelve a Alt + Mayus')
ok('Arrastrar' in [k for k, t in wa._gesture_rows('AS')] and any('FLECHA' in t for k, t in wa._gesture_rows('AS')), 'la ayuda de gestos (recuadro) lo muestra en Alt + Mayus')
ok('FLECHA' in wa._gesture_guide_html(mgr), 'y la guia completa tambien')
# se guarda
ok(json.loads(mgr.global_state['arrow_gesture'])['mods'] == ['alt', 'shift'], 'se guarda en el estado global')
# dialogo: rechaza lo ocupado
dlg = wa.ArrowGestureDialog({'on': True, 'mods': ['ctrl']})
ok(not dlg.bb.button(wa.QDialogButtonBox.Ok).isEnabled(), 'el dialogo no deja aceptar una combinacion ocupada')
dlg.mods['alt'].setChecked(True); dlg.mods['shift'].setChecked(True); dlg.mods['ctrl'].setChecked(False)
ok(dlg.bb.button(wa.QDialogButtonBox.Ok).isEnabled() and dlg.values()['mods'] == ['alt', 'shift'], 'ni bloquea una libre')
# modo "ocultas": la provisional se ve igualmente y la flecha creada no
st = mgr.arrow_style_general(); st['mode'] = 'never'; mgr.set_arrow_style_general(st); settle()
drag(a, tb, AL | SH)
ok(len([i for i in mgr.arrow_items() if i['id'] == '_ghost']) == 1 and len(mgr.arrow_items()) == 1, 'con las flechas ocultas solo se ve la provisional')
app.sendEvent(a, ev(a, QEvent.MouseButtonRelease, tb, AL | SH)); settle()
ok(not mgr.arrow_items(), 'y al soltar se oculta como el resto')
print('FIN OK')
