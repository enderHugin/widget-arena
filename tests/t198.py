import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtCore import QPoint
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
lay = mgr.arrow_layer
# en reposo y sin flechas no se calcula nada
calls = [0]; _ai = mgr.arrow_items
def ai():
    calls[0] += 1; return _ai()
mgr.arrow_items = ai
for _ in range(10): lay.tick()
ok(calls[0] == 0, 'sin flechas, el temporizador no calcula nada')
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); settle()
A, B = mgr.widgets[wid], mgr.widgets[wid2]
A.move(40, 200); B.move(700, 200); settle()
aid = mgr.add_arrow(wid2, wid)
g = mgr.arrow_style_general(); g.update({'mode': 'always', 'glow': 60, 'w_start': 40, 'w_end': 230}); mgr.set_arrow_style_general(g)
lay.tick(force=True); settle(5)
ov = [o for o in lay.overlays.values() if o.isVisible()][0]
# la flecha sigue al widget al momento, sin esperar al temporizador
lay._t.stop()
p_before = [i for i in lay.items if i['id'] == aid][0]['p0']
B.move(600, 260); app.processEvents(); app.processEvents()
p_after = [i for i in lay.items if i['id'] == aid][0]['p0']
ok(p_after != p_before, 'al mover el widget su flecha se recalcula enseguida (sin esperar 40 ms): %s -> %s' % (p_before.toTuple(), p_after.toTuple()))
# solo se repinta la zona que cambia
areas, raises = [], [0]
orig = wa._ArrowOverlay.paintEvent
def pe(self, e):
    r = e.region().boundingRect(); areas.append(r.width() * r.height()); return orig(self, e)
wa._ArrowOverlay.paintEvent = pe
_r = ov.raise_
def rz():
    raises[0] += 1; return _r()
ov.raise_ = rz
B._is_window_dragging = True
mgr._perf_acc = {}
for i in range(40):
    B.move(700 - i * 8, 200 + (i % 5)); app.processEvents(); QTest.qWait(16)          # [PACK201] un fotograma entre movimientos, como al arrastrar
acc = mgr._perf_acc
n_ = max(1, acc.get('flechas (calculo)', [0, 0, 0])[1])
ms = (acc.get('flechas (calculo)', [0, 0, 0])[0] + acc.get('flechas (pintado y pantalla)', [0, 0, 0])[0]) / n_
B._is_window_dragging = False
scr_ = QApplication.primaryScreen().geometry()
full = scr_.width() * scr_.height()
ok(areas and max(areas) < full * 0.5, 'al arrastrar solo se repinta la zona de la flecha (max %.1f%% de la pantalla)' % (100.0 * max(areas) / full))
ok(raises[0] <= 1, 'la ventana de flechas no se sube al frente en cada fotograma (%d veces en 40)' % raises[0])
ok(ms < 15, 'flecha afilada con resplandor: %.1f ms por fotograma de arrastre (antes 30-55)' % ms)
# activar un widget si vuelve a subirla
mgr._arrow_raise_due = True; lay.tick(force=True); ok(raises[0] >= 1, 'al activarse un widget si se vuelve a poner encima')
# lo que se quita tambien se borra: al ocultar la flecha, su zona se repinta
areas.clear(); g['mode'] = 'never'; mgr.set_arrow_style_general(g); settle(3)
ok(not ov.isVisible() or areas, 'al quitarse las flechas no queda rastro')
print('FIN OK')
