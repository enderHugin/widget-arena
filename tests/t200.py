import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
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
W = note(color='#ffffff', border=24, border_color='#000000', shadow=0, w=300, h=300)
U = note(color='#88ccff', color_a=25, color2_a=25, border=0, shadow=0, w=200, h=200)
F = note(color='#ffee88', shadow=0, w=150, h=150)                      # uno lejos, que no toca a ninguno
w, u, f = mgr.widgets[W], mgr.widgets[U], mgr.widgets[F]
for x in (w, u, f): x.show()
w.move(100, 100); u.move(150, 150); f.move(600, 500); settle()
mgr.veil_raised(w); mgr.veil_raised(u); settle()
mgr._veil_apply(); settle()
v = w._under_veil
ok(v is not None and v.blur_img is not None and not v.blur_region.isEmpty(), 'W tiene su zona difuminada bajo U')
# contador de difuminados
cnt = [0]; _bi = wa._blur_image
def bi(*a, **k):
    cnt[0] += 1; return _bi(*a, **k)
wa._blur_image = bi
# arrastrar U por encima de W: la zona cambia, pero el difuminado no se rehace
regs = []
u._is_window_dragging = True
for i in range(12):
    u.move(150 + i * 6, 150 + i * 3); mgr._veil_apply(); regs.append(v.blur_region.boundingRect().getRect())
u._is_window_dragging = False
ok(cnt[0] == 0, 'arrastrar un widget transparente por encima de otro no vuelve a difuminar nada (%d)' % cnt[0])
ok(len(set(regs)) > 5, 'pero la zona difuminada si sigue al widget de encima')
# mover uno lejano: no se revisa a los demas
calls = []
_suv = wa.StickerWindow.set_under_veil
def suv(self, *a, **k):
    calls.append(self.widget_id); return _suv(self, *a, **k)
wa.StickerWindow.set_under_veil = suv
f.move(620, 520); mgr._veil_apply()
ok(W not in calls and U not in calls, 'mover un widget que no toca a los demas solo le revisa a el (%s)' % calls)
calls.clear(); u.move(160, 160); mgr._veil_apply()
ok(W in calls and F not in calls, 'mover U revisa a W (que queda debajo) y no al lejano')
# si cambia el contenido del de debajo, si se rehace
cnt[0] = 0; w.load_template_data(w.current_template_data); settle(3); mgr._veil_apply()
ok(cnt[0] >= 1, 'si cambia lo que muestra W, su difuminado se rehace')
# refresco de contenido vivo: por turnos, de uno en uno
cnt[0] = 0; mgr._veil_last = mgr._veil_sig()
mgr._veil_poll_tick()
ok(cnt[0] <= 1, 'el refresco periodico rehace como mucho un widget cada vez (%d)' % cnt[0])
wa._blur_image = _bi; wa.StickerWindow.set_under_veil = _suv
# rendimiento con muchos widgets transparentes amontonados
ids = [note(color='#aaddff', color_a=40, color2_a=40, shadow=0, w=160, h=120) for _ in range(30)]
for i, k in enumerate(ids):
    mgr.widgets[k].show(); mgr.widgets[k].move(40 + (i % 6) * 90, 40 + (i // 6) * 70)
settle(); mgr._veil_apply(); settle()
X = mgr.widgets[ids[7]]
X._is_window_dragging = True
t0 = time.perf_counter()
for i in range(30):
    X.move(130 + (i % 15) * 10, 110 + (i % 4) * 5); mgr._veil_apply()
ms = (time.perf_counter() - t0) / 30 * 1000
X._is_window_dragging = False
ok(ms < 40, 'arrastrar entre %d widgets transparentes amontonados: %.1f ms por paso del velo' % (len(ids) + 3, ms))
# medicion: si algo tarda, una linea en rendimiento.log
import os
logp = os.path.join(wa.LOG_DIR, 'rendimiento.log')
before = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
mgr._perf_last = 0.0; mgr._perf_acc = {}; mgr._perf_add('difuminado', 40.0); mgr._perf_add('flechas (pintado)', 3.0); mgr._perf_flush(); print('LOGP', logp, os.path.isfile(logp))
after = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
ok('Lento en el ultimo' in after[len(before):] and 'difuminado 40.0' in after[len(before):], 'si algo tarda mas de 25 ms queda apuntado en rendimiento.log, por partes')
n0 = len(after); mgr._perf_add('difuminado', 50.0); mgr._perf_flush()
ok(len(open(logp, encoding='utf-8').read()) == n0, 'y como mucho una linea cada 5 s')
mgr._perf_add('flechas (calculo)', 3.0); mgr._perf_last = 0.0; mgr._perf_flush()
ok(len(open(logp, encoding='utf-8').read()) == n0, 'si todo va rapido no se apunta nada')
print('FIN OK')
