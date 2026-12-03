import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
from PySide6.QtGui import QRegion
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
def note(**kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(kw)
    wid = mgr.create_base_note(p); settle(3); return wid
for k, w_ in list(mgr.widgets.items()):
    w_.hide()
W = note(color='#ffffff', border=24, border_color='#000000', shadow=0, w=300, h=300)
U = note(color='#88ccff', color_a=25, color2_a=25, border=0, shadow=0, w=200, h=200)
W2 = note(color='#ffeeaa', shadow=0, w=220, h=220)
w, u, w2 = mgr.widgets[W], mgr.widgets[U], mgr.widgets[W2]
for x in (w, u, w2): x.show()
w.move(100, 100); w2.move(330, 120); u.move(150, 150); settle()
mgr.veil_raised(w); mgr.veil_raised(w2); mgr.veil_raised(u); settle()
mgr._veil_apply(); settle()
v = w._under_veil
ok(v is not None and v.blur_img is not None and not v.blur_region.isEmpty(), 'W tiene su zona difuminada bajo U')
# contadores
grabs = {W: 0, W2: 0}
for wid in (W, W2):
    cw = mgr.widgets[wid].central_widget
    _g = cw.grab
    def g_(*a, _g=_g, _wid=wid):
        grabs[_wid] += 1; return _g(*a)
    cw.grab = g_
blurs = [0]; _bi = wa._blur_image
def bi(*a, **k):
    blurs[0] += 1; return _bi(*a, **k)
wa._blur_image = bi
upd = []
_vu = wa._UnderVeil.update
def vu(self, *a):
    upd.append(QRegion(a[0]) if a and isinstance(a[0], QRegion) else QRegion(self.rect())); return _vu(self, *a)
wa._UnderVeil.update = vu
suv = []
_suv = wa.StickerWindow.set_under_veil
def suv_(self, *a, **k):
    suv.append(self.widget_id); return _suv(self, *a, **k)
wa.StickerWindow.set_under_veil = suv_

# 1. refresco periodico: si lo de debajo no cambia, cada vez menos, y sin volver a difuminar
mgr._last_move_t = 0.0
ivs = []
for i in range(6):
    w._veil_rf_next = 0.0; w2._veil_rf_next = 1e12
    suv.clear(); g0 = grabs[W]
    mgr._veil_poll_tick()
    ivs.append(round(w._veil_rf_iv, 2))
ok(grabs[W] >= 1 and blurs[0] == 0, 'refrescar W cuando no ha cambiado: captura, pero no difumina de nuevo (difuminados: %d)' % blurs[0])
ok(ivs == sorted(ivs) and ivs[-1] > ivs[0] and ivs[-1] >= 8, 'y lo deja para cada vez mas tarde: %s s' % ivs)
ok(set(suv) & {W, W2, U} == {W}, 'un refresco solo repasa ESE widget, no todos (%s)' % sorted(set(suv) & {W, W2, U}))
g0 = grabs[W]
for i in range(5):
    mgr._veil_poll_tick()
ok(grabs[W] == g0, 'mientras no le toca, no se captura nada (5 vueltas del sondeo, 0 capturas)')
# con el raton en uso o justo despues de mover algo: nada
w._veil_rf_next = 0.0; mgr._last_move_t = time.monotonic(); g0 = grabs[W]
mgr._veil_poll_tick()
ok(grabs[W] == g0, 'justo despues de mover algo no se refresca')
mgr._last_move_t = 0.0
# si lo de debajo cambia, se difumina de nuevo y vuelve a mirarse a menudo
w.current_template_data.setdefault('base_note', {})
w._veil_rf_next = 0.0
_grab_real = mgr.widgets[W].central_widget.grab
def g_changed(*a):
    grabs[W] += 1
    pm = _grab_real(*a)
    from PySide6.QtGui import QPainter, QColor
    p = QPainter(pm); p.fillRect(40, 40, 30 + grabs[W] % 7, 30, QColor(grabs[W] * 30 % 255, 0, 0)); p.end()
    return pm
w.central_widget.grab = g_changed
b0 = blurs[0]; mgr._veil_poll_tick()
ok(blurs[0] == b0 + 1 and abs(w._veil_rf_iv - 0.5) < 1e-6, 'si lo de debajo cambia (un reloj, una web): se difumina de nuevo y vuelve a medio segundo')
w.central_widget.grab = _grab_real

# 2. arrastrar U por encima: W solo repinta la franja que cambia
upd.clear(); b0 = blurs[0]
u._is_window_dragging = True
for i in range(8):
    u.move(150 + i * 5, 150 + i * 2); mgr._veil_apply()
u._is_window_dragging = False
area = lambda r: sum(x.width() * x.height() for x in r)
full = v.width() * v.height()
mx = max(area(r) for r in upd) if upd else 0
ok(upd and mx < full * 0.6, 'al arrastrar U por encima, W repinta solo la franja barrida (max %d px de %d)' % (mx, full))
ok(blurs[0] == b0, 'y no se captura ni se difumina nada')
# soltar (guarda la posicion): no hay que volver a capturar lo que tiene debajo
u._save_changes_to_manager(); w._save_changes_to_manager()          # la primera vez se anota su contenido
rv = u._veil_rev; rw = w._veil_rev
u._save_changes_to_manager(); w.current_template_data.setdefault('geometry', {})['x'] = w.x() + 1; w._save_changes_to_manager()
ok(u._veil_rev == rv and w._veil_rev == rw, 'guardar solo la posicion no cuenta como cambio de contenido')
w.current_template_data['label_test'] = 'x'; w._save_changes_to_manager()
ok(w._veil_rev == rw + 1, 'un cambio de contenido si')
w.current_template_data.pop('label_test', None)

# 3. un repaso lee el orden de las ventanas una sola vez; en Windows se recuerda hasta que algo sube
n = [0]; _vo = mgr._veil_order
def vo():
    n[0] += 1; return _vo()
mgr._veil_order = vo
mgr._veil_prev = None; mgr._veil_apply()
ok(n[0] == 1, 'un repaso del velo lee el orden de las ventanas una vez (%d)' % n[0])
mgr._veil_order = _vo
order_real = mgr._veil_order()
calls = [0]
def fake_win_order():
    calls[0] += 1; return list(order_real)
mgr._veil_win_order = fake_win_order
plat = wa.sys.platform
try:
    wa.sys.platform = 'win32'
    for i in range(10):
        mgr._veil_order()
    ok(calls[0] == 1, 'Windows: 10 repasos seguidos recorren las ventanas del sistema una sola vez (%d)' % calls[0])
    mgr.veil_raised(w2); mgr._veil_order()
    ok(calls[0] == 2, 'al subir un widget se vuelve a leer')
    w2.hide(); mgr._veil_order()
    ok(calls[0] == 3, 'y al ocultar uno')
    w2.show(); settle(2)
    mgr._zord_cache = (time.monotonic() - 2.0, mgr._zord_cache[1], mgr._zord_cache[2]) if mgr._zord_cache else None
    mgr._veil_order(); c0 = calls[0]; mgr._veil_order(); ok(calls[0] == c0, 'recordado')
    mgr._zord_cache = (time.monotonic() - 2.0, mgr._zord_cache[1], mgr._zord_cache[2])
    mgr._veil_order(); ok(calls[0] == c0 + 1, 'como mucho se recuerda 1 s')
finally:
    wa.sys.platform = plat
wa._blur_image = _bi; wa._UnderVeil.update = _vu; wa.StickerWindow.set_under_veil = _suv
# 4. coste del sondeo sin cambios con muchos widgets transparentes
ids = [note(color='#aaddff', color_a=40, color2_a=40, shadow=0, w=160, h=120) for _ in range(30)]
for i, k in enumerate(ids):
    mgr.widgets[k].show(); mgr.widgets[k].move(40 + (i % 6) * 90, 40 + (i // 6) * 70)
settle(); mgr._veil_apply(); settle()
for k in ids:
    mgr.widgets[k]._veil_rf_next = time.monotonic() + 100
w._veil_rf_next = w2._veil_rf_next = time.monotonic() + 100
t0 = time.perf_counter()
for i in range(20):
    mgr._veil_poll_tick()
ms = (time.perf_counter() - t0) / 20 * 1000
ok(ms < 3, 'sondeo cada medio segundo con 33 widgets transparentes y nada que hacer: %.2f ms' % ms)
print('FIN OK')
