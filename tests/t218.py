# t218.py
# [PACK218] Ctrl+cifra: el set que muestra esa tecla; si ninguno, un set nuevo vacio en esa ranura
import sys, json, os, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)
os.makedirs(wa.PROFILES_DIR, exist_ok=True)
for f in os.listdir(wa.PROFILES_DIR):
    os.remove(os.path.join(wa.PROFILES_DIR, f))
def make_set(name, n_widgets=1):
    a = mgr.add_new_widget(); settle(3)
    mgr._sync_windows_to_state()
    notes = {k: copy.deepcopy(v) for k, v in mgr.global_state.items() if k == a}
    json.dump(notes, open(mgr._profile_path(name), 'w'))
# el caso del aviso: 4 sets en la lista y tres con ranura (1..3); el 4.o de la lista es uno de los que ya tienen ranura
for nm in ('Casa', 'Trabajo', 'Viaje', 'Zeta'):
    make_set(nm)
mgr._store_slots({'1': 'Zeta', '2': 'Casa', '3': 'Trabajo'})
mgr._load_profile('Viaje'); settle(5)
km = mgr._set_key_map()
names = mgr._all_set_names()
print('lista', names, 'teclas', km)
ok(km.get('Zeta') == 1 and km.get('Casa') == 2 and km.get('Trabajo') == 3, 'teclas de las ranuras: Zeta=1 Casa=2 Trabajo=3')
FREE = min(k for k in range(4, 11) if k not in km.values())
ok(len(names) >= FREE and km.get(names[FREE - 1]) not in (None, FREE), 'el puesto %d de la lista es %s, que ya tiene la tecla %s (antes Ctrl+%d iba alli)' % (FREE, names[FREE - 1], km.get(names[FREE - 1]), FREE))
mgr.hotkey_load_slot(1, True); settle(5)
ok(mgr.current_profile_name == 'Zeta', 'Ctrl+1 va a la ranura 1')
mgr.hotkey_load_slot(1, True); settle(3)
ok(mgr.current_profile_name == 'Zeta' and 'ya activo' in osd[-1], 'Ctrl+1 otra vez: ya activo')
before = set(mgr._all_set_names())
mgr.hotkey_load_slot(FREE, True); settle(8)
cur = mgr.current_profile_name
ok(cur not in before and cur == 'Set %d' % FREE, 'Ctrl+%d (sin set con esa tecla) ya no va al de la ranura: crea "Set %d" y cambia a el (%s)' % (FREE, FREE, cur))
ok(not any(isinstance(v, dict) and isinstance(v.get('template_data'), dict) for v in mgr.global_state.values()), 'el set nuevo esta vacio')
ok(not mgr.widgets or all(not w.isVisible() for w in mgr.widgets.values()), 'no se ve ningun widget')
ok(mgr._slots().get(str(FREE)) == cur and mgr._set_key_map().get(cur) == FREE, 'queda en la ranura %d (Ctrl / Alt)' % FREE)
raw = json.load(open(mgr._profile_path(cur)))
ok(not any(isinstance(v, dict) and 'template_data' in v for v in raw.values()), 'su archivo no tiene widgets')
ok(any('Set nuevo vac' in t for t in osd), 'aviso: set nuevo vacio (%s)' % osd[-1])
mgr.hotkey_load_slot(2, True); settle(5)
ok(mgr.current_profile_name == 'Casa', 'Ctrl+2 vuelve a Casa')
ok(sum(1 for v in mgr.global_state.values() if isinstance(v, dict) and isinstance(v.get('template_data'), dict)) == 1, 'Casa conserva su widget')
n1 = len(mgr._all_set_names())
mgr.hotkey_load_slot(FREE, True); settle(5)
ok(mgr.current_profile_name == cur and len(mgr._all_set_names()) == n1, 'Ctrl+%d otra vez: el mismo set, sin crear otro' % FREE)
# Alt+N en una ranura vacia: solo avisa
n0 = len(mgr._all_set_names())
mgr.hotkey_load_slot(9, False); settle(3)
ok(len(mgr._all_set_names()) == n0 and 'vac' in osd[-1] and 'Ctrl+9' in osd[-1], 'Alt+9 vacia: solo avisa (%s)' % osd[-1])
# create=False (el Ctrl+cifra antiguo de la ventana): no crea nada
ok(mgr.hotkey_load_slot(10, True, create=False) is False and len(mgr._all_set_names()) == n0, 'sin crear: no hace nada')
# los sets que van por su puesto en la lista no pierden su tecla al aparecer uno nuevo delante
mgr._store_slots({})
km0 = mgr._set_key_map()
names0 = mgr._all_set_names()
print('sin ranuras', names0, km0)
FREE2 = len(names0) + 1
mgr.hotkey_load_slot(FREE2, True); settle(8)
km = mgr._set_key_map()
new = mgr.current_profile_name
ok(km.get(new) == FREE2 and new not in names0, 'Ctrl+%d crea %s' % (FREE2, new))
moved = [s for s in names0 if s.lower() > new.lower()]
ok(moved and all(km.get(s) == km0[s] for s in names0), 'los que van por su puesto (%s quedan detras de %s en la lista) conservan su tecla (%s)' % (moved, new, km))
ok(all(mgr._slots().get(str(km0[s])) == s for s in moved), 'a esos se les fija su ranura')
# el menu de atajos dice que crea uno vacio
ok('crea uno vac' in [c[1] for c in wa.HOTKEY_COMMANDS if c[0] == 'set_loadc_4'][0], 'texto del atajo')
print('FIN OK')
