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
a = mgr.add_new_widget(); b = mgr.add_new_widget(); settle(3)
mgr.add_arrow(a, b, 'hola'); settle(3)
mgr._sync_windows_to_state()
# un set guardado en su archivo con dos widgets y una flecha entre ellos
notes = {k: copy.deepcopy(v) for k, v in mgr.global_state.items() if k in (a, b)}
os.makedirs(wa.PROFILES_DIR, exist_ok=True)
json.dump(notes, open(mgr._profile_path('conflechas'), 'w'))
mgr._load_profile('conflechas'); settle(5)
ok(mgr.current_profile_name == 'conflechas', 'set abierto desde su archivo')
arr = mgr.arrows_all()
ok(len(arr) == 1 and arr[0][1]['to'] in mgr.widgets and arr[0][0] in mgr.widgets and arr[0][1]['label'] == 'hola',
   'su flecha sigue ahi, entre los ids nuevos (%s)' % [(s, x['to']) for s, x in arr])
# flechas perdidas por versiones anteriores (apuntan al id de antes de renombrar): se recuperan
ka, kb = [k for k in mgr.global_state if isinstance(mgr.global_state[k], dict) and 'template_data' in mgr.global_state[k]][:2]
notes2 = {ka: copy.deepcopy(mgr.global_state[ka]), kb + '_1794400000': copy.deepcopy(mgr.global_state[kb])}
notes2[ka]['arrows'] = [{'id': 'arw_x', 'to': kb, 'label': 'vieja', 'style': {}}]
notes2[kb + '_1794400000'].pop('arrows', None)
json.dump(notes2, open(mgr._profile_path('vieja'), 'w'))
mgr._load_profile('vieja'); settle(5)
arr = [(s, x) for s, x in mgr.arrows_all() if x.get('label') == 'vieja']
ok(len(arr) == 1 and arr[0][1]['to'] in mgr.widgets, 'una flecha que se perdio antes (apunta al id viejo) se recupera al abrir el set')
# y la del set activo al arrancar
k1, k2 = [k for k in mgr.global_state if isinstance(mgr.global_state[k], dict) and 'template_data' in mgr.global_state[k]][:2]
mgr.global_state[k1]['arrows'] = [{'id': 'arw_y', 'to': k2.rsplit('_', 1)[0], 'label': 'arranque', 'style': {}}]
n = mgr._arrows_repair()
ok(n == 1 and mgr.global_state[k1]['arrows'][0]['to'] == k2, 'al arrancar: la flecha al id viejo vuelve a su widget (%s)' % k2)
mgr.global_state[k1]['arrows'] = [{'id': 'arw_z', 'to': 'widget_123', 'label': '', 'style': {}}]
mgr.global_state['widget_123_1_1794400000'] = copy.deepcopy(mgr.global_state[k2]); mgr.global_state['widget_123_1794400001'] = copy.deepcopy(mgr.global_state[k2])
ok(wa._arrow_stale_match('widget_123', list(mgr.global_state)) == 'widget_123_1794400001', 'no confunde widget_123 con widget_123_1 renombrado')
mgr.global_state['widget_123_1794400002'] = copy.deepcopy(mgr.global_state[k2])
ok(wa._arrow_stale_match('widget_123', list(mgr.global_state)) is None, 'si hay dos candidatos, no adivina')
print('FIN OK')
