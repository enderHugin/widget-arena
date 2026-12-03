import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
w = mgr.widgets[wid]
# un "widget web" simulado: mirar la pagina cuesta y devuelve una huella
class FakeView:
    def isVisible(self): return True
w.layer2_web = FakeView()
w._web_is_real = True
w.isVisible = lambda: True
looks = []; COST = [0.0]; SIG = ['a']
def fake_refresh():
    looks.append(time.monotonic())
    if COST[0]: time.sleep(COST[0])
    w._web_hit_cache = ((100, 100, SIG[0]), None)
w._web_hit_refresh = fake_refresh
masks = [0]; w.update_window_mask = lambda: masks.__setitem__(0, masks[0] + 1)
mgr._last_move_t = 0.0
# 1) justo despues de mover algo, no se mira
mgr._last_move_t = time.monotonic()
w._web_hit_tick(); ok(not looks, 'justo despues de mover un widget no se mira la pagina')
mgr._last_move_t = 0.0
w._web_hit_tick(); ok(len(looks) == 1, 'pasado ese momento, si')
# 2) si no cambia, cada vez menos a menudo
ivs = []
for i in range(7):
    w._web_hit_next = 0.0; w._web_hit_tick(); ivs.append(round(w._web_hit_iv))
ok(ivs[:5] == [4, 8, 16, 32, 60] and ivs[-1] == 60, 'si la pagina no cambia, cada vez menos: %s s (maximo 1 min)' % ivs)
n0 = len(looks); w._web_hit_tick(); ok(len(looks) == n0, 'y entre medias no se mira')
# 3) si cambia, vuelve a mirar a menudo y actualiza la zona
SIG[0] = 'b'; w._web_hit_next = 0.0; w._web_hit_tick()
ok(w._web_hit_iv == 2.0 and masks[0] >= 1, 'si lo dibujado cambia: vuelve a 2 s y recalcula la zona que agarra')
# 4) si mirar sale caro, se espacia en proporcion
COST[0] = 0.2; SIG[0] = 'c'; w._web_hit_next = 0.0; w._web_hit_tick(); COST[0] = 0.0
ok(w._web_hit_iv >= 9.5, 'si mirar tarda 200 ms, no se vuelve a mirar hasta pasados %.0f s (como mucho ~2 %% del tiempo)' % w._web_hit_iv)
# 5) al cargar la pagina, pronto otra vez
w._web_hit_reset(); ok(w._web_hit_iv == 2.0 and w._web_hit_next == 0.0, 'al cargar la pagina se vuelve a mirar enseguida')
# 6) queda medido
ok('web: mirar la pagina' in (mgr._perf_acc or {}), 'el coste de mirar la pagina queda medido para rendimiento.log')
# 7) carga sostenida: muchos pasos medianos seguidos tambien se apuntan
logp = os.path.join(wa.LOG_DIR, 'rendimiento.log')
before = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
mgr._perf_acc = {}; mgr._perf_last = 0.0; mgr._perf_t0 = time.monotonic() - 0.5
for i in range(40): mgr._perf_add('flechas (calculo)', 6.0)          # 240 ms de 500: ocupado ~48 %, ninguno pasa de 25 ms
mgr._perf_flush()
after = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
new = after[len(before):]
ok('ocupado' in new and 'flechas (calculo) 6.0 ms/vez' in new, 'carga sostenida (muchos pasos de 6 ms) tambien queda apuntada: %s' % new.strip()[:160])
# 8) flechas: el temporizador no repite lo que acaba de hacer un movimiento
lay = mgr.arrow_layer
wid2 = mgr.add_new_widget(); settle(); mgr.add_arrow(wid, wid2); settle()
calls = [0]; _ai = mgr.arrow_items
def ai():
    calls[0] += 1; return _ai()
mgr.arrow_items = ai
lay._kick_t = time.monotonic(); lay._timer_tick()
ok(calls[0] == 0, 'justo despues de un movimiento el temporizador no recalcula las flechas otra vez')
lay._kick_t = 0.0; lay._timer_tick(); ok(calls[0] == 1, 'si no hay movimientos, el temporizador si las mantiene al dia')
# y el recalculo por movimiento SI se hace (no lo frena la regla del temporizador)
calls[0] = 0; lay._kick_t = time.monotonic(); lay._kicked(); ok(calls[0] == 1, 'el recalculo que dispara un movimiento si se hace')
print('FIN OK')
