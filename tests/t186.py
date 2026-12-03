import sys, os, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRect, QEvent
from PySide6.QtGui import QImage, QPainter, QMouseEvent, QGuiApplication
mgr = wa.WidgetManager(app, None)
_g = mgr.arrow_style_general(); _g['mode'] = 'always'; mgr.set_arrow_style_general(_g)          # [PACK194] estas pruebas son de dibujo, no de visibilidad
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
a = mgr.widgets[wid]; a.show(); settle()
wid2 = mgr.add_new_widget(); b = mgr.widgets[wid2]; b.show()
wid3 = mgr.add_new_widget(); c = mgr.widgets[wid3]; c.show(); settle()
a.move(50, 50); b.move(450, 300); c.move(200, 620); settle()
ok(not mgr.arrows_all(), 'sin flechas al principio')
aid = mgr.add_arrow(wid, wid2); settle()
ok(aid and len(mgr.arrows_all()) == 1, 'crear una flecha de A a B')
ok(mgr.add_arrow(wid, wid2) == aid, 'no se repite')
ok(mgr.add_arrow(wid, wid) is None, 'no hay flecha de un widget a si mismo')
ok(mgr.add_arrow(wid, 'no_existe') is None, 'ni hacia un widget que no existe')
ok(isinstance(mgr.global_state[wid].get('arrows'), list), 'se guarda en el widget de origen')
# relacion entre ramas distintas + ciclo A->B, B->C, C->A: sin recursion
mgr.add_arrow(wid2, wid3); mgr.add_arrow(wid3, wid); settle()
ok(len(mgr.arrows_all()) == 3, 'ciclo A->B->C->A permitido (3 flechas) sin recursion ni bloqueo')
items = mgr.arrow_items()
ok(len(items) == 3, 'se calculan las 3 flechas para pintar')
ok(all(it['p0'] != it['p1'] for it in items), 'con extremos distintos')
# la jerarquia no se toca
ok(not mgr.get_children(wid) and not mgr.get_children(wid2), 'la jerarquia (padres e hijos) no cambia')
# ida y vuelta
mgr.add_arrow(wid2, wid); settle()
it = [i for i in mgr.arrow_items() if i['src'] == wid2 and i['dst'] == wid][0]
ok(it['lane'], 'ida y vuelta: cada una por su lado')
mgr.arrow_remove(wid2, it['id']); settle()
# pintado real: overlay por pantalla
lay = mgr.arrow_layer; lay.refresh(); settle()
ov = list(lay.overlays.values())
ok(ov and ov[0].isVisible(), 'hay una capa de flechas visible')
img = ov[0].grab().toImage()
nz = sum(1 for y in range(0, img.height(), 4) for x in range(0, img.width(), 4) if img.pixelColor(x, y).alpha() > 0)
ok(nz > 50, 'y tiene flechas pintadas (%d puntos)' % nz)
# ocultas / hover
g = mgr.arrow_style_general(); mgr.set_arrow_style_general(dict(g, mode='never')); settle()
ok(not mgr.arrow_items(), "modo 'nunca': nada que pintar")
mgr.set_arrow_style_general(dict(g, mode='hover', hover_delay=0, fade_in=0, fade_out=0)); settle()          # [PACK196] hover como los cables
_hit = [None]; _nh = mgr._note_hit_at; mgr._note_hit_at = lambda pos: _hit[0]
ok(not mgr.arrow_items(), "modo 'al pasar el raton': sin hover no se ve ninguna")
_hit[0] = wid; settle()
ok(len(mgr.arrow_items()) >= 2, "con el raton sobre A salen las suyas (%d)" % len(mgr.arrow_items()))
_hit[0] = None; mgr._note_hit_at = _nh
mgr.set_arrow_style_general(dict(g)); settle()
# estilo por flecha
a1 = [x for x in mgr.arrows_all() if x[0] == wid][0][1]
mgr.arrow_set(wid, a1['id'], style={'color': '#00ff00', 'head': 'diamond', 'w_near': 6.0})
st = mgr.arrow_effective_style(mgr.arrow_get(wid, a1['id']))
ok(st['color'] == '#00ff00' and st['head'] == 'diamond' and st['curve'] == g['curve'], 'estilo propio de una flecha sobre el general')
mgr.set_arrow_style_general(dict(g, color='#112233'))
ok(mgr.arrow_effective_style(mgr.arrow_get(wid, a1['id']))['color'] == '#00ff00', 'el general no pisa el propio')
other = [x for x in mgr.arrows_all() if x[0] != wid][0]
ok(mgr.arrow_effective_style(other[1])['color'] == '#112233', 'y las demas siguen el general')
mgr.set_arrow_style_general(dict(g))
# etiqueta, invertir
mgr.arrow_set(wid, a1['id'], label='depende de')
ok(mgr.arrow_get(wid, a1['id'])['label'] == 'depende de', 'etiqueta')
mgr.arrow_invert(wid, a1['id'])
ok(not mgr.arrow_get(wid, a1['id']) and any(s == wid2 and x['to'] == wid for s, x in mgr.arrows_all()), 'invertir sentido')
# persistencia en el estado
txt = json.dumps({k: v for k, v in mgr.global_state.items() if isinstance(v, dict)}, default=str)
ok('"arrows"' in txt, 'las flechas van en el estado guardado')
# eliminar un widget quita las flechas que llegaban
n0 = len(mgr.arrows_all())
mgr.remove_widget(wid3); settle()
ok(all(x[1]['to'] != wid3 and x[0] != wid3 for x in mgr.arrows_all()) and len(mgr.arrows_all()) < n0, 'al eliminar un widget se van sus flechas')
# widgets que se solapan: sin flecha, sin error
b.move(a.x() + 10, a.y() + 10); settle()
ok(isinstance(mgr.arrow_items(), list), 'widgets solapados: no falla')
b.move(450, 300); settle()
# dialogos
d = wa.ArrowStyleDialog(mgr.arrow_style_general(), None, general=True); settle()
d._ctl['w_near'].setValue(5.0); d.cb_mode.setCurrentIndex(d.cb_mode.findData('hover'))
v = d.values(); ok(v['w_near'] == 5.0 and v['mode'] == 'hover', 'dialogo de apariencia')
im = QImage(300, 120, QImage.Format_ARGB32); d.prev.resize(300, 120); d.prev.render(im); ok(not im.isNull(), 'vista previa se pinta')
dl = wa.ArrowsDialog(mgr, wid2); settle()
ok(dl.lst.count() >= 1, 'dialogo de flechas de un widget: %d' % dl.lst.count())
# menu del widget
m = mgr.build_widget_context_menu(wid, full=True)
paths = [r[0] for r in mgr.hotkeys.menu_rows(m, 'widget') if r[3]]
ok(any('Relaciones/Flechas/Nueva flecha: elegir el destino con el rat' in p for p in paths), 'el menu del widget tiene Relaciones > Flechas (y se pueden dar atajos)')
dups = {p for p in paths if paths.count(p) > 1}; ok(not dups, 'sin rutas repetidas: %s' % dups)
# elegir destino con el raton
mgr.arrow_pick_start(wid)
tgt = b.mapToGlobal(QPoint(b.width() // 2, b.height() // 2))
pk = mgr._arrow_picker
def mev(t):
    return QMouseEvent(t, QPointF(b.mapFromGlobal(tgt)), QPointF(tgt), Qt.LeftButton, Qt.LeftButton if t == QEvent.MouseButtonPress else Qt.NoButton, Qt.NoModifier)
QApplication = wa.QApplication
class W(wa.QWidget): pass
pk.eventFilter(b, mev(QEvent.MouseButtonPress)); pk.eventFilter(b, mev(QEvent.MouseButtonRelease)); settle()
ok(any(s == wid and x['to'] == wid2 for s, x in mgr.arrows_all()) or any(s == wid and x['to'] for s, x in mgr.arrows_all()), 'elegir el destino con un clic crea la flecha')
print('FIN OK')
