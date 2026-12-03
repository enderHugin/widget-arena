import sys, os, json, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
import numpy as np
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QImage, QGuiApplication
mgr = wa.WidgetManager(app, None)
_g = mgr.arrow_style_general(); _g['mode'] = 'always'; mgr.set_arrow_style_general(_g)          # [PACK194] estas pruebas son de dibujo, no de visibilidad
def settle(n=20):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
ok(int(mgr.get_cable_param('_under_blur')) == 5, 'ajuste nuevo: difuminado por defecto 5 px')
def note(**kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(kw)
    wid = mgr.create_base_note(p); settle(5); return wid
def energy(img, rect):
    a = np.frombuffer(img.constBits(), dtype=np.uint8).reshape((img.height(), img.width(), 4)).astype(np.int32)
    r = a[rect.top():rect.bottom() + 1, rect.left():rect.right() + 1]
    return int(np.abs(np.diff(r[:, :, :3].sum(axis=2), axis=1)).sum() + np.abs(np.diff(r[:, :, 3], axis=1)).sum())
def steep(img, rect):
    a = np.frombuffer(img.constBits(), dtype=np.uint8).reshape((img.height(), img.width(), 4)).astype(np.int32)
    r = a[rect.top():rect.bottom() + 1, rect.left():rect.right() + 1, 3]
    return int(max(np.abs(np.diff(r, axis=1)).max(), np.abs(np.diff(r, axis=0)).max()))
def setblur(v):
    mgr.global_state['_under_blur'] = v
# ---- (2) widgets
W = note(color='#ffffff', border=24, border_color='#000000', shadow=0, w=300, h=300)
U = note(color='#88ccff', color_a=25, color2_a=25, border=0, shadow=0, w=200, h=200)
w, u = mgr.widgets[W], mgr.widgets[U]
w.show(); u.show(); w.move(100, 100); u.move(150, 150); settle()
ok(u.paper_translucent() and not w.paper_translucent(), 'U es transparente y W es opaco')
mgr.veil_raised(w); mgr.veil_raised(u); settle()
setblur(0); mgr._veil_apply(); settle()
def grabw():
    v = getattr(w, '_under_veil', None)
    return w.central_widget.grab().toImage().convertToFormat(QImage.Format_ARGB32)
reg = QRect(160, 160, 120, 120)
e0 = energy(grabw(), reg)
setblur(8); mgr._veil_apply(); settle()
v = w._under_veil
ok(v is not None and not v.blur_region.isEmpty() and v.blur_img is not None, 'W (debajo) tiene zona difuminada bajo U')
e8 = energy(grabw(), reg)
ok(e8 < e0 * 0.8, 'lo que se ve de W bajo U esta difuminado (energia de bordes %d -> %d)' % (e0, e8))
out = QRect(10, 10, 42, 42)          # [PACK200] de verdad fuera de U (su zona empieza en 56)
setblur(0); mgr._veil_apply(); settle(); a0 = energy(grabw(), out)
setblur(8); mgr._veil_apply(); settle(); a8 = energy(grabw(), out)
ok(a0 == a8, 'fuera de U no cambia nada (%d == %d)' % (a0, a8))
setblur(0); mgr._veil_apply(); settle()
ok(w._under_veil.blur_region.isEmpty(), 'con 0 px no hay difuminado')
# padre/hijo directo: sin difuminar
setblur(8)
mgr.set_parent_link(child_id=U, parent_id=W); mgr._veil_apply(); settle()
ok(not w._under_veil.blur_region.isEmpty(), '[PACK209] si U es hijo directo de W, W tambien se difumina bajo el (por defecto)')
mgr.global_state['_under_blur_family'] = 1; mgr._veil_apply(); settle()
ok(w._under_veil.blur_region.isEmpty(), 'con la opcion "nitidos", W no se difumina bajo su hijo directo')
mgr.global_state['_under_blur_family'] = 0
mgr.unlink_parent(U); mgr._veil_apply(); settle()
ok(not w._under_veil.blur_region.isEmpty(), 'al desvincularlos vuelve a difuminarse')
# U debajo de W: W no se difumina
mgr.veil_raised(u); mgr.veil_raised(w); mgr._veil_apply(); settle()
ok(w._under_veil.blur_region.isEmpty(), 'si U queda DEBAJO de W no hay nada que difuminar en W')
mgr.veil_raised(u); mgr._veil_apply(); settle()
# ---- (3) cables
A = note(color='#ffcc00', shadow=0, w=120, h=120); B = note(color='#ffcc00', shadow=0, w=120, h=120)
wa_, wb_ = mgr.widgets[A], mgr.widgets[B]; wa_.show(); wb_.show()
wa_.move(20, 400); wb_.move(620, 400); settle()
mgr.set_parent_link(child_id=B, parent_id=A); settle()
mgr.global_state['_rope_amount'] = 0; mgr.global_state['_cable_curve'] = 0
U.__class__
u.move(300, 330); mgr.veil_raised(wa_); mgr.veil_raised(u); settle()
setblur(0); mgr.show_cables_for(A); settle(30)
grp = mgr.connector_overlay
ovs = [o for o in grp.overlays.values() if o.isVisible()]
ok(bool(ovs), 'hay cables a la vista')
ov = ovs[0]
def ovimg():
    ov.repaint(); settle(5)
    return ov.grab().toImage().convertToFormat(QImage.Format_ARGB32)
o0 = ov.geometry().topLeft()
ureg = u.geometry().translated(-o0).intersected(QRect(0, 0, ov.width(), ov.height()))
ureg = ureg.adjusted(45, 45, -45, -45)
i0 = ovimg(); c0 = energy(i0, ureg)
ok(c0 > 0, 'el cable pasa bajo U (sin difuminar: energia %d)' % c0)
setblur(8); mgr.show_cables_for(A); settle(30); i8 = ovimg(); c8 = energy(i8, ureg)
ok(c8 < c0 * 0.9, 'el cable que no es de U se ve difuminado a traves de U (%d -> %d)' % (c0, c8))
outside = QRect(20, ureg.top(), 150, ureg.height()); 
ok(energy(i0, QRect(0,0,10,10)) == energy(i8, QRect(0,0,10,10)), 'fuera de U igual')
# ---- (1) flechas
mgr.unlink_parent(B); mgr.hide_cables(); settle()
mgr.add_arrow(A, B); settle(); lay = mgr.arrow_layer; lay.refresh(); settle()
aov = [o for o in lay.overlays.values() if o.isVisible()][0]
def aimg():
    aov.repaint(); settle(5)
    return aov.grab().toImage().convertToFormat(QImage.Format_ARGB32)
ar = u.geometry().translated(-aov.geometry().topLeft()).adjusted(45, 45, -45, -45)
setblur(0); lay.refresh(); settle(); t0 = steep(aimg(), ar)
setblur(8); lay.refresh(); settle(); t8 = steep(aimg(), ar)
ok(t0 > 0 and t8 < t0 * 0.6, 'la flecha que no es de U se ve difuminada a traves de U (%d -> %d)' % (t0, t8))
# la flecha cuyo extremo ES U no se difumina
mgr.arrow_remove(A, mgr.arrows_all()[0][1]['id']); mgr.add_arrow(A, U); settle(); lay.refresh(); settle()
def raw(img): return bytes(img.constBits())
setblur(0); lay.refresh(); settle(); g0 = aimg(); r0 = raw(g0)
setblur(8); lay.refresh(); settle(); r8 = raw(aimg())
ok(any(r0[3::4]), 'la flecha hacia U se dibuja')
ok(r0 == r8, 'una flecha que llega a U no se difumina en U')
print('FIN OK')
