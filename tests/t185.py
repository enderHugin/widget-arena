import sys, os, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRect
from PySide6.QtGui import QMouseEvent, QGuiApplication, QCursor
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
a = mgr.widgets[wid]; a.show(); settle()
wid2 = mgr.add_new_widget(); settle()
b = mgr.widgets[wid2]; b.show(); settle()
sg = QGuiApplication.primaryScreen().availableGeometry()
print('   pantalla', sg.getRect(), 'a', a.size().toTuple(), 'b', b.size().toTuple(), 'mask', a._visible_rect_off().getRect())
a.move(300, 200); b.move(100, 100); settle()
# ajustes por defecto
s = mgr.get_snap_settings()
ok(s['default'] == 'off' and s['cols'] == 12 and s['rows'] == 8, 'ajustes por defecto: nada, 12x8')
# sin teclas y por defecto 'off': no cambia
p = a._snap_pos(QPoint(103, 340), Qt.NoModifier)
ok(p == QPoint(103, 340), "sin teclas y 'nada': posicion intacta")
# Mayus: alinea con el widget b (su borde izquierdo es x=100 + mask.left)
ob = b._visible_rect_off(); oa = a._visible_rect_off()
bl = 100 + ob.left()
want_x = bl - oa.left()
p = a._snap_pos(QPoint(want_x + 4, 700), Qt.ShiftModifier)
ok(p.x() == want_x, 'Mayus: el borde izquierdo se pega al borde izquierdo del otro widget (x=%d)' % p.x())
# lejos: no se pega
p = a._snap_pos(QPoint(want_x + 60, 700), Qt.ShiftModifier)
ok(p.x() == want_x + 60, 'a mas de 10 px no se pega')
# pegado borde derecho de b con borde izquierdo de a (contiguo)
br = 100 + ob.left() + ob.width()
p = a._snap_pos(QPoint(br - oa.left() + 3, 500), Qt.ShiftModifier)
ok(p.x() == br - oa.left(), 'junto al otro widget (borde derecho con borde izquierdo)')
# pantalla: borde izquierdo
p = a._snap_pos(QPoint(sg.left() - oa.left() + 5, 500), Qt.ShiftModifier)
ok(p.x() == sg.left() - oa.left(), 'con el borde izquierdo de la pantalla')
# centro de la pantalla
cx = sg.left() + sg.width() // 2
p = a._snap_pos(QPoint(cx - oa.left() - oa.width() // 2 + 2, 500), Qt.ShiftModifier)
ok(abs((p.x() + oa.left() + oa.width() // 2) - cx) <= 1, 'con el centro de la pantalla')
# sin alinear con widgets
mgr.set_snap_settings(dict(s, widgets=False))
p = a._snap_pos(QPoint(want_x + 4, 700), Qt.ShiftModifier)
ok(p.x() == want_x + 4, "con 'alinear con widgets' desactivado no se pega a ellos")
mgr.set_snap_settings(dict(s))
# cuadricula
cw = sg.width() / 12.0
tx = [int(round(sg.left() + i * cw)) for i in range(13)]
p = a._snap_pos(QPoint(tx[3] - oa.left() + 7, 123), Qt.ShiftModifier | Qt.ControlModifier)
L = p.x() + oa.left(); R = p.x() + oa.left() + oa.width()
ok(L in tx or R in tx, 'Ctrl+Mayus: un borde cae en una linea de la cuadricula (L=%d R=%d)' % (L, R))
ty = [int(round(sg.top() + i * sg.height() / 8.0)) for i in range(9)]
T_, B_ = p.y() + oa.top(), p.y() + oa.top() + oa.height()
ok(T_ in ty or B_ in ty, 'y en filas')
# cambiar la cuadricula
mgr.set_snap_settings(dict(s, cols=4, rows=3))
tx4 = [int(round(sg.left() + i * sg.width() / 4.0)) for i in range(5)]
p = a._snap_pos(QPoint(tx4[2] - oa.left() + 9, 50), Qt.ShiftModifier | Qt.ControlModifier)
ok((p.x() + oa.left()) in tx4 or (p.x() + oa.left() + oa.width()) in tx4, 'cuadricula 4x3 configurable')
ok(mgr.get_snap_settings()['cols'] == 4, 'ajustes guardados')
mgr.set_snap_settings(dict(s))
# por defecto = alinear: sin teclas tambien alinea
mgr.set_snap_settings(dict(s, default='align'))
p = a._snap_pos(QPoint(want_x + 4, 700), Qt.NoModifier)
ok(p.x() == want_x, "por defecto 'alinear': alinea sin pulsar teclas")
mgr.set_snap_settings(dict(s, default='off'))
# guias
g = getattr(mgr, '_snap_guides', None)
ok(g is not None, 'las guias existen tras usar el iman')
mgr.snap_guides_hide(); settle(); ok(not g.isVisible(), 'y se ocultan')
# arrastre real con Mayus: eventos de raton
a.move(300, 200); settle()
def ev(t, pos, btn, btns, mods):
    return QMouseEvent(t, QPointF(pos), QPointF(a.mapToGlobal(pos)), btn, btns, mods)
c = QPoint(a.width() // 2, a.height() // 2)
from PySide6.QtCore import QEvent
a.mousePressEvent(ev(QEvent.MouseButtonPress, c, Qt.LeftButton, Qt.LeftButton, Qt.ShiftModifier))
tgt_global = QPoint(100 + ob.left() - oa.left() + 5, 400) + a.offset   # el cursor que dejaria el widget a 5 px del borde de b
cur = tgt_global - a.pos() + c * 0
for step in range(1, 9):
    gp = a.pos() + a.offset
    pos_local = QPoint(int(c.x() + (tgt_global.x() - (300 + a.offset.x())) * step / 8.0), int(c.y() + (400 - 200) * step / 8.0))
    e = QMouseEvent(QEvent.MouseMove, QPointF(pos_local), QPointF(tgt_global.x() * step / 8.0 + (300 + a.offset.x()) * (1 - step / 8.0), 200 + a.offset.y() + (400 - 200) * step / 8.0), Qt.NoButton, Qt.LeftButton, Qt.ShiftModifier)
    a.mouseMoveEvent(e); settle(2)
ok(a._is_window_dragging, 'el arrastre con Mayus esta en marcha')
ok(a.pos().x() == want_x, 'arrastre real con Mayus: queda alineado con el otro widget (x=%d)' % a.pos().x())
a.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(c), QPointF(a.mapToGlobal(c)), Qt.LeftButton, Qt.NoButton, Qt.ShiftModifier)); settle()
ok(not (getattr(mgr, '_snap_guides', None) and mgr._snap_guides.isVisible()), 'al soltar se ocultan las guias')
ok(a.current_template_data['geometry']['x'] == a.pos().x(), 'la posicion alineada es la que se guarda')
# el dialogo
d = wa.SnapSettingsDialog(dict(s, cols=7), None)
ok(d.sp_c.value() == 7 and d.values()['rows'] == 8, 'dialogo de ajustes')
print('FIN OK')
