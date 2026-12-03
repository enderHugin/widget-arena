import sys, math
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtCore import QPointF, Qt
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
def note(**kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(kw); w = mgr.create_base_note(p); settle(3); return w
A = note(w=220, h=160); B = note(w=220, h=160)
WA, WB = mgr.widgets[A], mgr.widgets[B]
WA.move(40, 200); WB.move(520, 230); [w_.current_template_data.__setitem__('geometry', dict(w_.current_template_data.get('geometry') or {}, x=w_.x(), y=w_.y())) for w_ in (WA, WB)]; settle()
aid = mgr.add_arrow(A, B); settle()
def edge_dist(poly, p):
    """distancia con signo del punto al contorno: + fuera, - dentro"""
    best = 1e9
    n = poly.count()
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ax, ay, bx, by = a.x(), a.y(), b.x(), b.y()
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy or 1
        t = max(0, min(1, ((p.x() - ax) * vx + (p.y() - ay) * vy) / L2))
        best = min(best, math.hypot(p.x() - (ax + t * vx), p.y() - (ay + t * vy)))
    inside = poly.containsPoint(p.toPoint(), Qt.OddEvenFill)
    return -best if inside else best
def ends(gap):
    g = mgr.arrow_style_general(); g.update({'mode': 'always', 'gap': gap}); mgr.set_arrow_style_general(g)
    it = [i for i in mgr.arrow_items() if i['id'] == aid][0]
    return edge_dist(WA.paper_shape_global(), it['p0']), edge_dist(WB.paper_shape_global(), it['p1'])
for gap in (0, 12, -15):
    d0, d1 = ends(gap)
    ok(abs(d0 - gap) <= 2.0 and abs(d1 - gap) <= 2.0, 'separacion %d: la cola queda a %.1f px y la punta a %.1f px del papel' % (gap, d0, d1))
WB.act_rotate_note(25); settle(5)
d0, d1 = ends(0)
ok(abs(d1) <= 2.0, 'widget de destino girado 25 grados: la punta llega a su borde (%.1f px)' % d1)
WB.act_rotate_note(0); settle(5)
WB.move(480, 520); WB.current_template_data['geometry'] = dict(WB.current_template_data.get('geometry') or {}, x=WB.x(), y=WB.y()); settle()                         # en diagonal: la flecha apunta a una esquina redondeada
d0, d1 = ends(4)
ok(abs(d0 - 4) <= 2.0 and abs(d1 - 4) <= 2.0, 'en diagonal (esquinas redondeadas): %.1f y %.1f px con separacion 4' % (d0, d1))
# widgets que se tocan: sin flecha
WB.move(WA.x() + 200, WA.y()); WB.current_template_data['geometry'] = dict(WB.current_template_data.get('geometry') or {}, x=WB.x(), y=WB.y()); settle()
ok(not [i for i in mgr.arrow_items() if i['id'] == aid], 'si los papeles se solapan, no hay flecha')
print('FIN OK')
