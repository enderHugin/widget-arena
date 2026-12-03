import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF
mgr = wa.WidgetManager(app, None)
_g = mgr.arrow_style_general(); _g['mode'] = 'always'; mgr.set_arrow_style_general(_g)          # [PACK194] estas pruebas son de dibujo, no de visibilidad
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
D0 = wa.ARROW_DEFAULTS
ok(D0['color_from'] == 'fixed' and D0['color2_from'] == 'fixed' and D0['w_start'] == 100 and D0['w_end'] == 100, 'por defecto todo como antes (color elegido, grosor igual)')
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); settle()
mgr.widgets[wid].move(50, 50); mgr.widgets[wid2].move(600, 400); settle()
aid = mgr.add_arrow(wid, wid2); settle()
c_src, c_dst = mgr._arrow_widget_color(wid), mgr._arrow_widget_color(wid2)
ok(c_src and c_dst, 'se lee el color de cada widget (%s, %s)' % (c_src, c_dst))
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['color'] == D0['color'], 'con «el color elegido» la flecha usa su color')
g = mgr.arrow_style_general(); g['color_from'] = 'src'; g['color2_from'] = 'dst'; g['grad'] = True
mgr.set_arrow_style_general(g); settle()
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['color'] == wa._cable_color(c_src, 255).name(), 'color del widget de origen (mismo tono que los cables)')
ok(it['style']['color2'] == wa._cable_color(c_dst, 255).name(), 'segundo color del widget de destino')
# si cambia el color del widget de destino, la flecha lo sigue
mgr.widgets[wid2]._get_layer2_button_color = lambda: '#3355ff'
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['color2'] == wa._cable_color('#3355ff', 255).name(), 'si cambia el color del widget, la flecha lo sigue')
# una flecha concreta puede ir al reves
mgr.arrow_set(wid, aid, style={'color_from': 'dst', 'color2_from': 'fixed', 'color2': '#00ff00'})
it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
ok(it['style']['color'] == wa._cable_color('#3355ff', 255).name() and it['style']['color2'] == '#00ff00', 'cada flecha puede elegir sus propias fuentes de color')
mgr.arrow_set(wid, aid, style={})
# valor raro en el ajuste general -> fijo
mgr.global_state['arrow_style'] = wa.json.dumps({'color_from': 'raro'})
ok(mgr.arrow_style_general()['color_from'] == 'fixed', 'un valor no valido vuelve a «el color elegido»')
# grosor al salir / llegar: se pinta mas grueso donde toca
def draw(st):
    img = QImage(500, 120, QImage.Format_ARGB32_Premultiplied); img.fill(0)
    p = QPainter(img); s = dict(D0); s.update(st); s.update({'head': 'none', 'tail': 'none', 'curve': 0, 'op_near': 100, 'op_far': 100, 'w_near': 4, 'w_far': 4})
    wa.paint_arrow(p, QPointF(20, 60), QPointF(480, 60), s); p.end(); return img
def thick(img, x):
    return sum(1 for y in range(img.height()) if QColor.fromRgba(img.pixel(x, y)).alpha() > 128)
a = draw({'w_start': 50, 'w_end': 300})
ok(thick(a, 40) < thick(a, 460), 'afilada: fina al salir (%d px) y gruesa al llegar (%d px)' % (thick(a, 40), thick(a, 460)))
ok(abs(thick(a, 40) - 2) <= 1 and abs(thick(a, 460) - 12) <= 2, 'con los grosores pedidos (50 %% y 300 %% de 4 px)')
b = draw({})
ok(abs(thick(b, 40) - thick(b, 460)) <= 1, 'sin cambios: el mismo grosor en toda la flecha')
c = draw({'w_start': 300, 'w_end': 50, 'dash': 'dash'})
ok(thick(c, 30) > thick(c, 470) or thick(c, 30) == 0, 'tambien con rayas')
# transparencia: trazo y punta sin solape mas oscuro
img = QImage(300, 100, QImage.Format_ARGB32_Premultiplied); img.fill(0)
p = QPainter(img); s = dict(D0); s.update({'op_near': 50, 'op_far': 50, 'w_near': 6, 'w_far': 6, 'w_end': 250, 'curve': 0, 'head': 'triangle', 'tail': 'circle'})
wa.paint_arrow(p, QPointF(20, 50), QPointF(280, 50), s); p.end()
alphas = {QColor.fromRgba(img.pixel(x, y)).alpha() for x in range(img.width()) for y in range(img.height())} - {0}
ok(max(alphas) <= 130, 'con opacidad 50 %% no hay zonas mas opacas donde se juntan trazo, punta y cola (max %d)' % max(alphas))
# dialogo
dlg = wa.ArrowStyleDialog(mgr.arrow_style_general())
for k in ('color_from', 'color2_from', 'w_start', 'w_end'):
    ok(k in dlg._ctl, 'el dialogo tiene %s' % k)
dlg._ctl['w_end'].setValue(220); dlg._ctl['color_from'].setCurrentIndex(dlg._ctl['color_from'].findData('dst'))
ok(dlg.values()['w_end'] == 220 and dlg.values()['color_from'] == 'dst', 'y se recogen sus valores')
dlg.prev.resize(500, 140); im = dlg.prev.grab(); ok(not im.isNull(), 'la vista previa se pinta (origen y destino de muestra)')
# provisional al arrastrar con colores de widget
mgr.set_arrow_style_general(g); settle()
mgr.arrow_drag_begin(wid, mgr.widgets[wid2].geometry().center()); gh = [i for i in mgr.arrow_items() if i['id'] == '_ghost']
ok(gh and gh[0]['style']['color2'] == wa._cable_color('#3355ff', 255).name(), 'la flecha provisional tambien toma los colores')
mgr.arrow_drag_end(None)
print('FIN OK')
